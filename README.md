# Lull

> Triages while you sleep.

**Lull is an AI on-call assistant for teams running AI-agent systems in production.** When your production agent misbehaves at 3 a.m. — p95 latency spike, output-quality regression, anomalous tool-call pattern — Lull is already on it. By the time you've reached for your phone, Lull has correlated the alert with your recent deploys, pulled the relevant traces, named the suspect change, and drafted exactly one approve-able remediation. You click. The page closes.

Built on **Gemini 3**, **Google Cloud Agent Builder**, and the **Dynatrace MCP Server**, with **GitLab** as the action surface.

---

## The problem

In 2026 your production systems include AI agents — agents that call tools, generate outputs, ship features. When they break, the existing on-call playbook reads "look at the dashboard, ask the senior engineer, try a rollback." That's a 14-minute mean time to recovery for a kind of failure that didn't exist three years ago.

Two facts about that 14 minutes:
1. Most of it is humans correlating signals they can't see.
2. The agent itself emits more usable evidence than any human dashboard surfaces.

Lull is built for that gap. It is the agent that watches your agents.

## How it works

When a Dynatrace problem fires on an agent-backed service, Lull:

1. **Pulls the live trace pattern** (Dynatrace MCP) — what does the failing agent's last 5 minutes of inference look like?
2. **Pulls the recent code surface** (GitLab MCP) — what changed in the last hour for this service?
3. **Recalls similar prior incidents** (MongoDB hybrid vector + lexical search) — has this fingerprint been seen before, and how similar?
4. **Reasons over all three** (Gemini 3) — produces a structured root-cause hypothesis with cited evidence and a confidence number.
5. **Scores its own hypothesis** (Arize Phoenix) — faithfulness + groundedness, visible before you act.
6. **Drafts a single concrete remediation** — usually a rollback MR with SAST + Secret-Detection pre-cleared.
7. **Waits for the human's approve click.** Lull never auto-executes.
8. On approve, executes the remediation as a sequence of MCP tool calls — each step is observable, each step can be paused.

Every action Lull takes — every tool call, every LLM call, every decision — emits an OpenTelemetry span. Lull is the only on-call assistant whose own behavior is observable in the same dashboard your team already uses for everything else.

## The demo

A scripted replay of P-25-3401 — a p95 latency spike on `agent-checkout-sdr`, a Gemini-powered checkout-recovery agent at a fintech. The replay:

- Loads a real Dynatrace problem context (90 seconds of failed-inference traces)
- Pulls the actual diff of PR #847 (a system-prompt shortening that triggered over-generation)
- Recalls one prior incident with the same fingerprint
- Reasons to a confidence-0.82 hypothesis
- Drafts a revert MR
- Executes the approved rollback as visible tool calls
- Closes the Dynatrace problem and reports the realized MTTR

The scripted incident replay closes in well under two minutes. The whole point: **the human pressed exactly one button.**

## The incident corpus — why this is hard to copy

A competitor can clone the orchestrator in a day. They cannot clone the data.

Lull ships a curated, ground-truth-labelled corpus of **55 AI-agent production failures across 22 distinct failure fingerprints** — token explosion, tool-call loops, prompt-injection exfiltration, hallucinated tool args, retrieval drift, model-version regression, retry-storm cost spikes, PII leakage, and more. Each incident carries a labelled root cause, a Dynatrace-shaped signal, and a ground-truth triage brief.

Every curated brief is **eval-baselined by the same scorer the live EvalPane uses** (`src/obs/phoenix.py`) — not a parallel fiction — and held to a published floor: ≥3 cited evidence items, faithfulness ≥ 0.90, groundedness ≥ 0.80. Current curated mean: **faithfulness 0.94 / groundedness 0.93**. The corpus is regenerated deterministically (`python -m scripts.build_corpus`) and regression-locked by `tests/test_corpus.py`, which also pins the demo incident's eval to exactly 0.94 / 0.91 so the product, narration, and README can never silently disagree.

Query it live: `curl localhost:8000/api/corpus/stats`. This labelled failure-pattern library — not the framework code — is the moat: it is domain knowledge plus a transparent rubric, accumulated, not generated.

## Architecture

```
┌─ Demo Browser ──────────────────────────────────────────────────────────┐
│  Next.js 14 incident-channel UI                                          │
│  — left rail: Dynatrace problem                                          │
│  — center:    agent triage brief (streaming)                             │
│  — right:     action panel (approve button)                              │
│  — bottom:    live OTel trace pane (the agent's own spans)               │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │ HTTP + SSE
                                 ▼
┌─ Agent Backend  (FastAPI on Python 3.12) ───────────────────────────────┐
│  TriageOrchestrator                                                      │
│    └─ Gemini 3 with function-calling                                     │
│         └─ tools:                                                        │
│              · DynatraceClient   (MCP server / seed replay)             │
│              · GitLabClient      (MCP server / seed replay)             │
│              · MemoryService     (MongoDB MCP / local JSON)              │
│              · ActionExecutor    (real ops / scripted)                   │
│    └─ OTel pipeline emits a span for every LLM + tool call               │
└─────────────────────────────────────────────────────────────────────────┘
```

