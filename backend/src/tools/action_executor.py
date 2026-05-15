"""Thin shim over GitLab + Dynatrace clients for the post-approval execution flow."""

from __future__ import annotations

from src.tools.protocols import DynatraceClient, GitLabClient


class ActionExecutor:
    def __init__(self, dt: DynatraceClient, gl: GitLabClient) -> None:
        self.dt = dt
        self.gl = gl
