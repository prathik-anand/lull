"""JSON-backed memory service. v1.1 swaps to MongoDB MCP."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from random import uniform

from src.tools.protocols import MemoryService, PastIncident


class JSONMemoryService(MemoryService):
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir

    async def recall_similar_incidents(self, fingerprint: str, k: int = 3) -> list[PastIncident]:
        await asyncio.sleep(uniform(0.05, 0.12))
        items = json.loads((self.data_dir / "memory" / "seed.json").read_text())
        out = [
            PastIncident(
                id=it["id"],
                root_cause=it["root_cause"],
                age=it["age"],
                similarity=it.get("similarity"),
            )
            for it in items
            if it.get("fingerprint") == fingerprint
        ]
        return out[:k]

    async def remember_incident(self, incident_id: str, outcome: str) -> None:
        await asyncio.sleep(uniform(0.05, 0.10))
        # Intentionally no-op in JSON mode; MongoDB mode persists.