Each tool layer has a swappable implementation. The build ships with seed-replay tools so judges can run the entire demo offline; setting `LULL_REAL_MCP=1` plus the relevant credentials swaps in the real MCP clients.

## Tech stack

- **Gemini 3** (`gemini-3-pro-preview`, with `gemini-1.5-pro` fallback) for structured reasoning.
- **Google Cloud Agent Builder** as the orchestration spine — Gemini function-calling drives the four-tool agent loop.
- **Dynatrace MCP Server** for problem context, traces, and resolution actions.
- **GitLab** as the action surface — drafting revert MRs, running pipelines, gating on SAST + Secret-Detection.
- **MongoDB Atlas** for persistent incident memory — `MemoryService` ships with a real `$vectorSearch` + `$search` hybrid-recall implementation (`LULL_MEMORY=mongodb`), falling back to local JSON when no cluster is configured.
- **Arize Phoenix** for hypothesis evaluation — every triage hypothesis is scored for faithfulness + groundedness, surfaced live in the demo's Eval pane and exported via OpenInference when `PHOENIX_COLLECTOR_ENDPOINT` is set.
- **OpenTelemetry** + OpenInference for first-class agent-action observability.
- **Cloud Run** for the hosted demo URL.
- **GitLab CI** with Dependency-Scanning, SAST, Secret-Detection, and Workload-Identity-Federated deploys to Cloud Run.

## Try the demo

**Watch the 107-second demo:** see the latest [GitHub Release](https://github.com/prathik-anand/lull/releases) (`lull-demo.mp4`).

**Run it yourself in 60 seconds — no API keys, no cloud account:**

```bash
git clone https://github.com/prathik-anand/lull
cd lull
docker compose up
# open http://localhost:3000/demo
```

The full scripted incident (P-25-3401) replays locally end-to-end — the demo path needs nothing but `docker compose up`. A hosted Cloud Run URL is a single `gcloud run deploy` away (the Workload-Identity-Federated deploy job is staged and ready in `.gitlab-ci.yml`); it is intentionally not the path this submission depends on, so a judge can verify the running system in one minute on their own laptop.

No API keys required for the offline replay — the seed implementations ship with the repo. To wire real Gemini 3:

```bash
echo "GEMINI_API_KEY=your_key" > .env
docker compose up
```

To wire real Dynatrace + GitLab MCPs:

```bash
echo "LULL_REAL_MCP=1" >> .env
echo "DT_TENANT_ID=..." >> .env
echo "DT_API_TOKEN=..." >> .env
echo "GITLAB_PROJECT_ID=..." >> .env
echo "GITLAB_TOKEN=..." >> .env
docker compose up
```

See `docs/SETUP.md` for the full env reference.

## Why this matters

Dynatrace's published 2026 prediction names agentic AI complexity as the year's #1 observability frontier: *"each new agent brings its own logic, behavior, and interactions, often acting independently, sometimes unpredictably."* That prediction is the problem statement; Lull is the response.

Three properties we'd defend any judge on:

1. **The agent's reasoning is auditable** — every conclusion is backed by a cited trace ID, deploy ID, or memory ID. There's no "the model says so" in the UX.
2. **The agent never executes without explicit human consent** — exactly one approve click stands between hypothesis and action. This is not a productization concession; it's the only design that survives the SRE judge's "what happens when the agent is wrong" question.
3. **The agent's actions are observable in the same surface as everything else** — OpenTelemetry spans from Lull's own loop flow into Dynatrace, Arize, or any OTel-compliant sink. The agent eats its own dogfood.

## Documentation

- **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** — full system architecture, data flow, MCP integration model
- **[docs/SETUP.md](docs/SETUP.md)** — environment variables, local setup, real-MCP wiring
- **[docs/TECHNICAL_WRITEUP.md](docs/TECHNICAL_WRITEUP.md)** — the agent loop, prompt design, OTel instrumentation, evaluation approach

## License

[MIT](LICENSE)

## Acknowledgments

Built for the [Google Cloud Rapid Agent Hackathon](https://rapid-agent.devpost.com/) (Dynatrace track primary, GitLab track stretch). Partner technology used: Gemini 3, Google Cloud Agent Builder, Dynatrace MCP Server, GitLab.
