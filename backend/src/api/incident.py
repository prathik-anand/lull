"""Incident endpoints.

The frontend connects an SSE to `/api/incident/stream/{incident_id}`. When it's the first
connection for that incident, the orchestrator kicks off; subsequent connections share the
same event stream (so a browser refresh resumes cleanly).
"""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict

from fastapi import APIRouter, Request
from sse_starlette.sse import EventSourceResponse

from src.agent.orchestrator import TriageOrchestrator

logger = logging.getLogger("lull.incident")
router = APIRouter()

# Per-incident state (single-process). Keys: incident_id.
_orchestrators: dict[str, TriageOrchestrator] = {}
_locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)


@router.get("/active")
async def active() -> dict:
    return {"active": list(_orchestrators.keys())}


@router.post("/replay")
async def replay(incident_id: str = "P-25-3401") -> dict:
    """Reset and (re)start the orchestrator for `incident_id`."""
    async with _locks[incident_id]:
        if incident_id in _orchestrators:
            await _orchestrators[incident_id].close()
        orch = TriageOrchestrator(incident_id=incident_id)
        _orchestrators[incident_id] = orch
        asyncio.create_task(orch.run())
    return {"status": "started", "incident_id": incident_id}


@router.get("/stream/{incident_id}")
async def stream(incident_id: str, request: Request) -> EventSourceResponse:
    """SSE stream of phase + triage events for `incident_id`."""

    async def event_gen():
        # Re-attach loop: if /replay swaps the orchestrator out from under us
        # (the frontend opens the stream, then POSTs replay), the old
        # subscribe() generator ends when that orchestrator closes — we then
        # bind to whatever orchestrator is now current and keep streaming.
        while not await request.is_disconnected():
            if incident_id not in _orchestrators:
                async with _locks[incident_id]:
                    if incident_id not in _orchestrators:
                        fresh = TriageOrchestrator(incident_id=incident_id)
                        _orchestrators[incident_id] = fresh
                        asyncio.create_task(fresh.run())
            orch = _orchestrators[incident_id]
            async for event in orch.subscribe():
                if await request.is_disconnected():
                    return
                yield {"event": event.kind, "data": event.json_payload()}
            # subscribe() ended. If this orchestrator is still the current one,
            # it finished naturally — stop. Otherwise a replay swapped it; loop
            # and re-attach to the new orchestrator.
            if _orchestrators.get(incident_id) is orch:
                break

    return EventSourceResponse(event_gen())
