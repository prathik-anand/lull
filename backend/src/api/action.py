"""Action endpoints.

The Approve button POSTs to `/api/action/approve` with the action_id from the current
TriageBrief. The orchestrator then dispatches the action as a sub-flow (merge MR →
trigger pipeline → ack Dynatrace problem → resolve). Idempotent: a second approve for
the same action_id returns 409.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException

from src.api.incident import _orchestrators

logger = logging.getLogger("lull.action")
router = APIRouter()


@router.post("/approve")
async def approve(payload: dict[str, Any]) -> dict:
    incident_id = payload.get("incident_id", "P-25-3401")
    action_id = payload.get("action_id")
    if not action_id:
        raise HTTPException(status_code=400, detail="action_id required")
    orch = _orchestrators.get(incident_id)
    if not orch:
        raise HTTPException(status_code=404, detail="no active orchestrator for incident")
    if not await orch.approve_action(action_id):
        raise HTTPException(status_code=409, detail="action already approved")
    return {"status": "approved", "action_id": action_id}
