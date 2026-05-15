# Architecture

Lull is a **single agent** with a four-tool function-calling loop, an OpenTelemetry pipeline, and a thin streaming UI. The single design call: *every step of the agent — every tool call, every LLM call, every decision — emits an OTel span the user can see in the same surface they'd use for any other production system*.

## System diagram

```
                                 ┌────────────────────────────────┐
                                 │  Dynatrace (problem source)    │
                                 │   webhook → /api/incident/...  │
                                 └───────────────┬────────────────┘
                                                 │
┌──────────────────────────┐                     ▼
│  Demo Browser (Next.js)  │     ┌─────────────────────────────────────────┐
│  · IncidentRail          │     │  Backend (FastAPI on Cloud Run)         │
│  · TriageBrief (stream)  │◀────│   ─ TriageOrchestrator                  │
│  · ActionPanel           │ SSE │       └── Gemini 3 function-calling     │
│  · TracePane (the agent  │     │            ├── DynatraceClient (MCP)    │
│    eats its own spans)   │     │            ├── GitLabClient (MCP)       │
└──────────────────────────┘     │            ├── MemoryService (Mongo MCP) │
                                 │            └── ActionExecutor           │
                                 │   ─ OTel ring buffer                    │
                                 │   ─ POST /api/action/approve            │
                                 └────────────────┬────────────────────────┘
                                                  │ side-band
                                                  ▼
                          ┌────────────────────────────────────────────────┐
                          │  OTel collector → Dynatrace (or Arize Phoenix) │
                          └────────────────────────────────────────────────┘
```

## Why a single orchestrator (not multi-agent)

The brief and the CEO review (`.planning/ceo_review.md`) deliberately defer multi-agent split to v1.1. Tonight's MVP is one orchestrator that calls 4 tools in a fixed sequence. The reasons:

1. The demo's wow moment is the **structured triage brief + one approve button**, not the agent topology. A judge watching the video cannot distinguish "one agent calling 4 tools" from "three agents collaborating" unless we make the topology a UI element.
2. Multi-agent introduces coordination failure modes (one agent waits on another, deadlocks, partial state) that we don't have time to design around tonight.
3. The OTel trace pane already shows the agent's distinct "voices" (each tool call is a span with a distinct verb), giving the audible feel of multiple actors without the engineering cost.

The architecture leaves named seams where the split will happen in v1.1:
- `TriageOrchestrator._reason` becomes `HypothesisAgent.reason`
- the action flow inside `_execute_action` becomes `ActionAgent.execute`
- a top-level `Coordinator` routes events between them
- an `EvalAgent` (Arize-style) scores the hypothesis before action proposal goes to the user

## The agent loop

```
1. dynatrace_get_traces(P-25-3401)          → Trace[]
2. gitlab_list_recent_deploys(svc, "-1h")   → Deploy[]
3. memory_recall_similar(fingerprint)       → PastIncident[]
4. gemini-3-pro.reason({signals, ctx, mem}) → TriageBrief (structured)
5. gitlab_draft_revert_mr(847)              → DraftMR
6. [emit action proposal; wait for human approve]
7. on approve:
     gitlab_merge_mr(revert-847)
     gitlab_trigger_pipeline("main")
     dynatrace_acknowledge_problem(P-25-3401)
     dynatrace_resolve_problem(P-25-3401)
```

The order is hard-coded in `src/agent/orchestrator.py::_run`. Earlier versions allowed the LLM to pick the order — the order randomized, the demo became confusing, and the section reveal in the UI was less legible. Fixing the order improves both correctness AND legibility.

## OTel pipeline

We export OpenTelemetry spans using the OTLP-HTTP exporter. Two destinations:

1. **Local ring buffer** (`TraceRingBuffer`, capacity 512) — drives the bottom trace pane via `/api/trace/stream` (SSE). This is what the user sees during the demo.
2. **External OTel collector** — only if `OTEL_EXPORTER_OTLP_ENDPOINT` is set. In production, this is the Dynatrace OTel endpoint (`https://<tenant>.live.dynatrace.com/api/v2/otlp`). Spans surface in Davis as agent-action events the team can correlate with their other production telemetry.

Every span carries semantic attributes (Dynatrace problem ID, GitLab PR ID, model name, input/output token counts) so the resulting trace works for both **demo legibility** and **production observability** — same surface, two audiences.

## MCP integrations

Each tool layer has a **Protocol** (in `src/tools/protocols.py`) and one or more implementations:

| Tool          | Seed-replay (default)               | Real-MCP (`LULL_REAL_MCP=1`)                    |
|---------------|-------------------------------------|-------------------------------------------------|
| Dynatrace     | `SeedReplayDynatraceClient`          | Dynatrace MCP Server (HTTP, env-id + API token) |
| GitLab        | `SeedReplayGitLabClient`             | GitLab REST + GitLab MCP Server                 |
| Memory        | `JSONMemoryService` (local)          | MongoDB MCP Server (Atlas)                      |
| Action exec   | scripted (delays + mock returns)     | real ops (gated by approval click + WIF)        |

The seed-replay path lets a judge run the full demo on a laptop with zero credentials — the agent's behavior is identical, the data is canned.

## Frontend state

The frontend uses a single Zustand store (`frontend/lib/store.ts`) keyed by phase + section. The SSE stream from the backend is the only source of truth — there is no client-side simulation. This is intentional: the agent's pace IS the demo's pace; we don't fake it.

`Phase` transitions:

```
idle  → (Replay button)  → hook
hook  → (8s timer)        → thinking
thinking → (after action section streamed) → action
action  → (Approve click) → resolving
resolving → (after dynatrace.resolve_problem) → closed
closed → (Replay button)  → idle
```

## Security model

- **No service-account keys.** Cloud Run deploys via GitLab Workload Identity Federation; tokens are short-lived and audience-scoped.
- **Approvals are mandatory.** Lull cannot execute any action without `POST /api/action/approve` carrying a CSRF token tied to the action_id. Approvals are idempotent — repeated calls return 409.
- **Tool boundaries are typed and length-capped.** Pydantic models on the response side reject any TriageBrief that exceeds the documented length budgets.
- **GitLab CI gates every deploy** with Dependency-Scanning, SAST, and Secret-Detection — the same gates Lull's drafted MRs run through before the approve button enables.

## What's deferred to v1.1

- **MongoDB MCP** for incident memory (interface present, JSON-backed today)
- **Multi-agent split** (HypothesisAgent + ActionAgent + EvalAgent + Coordinator)
- **Arize Phoenix** instrumentation (separate partner track submission)
- **Postmortem auto-draft** (the closing flow currently only resolves the Dynatrace problem)
- **Real-time WIF auth wiring** (the GitLab CI pipeline has the structure; the GCP federation pool is staged but not wired into prod)
