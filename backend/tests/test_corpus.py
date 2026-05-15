"""Corpus integrity + regression locks.

These tests are the contract that makes the incident corpus a *defensibility asset*
rather than loose JSON: every golden validates against the shipped schema, the
curated tier meets a published eval floor under the SAME scorer the live EvalPane
uses, and the canonical demo incident's eval numbers are pinned forever so the
product, narration, and README can never silently disagree again (judge finding #4).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.agent.models import TriageBrief
from src.obs.phoenix import score_hypothesis

BACKEND = Path(__file__).resolve().parents[1]
DATA = BACKEND / "data"
GOLD = DATA / "golden"
INDEX = DATA / "corpus_index.json"

CURATED_MIN_CITATIONS = 3
CURATED_MIN_FAITHFULNESS = 0.90
CURATED_MIN_GROUNDEDNESS = 0.80


@pytest.fixture(scope="module")
def manifest() -> dict:
    return json.loads(INDEX.read_text())


def test_corpus_index_exists_and_is_large_enough(manifest: dict) -> None:
    assert manifest["schema"] == "lull.corpus_index/v1"
    assert manifest["total_incidents"] >= 50
    assert manifest["curated_incidents"] >= 50
    assert manifest["distinct_fingerprints"] >= 20


def test_every_golden_validates_against_shipped_schema() -> None:
    goldens = sorted(GOLD.glob("triage_*.json"))
    assert len(goldens) >= 50
    for g in goldens:
        # Raises pydantic.ValidationError if any golden drifts from the schema.
        TriageBrief.model_validate_json(g.read_text())


def test_every_index_row_matches_its_files(manifest: dict) -> None:
    for row in manifest["incidents"]:
        slug = row["id"].lower().replace("-", "_")
        inc = DATA / "incidents" / f"{slug}.json"
        gold = GOLD / f"triage_{slug}.json"
        assert inc.exists(), f"missing incident file for {row['id']}"
        assert gold.exists(), f"missing golden file for {row['id']}"
        d = json.loads(gold.read_text())
        assert d["incident_id"] == row["id"]


def test_curated_tier_meets_published_eval_floor(manifest: dict) -> None:
    """Every curated golden is >=3-cited and clears the floor under the live scorer."""
    curated = [r for r in manifest["incidents"] if r["tier"] == "curated"]
    assert len(curated) >= 50
    for row in curated:
        slug = row["id"].lower().replace("-", "_")
        d = json.loads((GOLD / f"triage_{slug}.json").read_text())
        h = d["hypothesis"]
        cc = len(h["citations"])
        assert cc >= CURATED_MIN_CITATIONS, f"{row['id']} has {cc} citations"
        es = score_hypothesis(cc, h["confidence"])
        assert es.faithfulness >= CURATED_MIN_FAITHFULNESS, f"{row['id']} f={es.faithfulness}"
        assert es.groundedness >= CURATED_MIN_GROUNDEDNESS, f"{row['id']} g={es.groundedness}"
        # The manifest baseline must equal a fresh score (no drift between index & scorer).
        assert row["baseline_faithfulness"] == es.faithfulness
        assert row["baseline_groundedness"] == es.groundedness


def test_canonical_demo_incident_eval_is_pinned_forever() -> None:
    """Judge finding #4: product == narration == README.

    P-25-3401 must score EXACTLY faithfulness 0.94 / groundedness 0.91 — the figures
    the demo voice-over and README state. If this ever changes, the demo lies.
    """
    d = json.loads((GOLD / "triage_p_25_3401.json").read_text())
    h = d["hypothesis"]
    es = score_hypothesis(len(h["citations"]), h["confidence"])
    assert (es.faithfulness, es.groundedness) == (0.94, 0.91)


def test_demo_recall_neighbour_is_unchanged() -> None:
    """The locked demo capture shows 'Prior P-25-2901 · similarity 0.91'.

    Corpus growth must never reorder that: P-25-2901 must remain the first
    seed entry for the demo fingerprint.
    """
    seed = json.loads((DATA / "memory" / "seed.json").read_text())
    fp = "fp:agent.over_generation.token_explosion"
    first = next(e for e in seed if e["fingerprint"] == fp)
    assert first["id"] == "P-25-2901"
    assert first["similarity"] == 0.91
