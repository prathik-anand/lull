"""Seed-replay Dynatrace client.

Reads `data/incidents/{problem_id}.json` and presents the same surface a real
Dynatrace MCP client would. Realistic delays make the agent's tool calls feel
real on stage without burning Dynatrace API quota during a hackathon demo.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from random import uniform

from src.tools.protocols import DynatraceClient, Problem, Trace


class SeedReplayDynatraceClient(DynatraceClient):
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir

    def _load(self, problem_id: str) -> dict:
        path = self.data_dir / "incidents" / f"{problem_id.lower().replace('-', '_')}.json"
        if not path.exists():
            # Default-fall-back to the canonical demo incident.
            path = self.data_dir / "incidents" / "p_25_3401.json"
        return json.loads(path.read_text())

    async def get_problem(self, problem_id: str) -> Problem:
        await asyncio.sleep(uniform(0.15, 0.30))
        d = self._load(problem_id)
        return Problem(
            problem_id=d["problem_id"],
            entity=d["entity"],
            severity=d["severity"],
            signal_summary=d["signal_summary"],
            metric_label=d["metric_label"],
            window_label=d["window_label"],
            fingerprint=d["fingerprint"],
            full_text=d["full_text"],
        )

    async def get_traces(self, problem_id: str, lookback_min: int = 5) -> list[Trace]:
        await asyncio.sleep(uniform(0.25, 0.50))
        d = self._load(problem_id)
        return [Trace(**t) for t in d["traces"]]

    async def acknowledge_problem(self, problem_id: str) -> None:
        await asyncio.sleep(uniform(0.40, 0.70))

    async def resolve_problem(self, problem_id: str) -> None:
        await asyncio.sleep(uniform(0.40, 0.70))
