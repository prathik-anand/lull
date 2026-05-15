"""Corpus stats endpoint.

Read-only. Exposes the ground-truth incident-corpus manifest so the moat is
*queryable* — a judge (or Prathik) can `curl /api/corpus/stats` and see the
real numbers behind the defensibility claim. Not on the demo capture path.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi import APIRouter

router = APIRouter()

_DATA = Path(os.getenv("LULL_DATA_DIR", Path(__file__).resolve().parents[2] / "data"))
_INDEX = _DATA / "corpus_index.json"


@router.get("/stats")
async def corpus_stats() -> dict:
    if not _INDEX.exists():
        return {"available": False}
    m = json.loads(_INDEX.read_text())
    by_fp: dict[str, int] = {}
    for row in m["incidents"]:
        by_fp[row["fingerprint"]] = by_fp.get(row["fingerprint"], 0) + 1
    return {
        "available": True,
        "total_incidents": m["total_incidents"],
        "curated_incidents": m["curated_incidents"],
        "legacy_incidents": m["legacy_incidents"],
        "distinct_fingerprints": m["distinct_fingerprints"],
        "curated_floor": m["curated_floor"],
        "curated_mean_faithfulness": m["curated_mean_faithfulness"],
        "curated_mean_groundedness": m["curated_mean_groundedness"],
        "scorer": m["scorer"],
        "incidents_per_fingerprint": dict(sorted(by_fp.items())),
    }
