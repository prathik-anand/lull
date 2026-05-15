"""Structured types Lull's orchestrator emits.

Length caps come from the design spec — over-emission ruins the demo's readability at
1440x900 / 480p. Validators enforce them at the boundary so a stray Gemini run can't
sneak past.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Citation(BaseModel):
    kind: Literal["trace", "deploy", "memory"]
    id: str
    label: str = Field(max_length=120)


class Signal(BaseModel):
    text: str = Field(max_length=220)
    metric: str | None = Field(default=None, max_length=80)
    window: str | None = Field(default=None, max_length=40)
    citations: list[Citation] = Field(default_factory=list)


class ContextItem(BaseModel):
    kind: Literal["deploy", "memory", "config"]
    title: str = Field(max_length=120)
    detail: str = Field(max_length=220)
    age: str = Field(max_length=20)
    citation: Citation


class Hypothesis(BaseModel):
    text: str = Field(max_length=240)
    confidence: float
    citations: list[Citation] = Field(default_factory=list)

    @field_validator("confidence")
    @classmethod
    def _bounded(cls, v: float) -> float:
        if not 0.0 <= v <= 1.0:
            raise ValueError("confidence must be in [0,1]")
        return v


class ActionProposal(BaseModel):
    action_id: str
    label: str = Field(max_length=60)
    kind: Literal["gitlab.revert_mr", "config.revert", "runbook.step"]
    target: str = Field(max_length=80)
    diff_summary: str | None = Field(default=None, max_length=80)
    sast_clean: bool = True
    secrets_clean: bool = True


class TriageBrief(BaseModel):
    incident_id: str
    signal: Signal
    context: list[ContextItem]
    hypothesis: Hypothesis
    action: ActionProposal


# ────────── SSE event envelopes ──────────


class PhaseEvent(BaseModel):
    kind: Literal["phase"] = "phase"
    phase: Literal["hook", "thinking", "action", "resolving", "closed", "idle"]

    def json_payload(self) -> str:
        return self.model_dump_json()


class SectionEvent(BaseModel):
    """Streaming an individual section of the triage brief to the frontend."""

    kind: Literal["section"] = "section"
    section: Literal["signal", "context", "hypothesis", "action"]
    payload: dict

    def json_payload(self) -> str:
        return self.model_dump_json()


class StatusEvent(BaseModel):
    kind: Literal["status"] = "status"
    label: str
    detail: str | None = None

    def json_payload(self) -> str:
        return self.model_dump_json()


class EvalEvent(BaseModel):
    """Hypothesis-quality scoring, rendered by the EvalPane (Arize Phoenix surface)."""

    kind: Literal["eval"] = "eval"
    faithfulness: float
    groundedness: float
    rubric: str

    def json_payload(self) -> str:
        return self.model_dump_json()


Event = PhaseEvent | SectionEvent | StatusEvent | EvalEvent
