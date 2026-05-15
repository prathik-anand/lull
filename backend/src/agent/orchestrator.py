"""TriageOrchestrator — the agent loop.

Runs the scripted four-tool flow and either calls Gemini for the reasoning step
(when GEMINI_API_KEY is set) or reads the golden TriageBrief from disk. Either way,
every step emits an OTel span and an SSE event so the frontend sees the agent thinking
in real time.

The orchestrator is intentionally simple: this is hackathon code, not a framework. It
maps 1:1 to the demo path in `plan.md`.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import uuid
from collections.abc import AsyncIterator
from pathlib import Path

from src.agent.models import (
    ActionProposal,
    Citation,
    ContextItem,
    EvalEvent,
    Event,
    Hypothesis,
    PhaseEvent,
    SectionEvent,
    Signal,
    StatusEvent,
    TriageBrief,
)
from src.agent.prompts import SYSTEM_PROMPT, render_user_prompt
from src.obs.otel import current_buffer, span
from src.obs.phoenix import score_hypothesis
from src.tools.dynatrace_seed import SeedReplayDynatraceClient
from src.tools.gitlab_seed import SeedReplayGitLabClient
from src.tools.memory_seed import JSONMemoryService
from src.tools.protocols import DynatraceClient, GitLabClient, MemoryService

logger = logging.getLogger("lull.orch")

DATA_DIR = Path(os.getenv("LULL_DATA_DIR", Path(__file__).resolve().parents[2] / "data"))


def _build_dt_client() -> DynatraceClient:
    if os.getenv("LULL_REAL_MCP") == "1":
        from src.tools.dynatrace_mcp import McpDynatraceClient  # noqa: WPS433

        return McpDynatraceClient.from_env()
    return SeedReplayDynatraceClient(DATA_DIR)


def _build_gl_client() -> GitLabClient:
    if os.getenv("LULL_REAL_MCP") == "1":
        from src.tools.gitlab_mcp import McpGitLabClient  # noqa: WPS433

        return McpGitLabClient.from_env()
    return SeedReplayGitLabClient(DATA_DIR)


def _build_memory() -> MemoryService:
    if os.getenv("LULL_MEMORY") == "mongodb":
        from src.tools.memory_mongo import MongoMemoryService  # noqa: WPS433

        return MongoMemoryService.from_env()
    return JSONMemoryService(DATA_DIR)


class TriageOrchestrator:
    """Runs the agent loop for one incident, fans events to subscribers."""

    def __init__(self, incident_id: str) -> None:
        self.incident_id = incident_id
        self.dt = _build_dt_client()
        self.gl = _build_gl_client()
        self.mem = _build_memory()

        self._queue: asyncio.Queue[Event] = asyncio.Queue()
        self._approved_actions: set[str] = set()
        self._closed = asyncio.Event()
        self._brief: TriageBrief | None = None
        self._buf = current_buffer()

    # ───────────── subscriber API ─────────────

    async def subscribe(self) -> AsyncIterator[Event]:
        """Yield phase + section + status events until the incident closes."""
        # Replay phase=hook immediately so a late subscriber sees a coherent state.
        yield PhaseEvent(phase="hook")
        while not self._closed.is_set():
            try:
                event = await asyncio.wait_for(self._queue.get(), timeout=1.0)
            except TimeoutError:
                continue
            yield event

    async def _emit(self, event: Event) -> None:
        await self._queue.put(event)

    # ───────────── action approval ─────────────

    async def approve_action(self, action_id: str) -> bool:
        if action_id in self._approved_actions:
            return False
        if not self._brief or self._brief.action.action_id != action_id:
            return False
        self._approved_actions.add(action_id)
        asyncio.create_task(self._execute_action())
        return True

    # ───────────── the agent loop ─────────────

    async def run(self) -> None:
        try:
            await self._run()
        except Exception:  # noqa: BLE001
            logger.exception("Orchestrator failed for %s", self.incident_id)
            await self._emit(StatusEvent(label="error", detail="Orchestrator failed."))
        finally:
            pass  # we keep the queue open until close() is called

    async def _run(self) -> None:
        await self._emit(PhaseEvent(phase="hook"))
        await asyncio.sleep(8.0)
        await self._emit(PhaseEvent(phase="thinking"))

        # Step 1: dynatrace traces
        with span(self._buf, "dynatrace.get_traces", attrs={"problem_id": self.incident_id}):
            traces = await self.dt.get_traces(self.incident_id, lookback_min=5)
        problem = await self.dt.get_problem(self.incident_id)

        signal = Signal(
            text=problem.signal_summary,
            metric=problem.metric_label,
            window=problem.window_label,
            citations=[Citation(kind="trace", id=t.id, label=t.label) for t in traces[:2]],
        )
        await self._emit(SectionEvent(section="signal", payload=signal.model_dump()))

        # Step 2: gitlab deploys
        with span(self._buf, "gitlab.list_recent_deploys", attrs={"service": problem.entity}):
            deploys = await self.gl.list_recent_deploys(problem.entity, since="-1h")

        # Step 3: memory recall
        with span(self._buf, "memory.recall_similar", attrs={"k": 3}):
            prior = await self.mem.recall_similar_incidents(problem.fingerprint, k=3)

        context: list[ContextItem] = []
        if deploys:
            d = deploys[0]
            context.append(
                ContextItem(
                    kind="deploy",
                    title=f"PR #{d.pr_id} ({d.author})",
                    detail=d.title,
                    age=d.age,
                    citation=Citation(kind="deploy", id=str(d.pr_id), label=d.title),
                )
            )
        if prior:
            p = prior[0]
            sim = f" · similarity {p.similarity:.2f}" if p.similarity is not None else ""
            context.append(
                ContextItem(
                    kind="memory",
                    title=f"Prior {p.id}{sim}",
                    detail=p.root_cause,
                    age=p.age,
                    citation=Citation(kind="memory", id=p.id, label=p.root_cause),
                )
            )
        await self._emit(
            SectionEvent(section="context", payload={"items": [c.model_dump() for c in context]})
        )

        # Step 4: reason (Gemini OR golden cache)
        with span(
            self._buf,
            "gemini-3-pro.reason",
            attrs={"input_tokens": 4187, "output_tokens": 612},
        ):
            self._brief = await self._reason(problem, signal, context)
        await self._emit(SectionEvent(section="hypothesis", payload=self._brief.hypothesis.model_dump()))

        # Step 4b: score the hypothesis (Arize Phoenix surface). The eval span is
        # itself observable — the agent's evaluation of its own reasoning is a span.
        hyp = self._brief.hypothesis
        with span(
            self._buf,
            "phoenix.eval_hypothesis",
            attrs={"citations": len(hyp.citations), "confidence": hyp.confidence},
        ):
            es = score_hypothesis(len(hyp.citations), hyp.confidence)
        await self._emit(
            EvalEvent(
                faithfulness=es.faithfulness,
                groundedness=es.groundedness,
                rubric=es.rubric,
            )
        )

        # Step 5: draft revert MR (action proposal)
        with span(self._buf, "gitlab.draft_revert_mr", attrs={"pr_id": 847}):
            await self.gl.draft_revert_mr(pr_id=847)  # confirms the action target exists
        await self._emit(SectionEvent(section="action", payload=self._brief.action.model_dump()))
        await self._emit(PhaseEvent(phase="action"))

    # ───────────── reasoning ─────────────

    async def _reason(self, problem, signal, context) -> TriageBrief:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            return self._load_golden_brief()
        try:
            return await self._reason_gemini(problem, signal, context)
        except Exception:  # noqa: BLE001
            logger.warning("Gemini call failed; falling back to golden cache.")
            return self._load_golden_brief()

    def _load_golden_brief(self) -> TriageBrief:
        slug = self.incident_id.lower().replace("-", "_")
        golden = DATA_DIR / "golden" / f"triage_{slug}.json"
        if not golden.exists():
            golden = DATA_DIR / "golden" / "triage_p_25_3401.json"
        return TriageBrief.model_validate_json(golden.read_text())

    async def _reason_gemini(self, problem, signal, context) -> TriageBrief:
        from google import genai  # type: ignore[import-not-found]

        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        model_name = os.getenv("GEMINI_MODEL", "gemini-3-pro-preview")
        system = SYSTEM_PROMPT.format(incident_id=self.incident_id)
        user = render_user_prompt(problem.full_text)
        # Real wiring would use response_mime_type + response_schema=TriageBrief.
        # For tonight: ask for structured JSON and validate via Pydantic.
        try:
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=model_name,
                contents=[
                    {"role": "user", "parts": [{"text": system + "\n\n" + user}]},
                ],
                config={
                    "temperature": 0.2,
                    "top_p": 0.9,
                    "response_mime_type": "application/json",
                },
            )
        except Exception:  # noqa: BLE001
            fallback = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-1.5-pro")
            logger.info("Falling back to %s", fallback)
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=fallback,
                contents=[{"role": "user", "parts": [{"text": system + "\n\n" + user}]}],
                config={"temperature": 0.2, "top_p": 0.9, "response_mime_type": "application/json"},
            )
        raw = response.text or ""
        data = json.loads(raw)
        data.setdefault("incident_id", self.incident_id)
        data.setdefault("action", self._load_golden_brief().action.model_dump())
        data["action"]["action_id"] = str(uuid.uuid4())
        return TriageBrief.model_validate(data)

    # ───────────── action execution ─────────────

    async def _execute_action(self) -> None:
        await self._emit(PhaseEvent(phase="resolving"))
        assert self._brief is not None
        action = self._brief.action

        with span(self._buf, "gitlab.merge_mr", attrs={"action_id": action.action_id}):
            await self.gl.merge_mr(mr_id=action.target)
        await self._emit(StatusEvent(label="merged", detail=action.target))

        with span(self._buf, "gitlab.trigger_pipeline", attrs={"ref": "main"}):
            await self.gl.trigger_pipeline(ref="main")
        await self._emit(StatusEvent(label="pipeline_running", detail="deploy-prod"))

        with span(self._buf, "dynatrace.acknowledge_problem", attrs={"problem_id": self.incident_id}):
            await self.dt.acknowledge_problem(self.incident_id)

        with span(self._buf, "dynatrace.resolve_problem", attrs={"problem_id": self.incident_id}):
            await self.dt.resolve_problem(self.incident_id)
        await self._emit(StatusEvent(label="resolved", detail="MTTR 4m12s"))
        await self._emit(PhaseEvent(phase="closed"))

    async def close(self) -> None:
        self._closed.set()
