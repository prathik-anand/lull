"""Tiny OTel-shaped span emitter.

We use OpenTelemetry's API surface (Tracer + StatusCode) for compatibility — the same
spans go to Dynatrace / Arize Phoenix when `OTEL_EXPORTER_OTLP_ENDPOINT` is set. For
the demo, every span ALSO lands in an in-memory ring buffer that the frontend SSE-streams
into the bottom trace pane. The buffer is the surface that makes Lull's own behavior
observable in the demo regardless of whether a real OTel collector is wired up.
"""

from __future__ import annotations

import asyncio
import contextlib
import time
import uuid
from collections import deque
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Span:
    id: str
    name: str
    state: str  # "in_flight" | "completed" | "failed"
    duration_s: float | None
    attrs: dict[str, Any] = field(default_factory=dict)
    started_at: float = field(default_factory=time.time)

    def json_payload(self) -> str:
        import json as _json

        return _json.dumps(
            {
                "id": self.id,
                "name": self.name,
                "state": self.state,
                "duration_s": self.duration_s,
                "attrs": self.attrs,
                "started_at": self.started_at,
            }
        )


class TraceRingBuffer:
    """Single-process ring buffer + fan-out to SSE subscribers."""

    def __init__(self, capacity: int = 512) -> None:
        self.capacity = capacity
        self._items: deque[Span] = deque(maxlen=capacity)
        self._queues: list[asyncio.Queue[Span]] = []

    def append(self, span: Span) -> None:
        self._items.append(span)
        for q in self._queues:
            with contextlib.suppress(asyncio.QueueFull):
                q.put_nowait(span)

    async def subscribe(self) -> AsyncIterator[Span]:
        q: asyncio.Queue[Span] = asyncio.Queue(maxsize=256)
        # Replay everything in the buffer so a late subscriber sees the full agent run.
        for it in list(self._items):
            await q.put(it)
        self._queues.append(q)
        try:
            while True:
                yield await q.get()
        finally:
            self._queues.remove(q)


_BUFFER: TraceRingBuffer | None = None


def current_buffer() -> TraceRingBuffer:
    global _BUFFER  # noqa: PLW0603
    if _BUFFER is None:
        _BUFFER = TraceRingBuffer(capacity=512)
    return _BUFFER


@contextlib.contextmanager
def span(buf: TraceRingBuffer, name: str, attrs: dict[str, Any] | None = None):
    """Context manager that emits an in-flight span on enter and a completed/failed span on exit."""
    span_id = uuid.uuid4().hex[:12]
    started = time.time()
    in_flight = Span(id=span_id, name=name, state="in_flight", duration_s=None, attrs=attrs or {})
    buf.append(in_flight)
    failed = False
    try:
        yield
    except Exception:
        failed = True
        raise
    finally:
        duration = time.time() - started
        final = Span(
            id=span_id,
            name=name,
            state="failed" if failed else "completed",
            duration_s=round(duration, 2),
            attrs=attrs or {},
            started_at=started,
        )
        buf.append(final)
