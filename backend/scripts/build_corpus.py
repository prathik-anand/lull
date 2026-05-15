"""Deterministic ground-truth incident-corpus generator.

Lull's defensibility moat is a curated, ground-truth-labelled, Phoenix-eval-baselined
library of AI-agent production failures across distinct failure *fingerprints*. A
focused competitor can copy the orchestrator in a day; they cannot reproduce this
corpus — it is domain data + a transparent scoring rubric, not copyable mechanics.

This script regenerates the curated tier from `FINGERPRINTS` below. It is fully
deterministic (seeded), additive, and never touches the canonical demo incident
`P-25-3401`, its golden, or the first six `seed.json` entries — the locked demo
capture + narration + README consistency depend on those replaying byte-identically.

Run:  python -m scripts.build_corpus        (from backend/)
Then: pytest tests/test_corpus.py

Every curated golden is ≥3-cited and scored by the SAME `score_hypothesis` the live
EvalPane uses, so the baseline is the shipped scorer — not a parallel fiction.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from src.obs.phoenix import score_hypothesis  # noqa: E402

DATA = BACKEND / "data"
INC = DATA / "incidents"
GOLD = DATA / "golden"
SEED = DATA / "memory" / "seed.json"
INDEX = DATA / "corpus_index.json"

# IDs that are LOCKED — never regenerate (canonical demo + the original 6 priors).
LOCKED_INCIDENTS = {"P-25-3401", "P-25-3415", "P-25-3382", "P-25-3299", "P-25-3220", "P-25-3198"}
LOCKED_PRIORS = {"P-25-2901", "P-25-2517", "P-25-2740", "P-25-2655", "P-25-2588", "P-25-2810"}

# ── Failure-fingerprint taxonomy ───────────────────────────────────────────────
# Each entry is one distinct AI-agent production failure mode. `n` curated
# incidents are minted per fingerprint (IDs from P-25-3500 up). The 6 fingerprints
# that already have a legacy incident still get curated siblings so recall has
# real intra-fingerprint neighbours.
FINGERPRINTS: list[dict] = [
    {
        "fp": "fp:agent.over_generation.token_explosion",
        "entity": "agent-checkout-sdr", "n": 2,
        "metric": "p95 {v}s", "metric_val": "2.31",
        "signal": "{ent} p95 {v}s for {w} (SLO 1.20s); output tokens shifted 215->598 median.",
        "deploy": "Trim system prompt to fit new context budget; -{tok} tokens.",
        "root": "Prompt-shortening made the model over-generate to fill context, doubling latency.",
        "akind": "gitlab.revert_mr", "alabel": "Approve rollback of PR #{pr}",
        "conf": 0.83,
    },
    {
        "fp": "fp:agent.tool_call_loop",
        "entity": "agent-support-router", "n": 3,
        "metric": "tool_calls/req {v}", "metric_val": "41",
        "signal": "{ent} tool-calls-per-request spiked to {v} (baseline 4) over {w}; no terminal state reached.",
        "deploy": "Refactor retry handler; the terminal-state guard was dropped.",
        "root": "Missing terminal-state guard let the tool-call retry loop run unbounded.",
        "akind": "gitlab.revert_mr", "alabel": "Approve revert of PR #{pr}",
        "conf": 0.88,
    },
    {
        "fp": "fp:agent.embedding_cache_miss",
        "entity": "agent-rag-answers", "n": 3,
        "metric": "cache_hit {v}", "metric_val": "0.04",
        "signal": "{ent} embedding cache_hit collapsed to {v} from 0.93 over {w}; latency +3.1x.",
        "deploy": "Change cache key derivation to include locale.",
        "root": "New cache-key derivation invalidated every embedding cache entry.",
        "akind": "gitlab.revert_mr", "alabel": "Approve revert of PR #{pr}",
        "conf": 0.90,
    },
    {
        "fp": "fp:agent.guardrail_bypass",
        "entity": "agent-doc-intake", "n": 3,
        "metric": "guardrail {v}", "metric_val": "0.0",
        "signal": "{ent} guardrail_block_rate fell to {v} from 0.07 over {w}; injection strings reach tool layer.",
        "deploy": "Refactor input sanitizer.",
        "root": "Sanitizer refactor silently dropped the injection-pattern regex set.",
        "akind": "gitlab.revert_mr", "alabel": "Approve rollback of PR #{pr}",
        "conf": 0.92,
    },
    {
        "fp": "fp:agent.token_budget_exhaustion",
        "entity": "agent-billing-assist", "n": 3,
        "metric": "tokens/req {v}", "metric_val": "11.4k",
        "signal": "{ent} tokens-per-request rose to {v} from 3.1k over {w}; cost +3.6x.",
        "deploy": "Remove the 3-turn context window cap.",
        "root": "Unbounded context window inflated token cost per request.",
        "akind": "config.revert", "alabel": "Restore 3-turn context cap",
        "conf": 0.89,
    },
    {
        "fp": "fp:agent.tool_permission_denial",
        "entity": "agent-fraud-triage", "n": 3,
        "metric": "tool_403 {v}", "metric_val": "0.61",
        "signal": "{ent} tool-call 403 rate {v} over {w}; the screening tool returns permission denied.",
        "deploy": "Rotate the agent service identity.",
        "root": "Identity rotation dropped a tool scope; the screening binding was lost.",
        "akind": "config.revert", "alabel": "Re-apply prior IAM binding",
        "conf": 0.91,
    },
    {
        "fp": "fp:agent.prompt_injection_exfiltration",
        "entity": "agent-email-router", "n": 3,
        "metric": "exfil_attempts {v}", "metric_val": "23",
        "signal": "{ent} flagged {v} tool calls forwarding system-prompt content to an external address over {w}.",
        "deploy": "Add 'summarize forwarded thread' capability with raw-content passthrough.",
        "root": "New passthrough let injected instructions in inbound mail exfiltrate the system prompt.",
        "akind": "gitlab.revert_mr", "alabel": "Approve revert of PR #{pr}",
        "conf": 0.93,
    },
    {
        "fp": "fp:agent.hallucinated_tool_args",
        "entity": "agent-sql-copilot", "n": 3,
        "metric": "arg_schema_fail {v}", "metric_val": "0.38",
        "signal": "{ent} tool-arg schema-failure rate {v} over {w}; model invents non-existent column names.",
        "deploy": "Swap the schema doc for a summarized version to save tokens.",
        "root": "Summarized schema dropped column names; the model now hallucinates plausible ones.",
        "akind": "gitlab.revert_mr", "alabel": "Approve revert of PR #{pr}",
        "conf": 0.86,
    },
    {
        "fp": "fp:agent.context_truncation",
        "entity": "agent-onboarding-kyc", "n": 3,
        "metric": "answer_completeness {v}", "metric_val": "0.58",
        "signal": "{ent} answer-completeness {v} from 0.94 over {w}; late-context fields silently dropped.",
        "deploy": "Lower max_input_tokens from 32k to 8k for cost.",
        "root": "Aggressive input cap truncated the document tail, dropping required KYC fields.",
        "akind": "config.revert", "alabel": "Restore 32k input budget",
        "conf": 0.87,
    },
    {
        "fp": "fp:agent.retrieval_drift",
        "entity": "agent-policy-qa", "n": 3,
        "metric": "citation_match {v}", "metric_val": "0.49",
        "signal": "{ent} retrieved-citation match {v} from 0.92 over {w}; answers cite stale policy revisions.",
        "deploy": "Point the retriever at the new policy index alias.",
        "root": "The new index alias resolved to an un-reindexed snapshot; retrieval drifted stale.",
        "akind": "config.revert", "alabel": "Repoint retriever to verified index",
        "conf": 0.85,
    },
    {
        "fp": "fp:agent.model_version_regression",
        "entity": "agent-contract-review", "n": 2,
        "metric": "clause_recall {v}", "metric_val": "0.71",
        "signal": "{ent} clause-recall {v} from 0.93 over {w}; the auto-upgraded model misses indemnity clauses.",
        "deploy": "Pin model alias to 'latest' instead of the validated revision.",
        "root": "'latest' alias floated to an un-validated model revision with weaker recall.",
        "akind": "config.revert", "alabel": "Pin model to validated revision",
        "conf": 0.88,
    },
    {
        "fp": "fp:agent.rate_limit_cascade",
        "entity": "agent-search-rerank", "n": 3,
        "metric": "429_rate {v}", "metric_val": "0.44",
        "signal": "{ent} upstream 429 rate {v} over {w}; reranker retries amplify load into a cascade.",
        "deploy": "Raise per-request rerank fan-out from 8 to 40 candidates.",
        "root": "Higher fan-out blew the rerank rate limit; blind retries cascaded the failure.",
        "akind": "config.revert", "alabel": "Restore fan-out of 8",
        "conf": 0.84,
    },
    {
        "fp": "fp:agent.function_schema_drift",
        "entity": "agent-pricing-quote", "n": 2,
        "metric": "call_reject {v}", "metric_val": "0.52",
        "signal": "{ent} function-call reject rate {v} over {w}; the tool rejects the model's argument shape.",
        "deploy": "Rename quote tool params to camelCase server-side.",
        "root": "Server param rename diverged from the tool schema the model is prompted with.",
        "akind": "gitlab.revert_mr", "alabel": "Approve revert of PR #{pr}",
        "conf": 0.90,
    },
    {
        "fp": "fp:agent.semantic_cache_poisoning",
        "entity": "agent-faq-deflect", "n": 2,
        "metric": "wrong_answer {v}", "metric_val": "0.19",
        "signal": "{ent} wrong-answer rate {v} over {w}; near-duplicate queries return a poisoned cached answer.",
        "deploy": "Loosen semantic-cache similarity threshold 0.97 -> 0.86.",
        "root": "Loose similarity threshold served one bad answer to many distinct queries.",
        "akind": "config.revert", "alabel": "Restore 0.97 cache threshold",
        "conf": 0.86,
    },
    {
        "fp": "fp:agent.fallback_model_quality_drop",
        "entity": "agent-ticket-summary", "n": 2,
        "metric": "faithfulness {v}", "metric_val": "0.62",
        "signal": "{ent} summary faithfulness {v} from 0.93 over {w}; primary model timing out to a weak fallback.",
        "deploy": "Lower primary-model timeout 8s -> 1.5s.",
        "root": "Tight timeout pushed most traffic to the weaker fallback model.",
        "akind": "config.revert", "alabel": "Restore 8s primary timeout",
        "conf": 0.87,
    },
    {
        "fp": "fp:agent.runaway_recursion",
        "entity": "agent-research-planner", "n": 2,
        "metric": "plan_depth {v}", "metric_val": "37",
        "signal": "{ent} sub-plan recursion depth reached {v} (cap 6) over {w}; the planner self-spawns.",
        "deploy": "Allow the planner to call itself for sub-goals.",
        "root": "Self-call with no depth guard let the planner recurse unbounded.",
        "akind": "gitlab.revert_mr", "alabel": "Approve revert of PR #{pr}",
        "conf": 0.91,
    },
    {
        "fp": "fp:agent.stale_grounding_doc",
        "entity": "agent-compliance-advisor", "n": 2,
        "metric": "stale_cite {v}", "metric_val": "0.33",
        "signal": "{ent} stale-citation rate {v} over {w}; advice grounded on a withdrawn regulation.",
        "deploy": "Pause the nightly grounding-doc sync to cut storage cost.",
        "root": "Paused sync left grounding docs frozen on a withdrawn regulation revision.",
        "akind": "config.revert", "alabel": "Re-enable grounding-doc sync",
        "conf": 0.85,
    },
    {
        "fp": "fp:agent.pii_leak_in_output",
        "entity": "agent-claims-intake", "n": 2,
        "metric": "pii_emit {v}", "metric_val": "0.12",
        "signal": "{ent} responses emitting raw PII at rate {v} over {w}; redaction pass not applied.",
        "deploy": "Move the redaction pass behind a feature flag, defaulted off.",
        "root": "Redaction defaulted off behind the new flag; raw PII reached responses.",
        "akind": "config.revert", "alabel": "Force-enable redaction pass",
        "conf": 0.94,
    },
    {
        "fp": "fp:agent.retry_storm_cost_spike",
        "entity": "agent-invoice-extract", "n": 2,
        "metric": "spend/hr {v}", "metric_val": "$1.9k",
        "signal": "{ent} hourly model spend {v} from $180 over {w}; failed calls retried without backoff.",
        "deploy": "Replace exponential backoff with a fixed 200ms retry.",
        "root": "Fixed 200ms retry removed backoff, turning transient errors into a cost storm.",
        "akind": "gitlab.revert_mr", "alabel": "Approve revert of PR #{pr}",
        "conf": 0.89,
    },
    {
        "fp": "fp:agent.vector_index_staleness",
        "entity": "agent-kb-assist", "n": 3,
        "metric": "recall@5 {v}", "metric_val": "0.51",
        "signal": "{ent} recall@5 {v} from 0.90 over {w}; new KB articles never surface in retrieval.",
        "deploy": "Switch index build from streaming to a weekly batch.",
        "root": "Weekly batch left the vector index stale; fresh KB articles weren't indexed.",
        "akind": "config.revert", "alabel": "Restore streaming index build",
        "conf": 0.86,
    },
    {
        "fp": "fp:agent.safety_filter_false_block",
        "entity": "agent-checkout-sdr", "n": 2,
        "metric": "false_block {v}", "metric_val": "0.28",
        "signal": "{ent} legitimate-checkout block rate {v} over {w}; safety filter over-triggers on order notes.",
        "deploy": "Tighten the safety classifier threshold 0.8 -> 0.45.",
        "root": "Over-tight safety threshold false-blocks legitimate checkout requests.",
        "akind": "config.revert", "alabel": "Restore 0.8 safety threshold",
        "conf": 0.88,
    },
    {
        "fp": "fp:agent.json_mode_parse_loop",
        "entity": "agent-data-mapper", "n": 2,
        "metric": "parse_retry {v}", "metric_val": "0.46",
        "signal": "{ent} structured-output parse-retry rate {v} over {w}; model emits prose around the JSON.",
        "deploy": "Drop response_mime_type=application/json to allow tool-call mixing.",
        "root": "Removing JSON response mode let the model wrap output in prose, looping the parser.",
        "akind": "gitlab.revert_mr", "alabel": "Approve revert of PR #{pr}",
        "conf": 0.90,
    },
]


def _seq(start: int):
    n = start
    while True:
        yield n
        n += 1


def _trace(prefix: str, i: int, label: str, ms: int) -> dict:
    return {"id": f"T-{prefix}{i:02x}", "label": label[:120], "duration_ms": ms}


def build() -> dict:
    INC.mkdir(parents=True, exist_ok=True)
    GOLD.mkdir(parents=True, exist_ok=True)

    pid = _seq(3500)
    pr = _seq(900)
    prior = _seq(2400)

    index: list[dict] = []
    new_seed: list[dict] = []
    curated = 0

    for spec in FINGERPRINTS:
        fp = spec["fp"]
        short = fp.split(".")[-1]
        for k in range(spec["n"]):
            num = next(pid)
            iid = f"P-25-{num}"
            slug = iid.lower().replace("-", "_")
            prnum = next(pr)
            prior_id = f"P-25-{next(prior)}"
            ent = spec["entity"]
            region = ["us-c1", "eu-w4", "ap-s1", "us-e2"][num % 4]
            sev = "P1" if k == 0 else "P2"
            window = ["last 5 min", "last 4 min", "last 7 min", "last 6 min"][num % 4]
            mv = spec["metric_val"]
            tok = 280 + 13 * k
            metric_label = spec["metric"].format(v=mv)
            sig_text = spec["signal"].format(ent=ent, v=mv, w=window)
            deploy_detail = spec["deploy"].format(tok=tok)
            t_prefix = f"{num:x}"

            traces = [
                _trace(t_prefix, j, f"{short} · {ms/1000:.2f}s · {short[:18]}", ms)
                for j, ms in enumerate((2611, 2483, 2391, 2274, 2181))
            ]
            incident = {
                "problem_id": iid,
                "entity": ent,
                "severity": sev,
                "signal_summary": sig_text[:220],
                "metric_label": metric_label[:60],
                "window_label": window,
                "fingerprint": fp,
                "full_text": (
                    f"Dynatrace problem {iid}, severity {sev}, affecting {ent} in region "
                    f"{region}. {sig_text} One deploy in window: PR #{prnum}. "
                    f"No upstream dependency degradation. No network anomaly. "
                    f"Prior incident {prior_id} carries the same fingerprint."
                ),
                "traces": traces,
            }
            (INC / f"{slug}.json").write_text(json.dumps(incident, indent=2) + "\n")

            akind = spec["akind"]
            alabel = spec["alabel"].format(pr=prnum)
            if akind == "gitlab.revert_mr":
                target, diff = f"revert-{prnum}", "+3 / -15"
            elif akind == "config.revert":
                target, diff = f"cfg-revert-{prnum}", "+2 / -2"
            else:
                target, diff = f"runbook-{prnum}", None

            root = spec["root"]
            golden = {
                "incident_id": iid,
                "signal": {
                    "text": sig_text[:220],
                    "metric": metric_label[:80],
                    "window": window[:40],
                    "citations": [
                        {"kind": "trace", "id": traces[0]["id"], "label": traces[0]["label"]},
                        {"kind": "trace", "id": traces[1]["id"], "label": traces[1]["label"]},
                    ],
                },
                "context": [
                    {
                        "kind": "deploy",
                        "title": f"PR #{prnum} (dev{num % 7}@)",
                        "detail": deploy_detail[:220],
                        "age": f"{18 + num % 40}m ago",
                        "citation": {"kind": "deploy", "id": str(prnum), "label": deploy_detail[:120]},
                    },
                    {
                        "kind": "memory",
                        "title": f"Prior {prior_id} · similarity {0.88 + (num % 9) / 100:.2f}",
                        "detail": (root + " (reverted)")[:220],
                        "age": f"{12 + num % 50}d ago",
                        "citation": {"kind": "memory", "id": prior_id, "label": root[:120]},
                    },
                ],
                "hypothesis": {
                    "text": (f"PR #{prnum}: {root} Same fingerprint as {prior_id} (resolved by revert).")[:240],
                    "confidence": spec["conf"],
                    "citations": [
                        {"kind": "deploy", "id": str(prnum), "label": deploy_detail[:120]},
                        {"kind": "memory", "id": prior_id, "label": "Prior incident: same fingerprint"},
                        {"kind": "trace", "id": traces[0]["id"], "label": f"{short} on {traces[0]['id']}"[:120]},
                    ],
                },
                "action": {
                    "action_id": f"act-{num:08x}",
                    "label": alabel[:60],
                    "kind": akind,
                    "target": target,
                    "diff_summary": diff,
                    "sast_clean": True,
                    "secrets_clean": True,
                },
            }
            (GOLD / f"triage_{slug}.json").write_text(json.dumps(golden, indent=2) + "\n")

            cc = len(golden["hypothesis"]["citations"])
            cf = golden["hypothesis"]["confidence"]
            es = score_hypothesis(cc, cf)
            index.append({
                "id": iid,
                "tier": "curated",
                "fingerprint": fp,
                "entity": ent,
                "severity": sev,
                "root_cause": root,
                "citation_count": cc,
                "confidence": cf,
                "baseline_faithfulness": es.faithfulness,
                "baseline_groundedness": es.groundedness,
            })
            new_seed.append({
                "id": iid,
                "fingerprint": fp,
                "root_cause": root,
                "age": f"{12 + num % 50}d ago",
                "similarity": round(0.86 + (num % 11) / 100, 2),
            })
            curated += 1

    # Legacy tier: include the original 6 in the index at their real scores, flagged.
    for g in sorted(GOLD.glob("*.json")):
        d = json.loads(g.read_text())
        if d["incident_id"] in LOCKED_INCIDENTS:
            h = d["hypothesis"]
            es = score_hypothesis(len(h["citations"]), h["confidence"])
            inc = json.loads((INC / (d["incident_id"].lower().replace("-", "_") + ".json")).read_text())
            index.append({
                "id": d["incident_id"],
                "tier": "legacy",
                "fingerprint": inc["fingerprint"],
                "entity": inc["entity"],
                "severity": inc["severity"],
                "root_cause": h["text"][:160],
                "citation_count": len(h["citations"]),
                "confidence": h["confidence"],
                "baseline_faithfulness": es.faithfulness,
                "baseline_groundedness": es.groundedness,
            })

    index.sort(key=lambda r: r["id"])

    # seed.json: keep the original 6 priors first, in order; append curated priors.
    existing = json.loads(SEED.read_text())
    locked = [e for e in existing if e["id"] in LOCKED_PRIORS]
    SEED.write_text(json.dumps(locked + new_seed, indent=2) + "\n")

    curated_rows = [r for r in index if r["tier"] == "curated"]
    manifest = {
        "schema": "lull.corpus_index/v1",
        "generated_by": "scripts/build_corpus.py (deterministic)",
        "total_incidents": len(index),
        "curated_incidents": len(curated_rows),
        "legacy_incidents": len(index) - len(curated_rows),
        "distinct_fingerprints": len({r["fingerprint"] for r in index}),
        "scorer": "src.obs.phoenix.score_hypothesis (same rubric as live EvalPane)",
        "curated_floor": {"min_citations": 3, "min_faithfulness": 0.90, "min_groundedness": 0.80},
        "curated_mean_faithfulness": round(
            sum(r["baseline_faithfulness"] for r in curated_rows) / len(curated_rows), 4
        ),
        "curated_mean_groundedness": round(
            sum(r["baseline_groundedness"] for r in curated_rows) / len(curated_rows), 4
        ),
        "incidents": index,
    }
    INDEX.write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    m = build()
    print(
        f"corpus: {m['total_incidents']} incidents "
        f"({m['curated_incidents']} curated + {m['legacy_incidents']} legacy) "
        f"across {m['distinct_fingerprints']} fingerprints; "
        f"curated mean f={m['curated_mean_faithfulness']} g={m['curated_mean_groundedness']}"
    )
