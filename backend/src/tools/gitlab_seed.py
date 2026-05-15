"""Seed-replay GitLab client."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from random import uniform

from src.tools.protocols import Deploy, DraftMR, GitLabClient, PipelineRun


class SeedReplayGitLabClient(GitLabClient):
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir

    def _load_deploys(self) -> list[dict]:
        return json.loads((self.data_dir / "deploys" / "recent.json").read_text())

    async def list_recent_deploys(self, service: str, since: str) -> list[Deploy]:
        await asyncio.sleep(uniform(0.15, 0.30))
        return [Deploy(**d) for d in self._load_deploys() if d.get("service") == service]

    async def draft_revert_mr(self, pr_id: int) -> DraftMR:
        await asyncio.sleep(uniform(0.30, 0.55))
        return DraftMR(
            mr_id=f"revert-{pr_id}",
            diff_summary="+3 / -15",
            sast_clean=True,
            secrets_clean=True,
        )

    async def merge_mr(self, mr_id: str) -> None:
        await asyncio.sleep(uniform(0.80, 1.20))

    async def trigger_pipeline(self, ref: str) -> PipelineRun:
        await asyncio.sleep(uniform(0.60, 0.90))
        return PipelineRun(id="pipe-9821", status="running")
