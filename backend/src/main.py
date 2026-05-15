"""Lull backend entrypoint.

The FastAPI app wires the routes (incident, action, trace stream, health) and owns
process-wide singletons: the OTel ring buffer + the TriageOrchestrator. The orchestrator
is created lazily on first incident request so the app starts even without Gemini creds.
"""

from __future__ import annotations

import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api import action, health, incident, trace_stream
from src.obs.otel import TraceRingBuffer

logger = logging.getLogger("lull")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

app = FastAPI(title="Lull backend", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("LULL_CORS_ALLOW", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.state.trace_buffer = TraceRingBuffer(capacity=512)

app.include_router(health.router)
app.include_router(incident.router, prefix="/api/incident", tags=["incident"])
app.include_router(action.router, prefix="/api/action", tags=["action"])
app.include_router(trace_stream.router, prefix="/api/trace", tags=["trace"])


@app.on_event("startup")
async def _startup() -> None:
    logger.info(
        "Lull starting. real_mcp=%s memory=%s model=%s",
        os.getenv("LULL_REAL_MCP", "0"),
        os.getenv("LULL_MEMORY", "json"),
        os.getenv("GEMINI_MODEL", "gemini-3-pro-preview"),
    )
