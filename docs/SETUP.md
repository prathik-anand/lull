# Setup

## Run the offline demo (no API keys required)

```bash
git clone https://github.com/prathik-anand/lull
cd lull
docker compose up
# wait for "Application startup complete." in backend logs (~5s)
open http://localhost:3000/demo
```

Click **▶ Replay incident** at the bottom-right of the demo surface. The agent's triage brief streams in over ~30 seconds; click **Approve rollback** when the action panel lights up.

The full replay runs in ~90 seconds and uses zero external services — every tool call returns from local seed data.

## Wire real Gemini 3

To use a live Gemini model for the reasoning step:

```bash
cat > .env <<EOF
GEMINI_API_KEY=your_google_ai_studio_or_vertex_key
GEMINI_MODEL=gemini-3-pro-preview
GEMINI_FALLBACK_MODEL=gemini-1.5-pro
EOF
docker compose up --build
```

If the chosen model returns a quota error or invalid response, Lull falls back to the fallback model. If both fail, Lull serves the golden cached brief — the demo never stalls.

## Wire real MCP servers

```bash
cat >> .env <<EOF
LULL_REAL_MCP=1
DT_TENANT_ID=abc12345
DT_API_TOKEN=dt0c01.xxxx
GITLAB_PROJECT_ID=12345678
GITLAB_TOKEN=glpat-xxxx
EOF
docker compose up --build
```

When `LULL_REAL_MCP=1`, the backend constructs MCP clients for Dynatrace and GitLab in place of the seed-replay implementations. **The orchestrator's behavior is identical** — only the data source changes.

## Wire MongoDB-backed memory

```bash
cat >> .env <<EOF
LULL_MEMORY=mongodb
MONGODB_URI=mongodb+srv://...
MONGODB_DB=lull
EOF
```

The `JSONMemoryService` is swapped for the MongoDB-backed implementation (MongoDB MCP Server). Memory persists across incidents and grows over time.

## Wire Dynatrace OTel export

```bash
cat >> .env <<EOF
OTEL_EXPORTER_OTLP_ENDPOINT=https://${DT_TENANT_ID}.live.dynatrace.com/api/v2/otlp
OTEL_EXPORTER_OTLP_HEADERS=Authorization=Api-Token ${DT_API_TOKEN}
EOF
```

Lull's own spans show up in Davis as agent-action telemetry alongside your application's existing traces.

## Environment variable reference

| Variable                       | Default                       | Purpose                                    |
|--------------------------------|-------------------------------|--------------------------------------------|
| `LULL_REAL_MCP`                | `0`                           | `1` → use real Dynatrace/GitLab MCP        |
| `LULL_MEMORY`                  | `json`                        | `mongodb` → use MongoDB MCP for memory     |
| `GEMINI_API_KEY`               | _(unset)_                     | If unset, golden brief is served           |
| `GEMINI_MODEL`                 | `gemini-3-pro-preview`        | Primary reasoning model                    |
| `GEMINI_FALLBACK_MODEL`        | `gemini-1.5-pro`              | Fallback when primary fails                |
| `DT_TENANT_ID`                 | _(unset)_                     | Dynatrace environment                      |
| `DT_API_TOKEN`                 | _(unset)_                     | Dynatrace API token                        |
| `GITLAB_PROJECT_ID`            | _(unset)_                     | GitLab project for MR drafting             |
| `GITLAB_TOKEN`                 | _(unset)_                     | GitLab PAT or job token                    |
| `MONGODB_URI`                  | _(unset)_                     | MongoDB Atlas connection string            |
| `MONGODB_DB`                   | `lull`                        | MongoDB DB name                            |
| `OTEL_EXPORTER_OTLP_ENDPOINT`  | _(unset)_                     | OTel collector URL (e.g. Davis OTLP)       |
| `OTEL_EXPORTER_OTLP_HEADERS`   | _(unset)_                     | Bearer/api-token headers                   |
| `NEXT_PUBLIC_BACKEND_URL`      | `http://localhost:8080`       | Frontend → backend URL                     |
| `NEXT_PUBLIC_BUILD_ID`         | `dev`                         | Shown in header build stamp                |

## Develop without Docker

```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[test]"
uvicorn src.main:app --reload --port 8080

# frontend (separate terminal)
cd frontend
npm install
NEXT_PUBLIC_BACKEND_URL=http://localhost:8080 npm run dev
# open http://localhost:3000/demo
```

## Run the test suite

```bash
cd backend
pytest -q
```

Two smoke tests: orchestrator runs end-to-end with seed-replay tools; golden brief validates against the Pydantic schema.

## Deploy to Cloud Run

The `.gitlab-ci.yml` pipeline builds + pushes container images and deploys via Workload Identity Federation. Required GitLab CI/CD variables:

```
GCP_PROJECT_NUMBER       # the numeric GCP project number
GCP_WIF_POOL             # workload identity pool ID
GCP_WIF_PROVIDER         # provider ID inside the pool
GCP_SA_EMAIL             # Cloud Run runtime SA, granted run.admin + iam.serviceAccountTokenCreator
```

Push to `main` and the `deploy-cloud-run` job lights up.
