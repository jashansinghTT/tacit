# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The Train stage's HTTP API under /api/robotics (v3 CONTRACT 3): the same library as `tt robotics train`."""
from __future__ import annotations

from fastapi import APIRouter

from . import runs, tasks, tool

router = APIRouter(prefix="/api/robotics", tags=["robotics"])


@router.get("/train/tasks")
def get_tasks() -> dict:
    """`tt robotics train --list --json`: the tasks, their defaults and what a trained run looks like, and what of
    tt_rsl_rl is installed."""
    return {"tasks": [t.to_dict() for t in tasks()], "tool": tool.status()}


@router.get("/train/runs")
def get_runs(limit: int = 50) -> dict:
    """Every training run's record (TrainRun), newest first; a run whose process is gone without a result is failed."""
    return {"runs": runs(limit=max(1, min(limit, 500)))}
