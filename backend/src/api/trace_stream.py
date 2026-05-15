"""Live OTel span stream.

The frontend subscribes to `/api/trace/stream`. Each emitted span (from the orchestrator's
OTel ring buffer) is forwarded as an SSE event. This is what powers the bottom trace pane —
the surface that proves Lull's own behavior is observable.
"""

from __future__ import annotations

from fastapi import APIRouter, Request
from sse_starlette.sse import EventSourceResponse

from src.obs.otel import current_buffer

router = APIRouter()


@router.get("/stream")
async def stream(request: Request) -> EventSourceResponse:
    buf = current_buffer()

    async def event_gen():
        async for span in buf.subscribe():
            if await request.is_disconnected():
                break
            yield {"event": "span", "data": span.json_payload()}

    return EventSourceResponse(event_gen())
