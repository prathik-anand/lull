"""Smoke tests — orchestrator runs end-to-end with seed-replay tools."""

from __future__ import annotations

import asyncio
import contextlib

import pytest

from src.agent.orchestrator import TriageOrchestrator


@pytest.mark.asyncio
async def test_runs_end_to_end_with_seed_replay() -> None:
    orch = TriageOrchestrator(incident_id="P-25-3401")
    task = asyncio.create_task(orch.run())

    seen_phases = set()
    seen_sections = set()

    async def consume() -> None:
        async for event in orch.subscribe():
            if event.kind == "phase":
                seen_phases.add(event.phase)
            elif event.kind == "section":
                seen_sections.add(event.section)
            if "action" in seen_phases or "action" in seen_sections:
                break

    # _run sleeps 8s on `hook`, so total runtime ~ 8s + tool delays. 20s buffer.
    await asyncio.wait_for(asyncio.gather(consume()), timeout=20.0)
    await orch.close()
    task.cancel()
    # run() may have already completed normally (action phase reached) — either way,
    # ensure the task is finished and don't leak it.
    with contextlib.suppress(asyncio.CancelledError):
        await task

    assert "signal" in seen_sections
    assert "context" in seen_sections
    assert "hypothesis" in seen_sections
    assert "action" in seen_sections


@pytest.mark.asyncio
async def test_golden_brief_validates() -> None:
    from pathlib import Path

    from src.agent.models import TriageBrief

    here = Path(__file__).resolve().parents[1] / "data" / "golden" / "triage_p_25_3401.json"
    brief = TriageBrief.model_validate_json(here.read_text())
    assert brief.incident_id == "P-25-3401"
    assert 0.0 <= brief.hypothesis.confidence <= 1.0
    assert brief.action.action_id
    assert len(brief.context) >= 1
