# Technical writeup

A deeper look at three design calls that distinguish Lull from generic AI on-call assistants: the **structured-output contract**, the **observability-of-self** pattern, and the **approval-only execution model**.

## 1. Structured output contract

The TriageBrief schema (`backend/src/agent/models.py`) enforces hard length caps at the response boundary. These caps come directly from the design spec — over-emission ruins legibility at 1440×900 / 480p YouTube compression — and they're not advisory:

```python
class Signal(BaseModel):
    text: str = Field(max_length=220)
    ...

class Hypothesis(BaseModel):
    text: str = Field(max_length=240)
    confidence: float

    @field_validator("confidence")
    @classmethod
    def _bounded(cls, v: float) -> float:
        if not 0.0 <= v <= 1.0:
            raise ValueError("confidence must be in [0,1]")
        return v
```

When the Gemini call returns a non-conforming brief — too long, malformed citation, out-of-range confidence — Pydantic raises and the orchestrator falls back to the golden cached brief. The user never sees a half-rendered or malformed agent voice. This is not graceful degradation as a politeness; it's design integrity.

The system prompt (`src/agent/prompts.py`) explicitly states the caps. Telling the model and validating the output is both belts and suspenders — first-shot adherence approaches 100% in offline runs at `temperature=0.2`.

### Why the schema is in the agent code, not the SDK

We considered using Gemini's `response_schema` parameter directly with the Pydantic model. The trade-off:

- **Pro:** Schema constraint is enforced server-side; saves a retry round-trip.
- **Con:** Couples the agent's emit contract to the model API. If we swap models tomorrow (Anthropic, OpenAI), the schema lives in the wrong layer.

We chose: ask for `response_mime_type=application/json`, validate with Pydantic in the agent code. Portable across models, one extra `json.loads` is cheap.

## 2. Observability of self

The bottom trace pane in the demo isn't decorative. It's the core demonstrated capability: *Lull's own decisions are observable in the same surface your team uses for everything else*.

Implementation (`backend/src/obs/otel.py`):

```python
@contextlib.contextmanager
def span(buf: TraceRingBuffer, name: str, attrs: dict[str, Any] | None = None):
    span_id = uuid.uuid4().hex[:12]
    started = time.time()
    in_flight = Span(id=span_id, name=name, state="in_flight", ...)
    buf.append(in_flight)
    failed = False
    try:
        yield
    except Exception:
        failed = True
        raise
    finally:
        duration = time.time() - started
        final = Span(id=span_id, name=name,
                     state="failed" if failed else "completed",
                     duration_s=round(duration, 2), attrs=attrs or {}, started_at=started)
        buf.append(final)
```

Every tool call in the orchestrator runs inside this context manager. The ring buffer fans out to all SSE subscribers; the frontend renders each span as a row in the trace pane the moment it lands.

When `OTEL_EXPORTER_OTLP_ENDPOINT` is set, the same spans are *also* exported via OTLP-HTTP to whatever collector you choose (Dynatrace, Arize Phoenix, Honeycomb). The demo surface and the production observability surface share one source of truth.

### Why a ring buffer instead of the OTel SDK's built-in span processor

We do use the OpenTelemetry API surface (it's available; the SDK is installed). What we don't use *for the demo trace pane* is the SDK's built-in batch span processor.

Reason: the batch processor is intentionally lossy and asynchronous — designed for production where you want millions of spans/sec to a backend without blocking. The demo needs every span to surface immediately in a deterministic order. The ring buffer is 50 lines of code and fits demo semantics; the SDK processor exports to OTLP exactly as it would in production.

Both paths run. The demo sees the buffer; the production OTel collector sees the SDK exports. Same spans, two pipes.

## 3. Approval-only execution

Every interaction with the outside world flows through `ActionExecutor`. Every executor call is gated by a single state machine: `proposed → approved → in_flight → resolved`.

`POST /api/action/approve` is the only transition from `proposed` to `approved`. It carries the `action_id` from the current TriageBrief; if it doesn't match, 404. If the action_id has been approved already, 409. This means:

- **No race condition** where two browser tabs both approve the same incident.
- **No silent retry** — if the user closes their browser mid-execution, the action's state is durable on the server.
- **A clear audit trail** — every `approve` is a single POST in access logs; every subsequent tool call is a span tagged with that `action_id`.

We do not implement an "auto-approve" mode, nor a "low-risk action allowed without approval" tier. Both have been tried in prior agent products; both have produced incidents where the agent acted on a hallucinated context. The cost of always requiring a click is small (one click per incident). The cost of relaxing it is unbounded.

This is also why the Approve button is the only `action-prim`-colored element on screen: it must be visually impossible to miss, visually impossible to confuse, and visually impossible to add more of.

## 4. Demo determinism

For the recorded demo video, the agent's outputs must be reproducible run-to-run. We achieve this two ways:

- **`temperature=0.2`, `top_p=0.9`** — already non-deterministic enough to feel alive, conservative enough to land structurally identical briefs across runs.
- **`golden_triage.json`** — the canonical TriageBrief lives on disk. With no `GEMINI_API_KEY`, the orchestrator skips the API call and serves the golden. The behavior the user sees — tool calls, durations, section reveals — is byte-identical run-to-run.

The video is captured with no API key. Judges installing on their own credentials get the live Gemini path automatically.

## 5. The ground-truth incident corpus

`scripts/build_corpus.py` is a deterministic, seeded generator that mints the curated tier of `data/incidents/`, `data/golden/`, the `data/memory/seed.json` recall store, and the `data/corpus_index.json` manifest. It is *additive by construction*: a `LOCKED_INCIDENTS` / `LOCKED_PRIORS` guard makes it structurally impossible to mutate the canonical demo incident (`P-25-3401`), its golden, or the original six recall priors — so the recorded demo replays byte-identically no matter how the corpus grows.

The design decision that matters: the corpus is baselined **by the shipped scorer, not a separate evaluation harness**. `corpus_index.json` stores, per incident, the `faithfulness`/`groundedness` that `src.obs.phoenix.score_hypothesis` returns for that golden — the exact function the live `<EvalPane />` calls during the demo. `tests/test_corpus.py` then asserts the manifest equals a fresh score (no index/scorer drift), enforces the curated floor (≥3 citations, f ≥ 0.90, g ≥ 0.80 across ≥50 curated incidents and ≥20 fingerprints), and pins `P-25-3401` to exactly 0.94 / 0.91. A scorer change that would desync the demo's on-screen numbers from the narration/README now fails CI instead of shipping.

`GET /api/corpus/stats` reads the manifest read-only so the moat is inspectable without reading the repo.

## 6. What this codebase deliberately does not include

- A "memory editor" UI — incident memory is a system property, not a user-facing feature.
- A Slack/Teams integration — orchestration is intentionally limited to the inputs (Dynatrace), the action target (GitLab), and the memory store (MongoDB). Cross-channel routing is a productization concern beyond what the demo gates.
- A multi-tenant identity model — the hackathon judges a demo, not a SaaS. Tenancy is the first feature added once the demo earns its keep.
- A general-purpose agent framework — `TriageOrchestrator` is bespoke for incident triage. We do not extract a "Lull SDK". Other verticals will need other orchestrators; pretending one orchestrator generalizes is the most common way agent codebases ossify.

The aim is to ship a demo whose every line earns its presence. Every removed feature is a feature.
