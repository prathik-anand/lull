"""Tool protocols + tiny shared dataclasses.

Each tool has a Protocol so the seed-replay impl and the real-MCP impl are
interchangeable behind one environment variable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class Problem:
    problem_id: str
    entity: str
    severity: str
    signal_summary: str
    metric_label: str
    window_label: str
    fingerprint: str
    full_text: str


@dataclass
class Trace:
    id: str
    label: str
    duration_ms: int


@dataclass
class Deploy:
    pr_id: int
    author: str
    title: str
    age: str
    diff_summary: str
    service: str = ""


@dataclass
class DraftMR:
    mr_id: str
    diff_summary: str
    sast_clean: bool
    secrets_clean: bool


@dataclass
class PastIncident:
    id: str
    root_cause: str
    age: str
    similarity: float | None = None


@dataclass
class PipelineRun:
    id: str
    status: str


class DynatraceClient(Protocol):
    async def get_problem(self, problem_id: str) -> Problem: ...
    async def get_traces(self, problem_id: str, lookback_min: int = 5) -> list[Trace]: ...
    async def acknowledge_problem(self, problem_id: str) -> None: ...
    async def resolve_problem(self, problem_id: str) -> None: ...


class GitLabClient(Protocol):
    async def list_recent_deploys(self, service: str, since: str) -> list[Deploy]: ...
    async def draft_revert_mr(self, pr_id: int) -> DraftMR: ...
    async def merge_mr(self, mr_id: str) -> None: ...
    async def trigger_pipeline(self, ref: str) -> PipelineRun: ...


class MemoryService(Protocol):
    async def recall_similar_incidents(
        self, fingerprint: str, k: int = 3
    ) -> list[PastIncident]: ...
    async def remember_incident(self, incident_id: str, outcome: str) -> None: ...
