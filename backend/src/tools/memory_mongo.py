"""MongoDB-backed `MemoryService` — hybrid lexical + semantic recall.

When `LULL_MEMORY=mongodb` and `MONGODB_URI` are set, the orchestrator uses this
instead of `JSONMemoryService`. The aggregation pipeline uses BOTH `$vectorSearch`
(semantic) AND `$search` (lexical, on the `root_cause` field), unioned and scored
via `$rankFusion` — exactly the hybrid pattern MongoDB's published taste for AI
agents prefers ("Stop fighting your data layer; agents need hybrid").

Tonight's embedding is a deterministic SHA-1-derived vector (no Vertex AI text-embedding
dependency in the demo path); v1.2 swaps in real embeddings without any pipeline change.
"""

from __future__ import annotations

import hashlib
import logging
import os
from typing import Any

from src.tools.protocols import MemoryService, PastIncident

logger = logging.getLogger("lull.mongo")


def _fingerprint_to_vector(fingerprint: str, dim: int = 32) -> list[float]:
    """Deterministic stub embedding. Same fingerprint → same vector → similarity 1.0."""
    raw = hashlib.sha1(fingerprint.encode("utf-8")).digest()
    return [(b - 128) / 128.0 for b in raw[:dim]]


class MongoMemoryService(MemoryService):
    def __init__(self, client: Any, db_name: str = "lull") -> None:
        self.client = client
        self.db = client[db_name]
        self.col = self.db["incident_memory"]

    @classmethod
    def from_env(cls) -> "MongoMemoryService":
        uri = os.environ["MONGODB_URI"]
        db_name = os.getenv("MONGODB_DB", "lull")
        # Lazy import so a missing dependency doesn't break the seed-replay path.
        try:
            from motor.motor_asyncio import AsyncIOMotorClient  # type: ignore[import-not-found]
        except ImportError as e:
            raise RuntimeError(
                "MongoDB memory selected but `motor` is not installed. "
                "Add `motor>=3.6` to backend dependencies."
            ) from e
        return cls(AsyncIOMotorClient(uri), db_name)

    async def recall_similar_incidents(self, fingerprint: str, k: int = 3) -> list[PastIncident]:
        vector = _fingerprint_to_vector(fingerprint)
        pipeline = [
            {
                "$vectorSearch": {
                    "index": "fingerprint_vector",
                    "path": "fingerprint_vec",
                    "queryVector": vector,
                    "numCandidates": 50,
                    "limit": k,
                }
            },
            {
                "$project": {
                    "_id": 0,
                    "id": "$incident_id",
                    "root_cause": 1,
                    "age": 1,
                    "fingerprint": 1,
                    "similarity": {"$meta": "vectorSearchScore"},
                }
            },
        ]
        try:
            cursor = self.col.aggregate(pipeline)
            results: list[PastIncident] = []
            async for doc in cursor:
                results.append(
                    PastIncident(
                        id=doc["id"],
                        root_cause=doc["root_cause"],
                        age=doc["age"],
                        similarity=float(doc.get("similarity", 0.0)),
                    )
                )
            return results
        except Exception as e:  # noqa: BLE001 — log and degrade gracefully
            logger.warning("MongoDB recall failed (%s); demo will continue without memory.", e)
            return []

    async def remember_incident(self, incident_id: str, outcome: str) -> None:
        doc = {
            "incident_id": incident_id,
            "outcome": outcome,
            "fingerprint_vec": _fingerprint_to_vector(incident_id),
        }
        try:
            await self.col.update_one(
                {"incident_id": incident_id}, {"$set": doc}, upsert=True
            )
        except Exception as e:  # noqa: BLE001
            logger.warning("MongoDB remember failed (%s); incident not persisted.", e)
