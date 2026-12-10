# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The Simulate stage's HTTP API under /api/robotics (v3 CONTRACT 3): POST /sim runs `tt robotics sim … --json` as a
job (core's runner), after the same checks the command makes."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from ...cli.ui import Failure
from ...commands import render_robotics
from ..train.api import _err, _failure, run_job
from . import resolve_checkpoint

router = APIRouter(prefix="/api/robotics", tags=["robotics"])


class SimBody(BaseModel):
    checkpoint: str | None = None
    model: str | None = None
    task: str | None = None
    episodes: int | None = None
    seed: int | None = None
    video: bool = True


@router.post("/sim")
def post_sim(body: SimBody):
    """Play a checkpoint of `train` (`tt robotics sim --checkpoint RUN --json`); the result is a SimResult whose
    `video` is the path of the MP4."""
    if body.model and not body.checkpoint:
        return _err(501, "unsupported", "A closed loop with a served policy is not in this build yet.", {"model": body.model})
    if not body.checkpoint:
        return _err(400, "bad_request", "Name a checkpoint (a run id, a run directory or a .pt file).")
    try:
        resolve_checkpoint(body.checkpoint, body.task)
    except Failure as f:
        return _failure(f)
    cmd = render_robotics("sim", checkpoint=body.checkpoint, task=body.task, episodes=body.episodes, seed=body.seed,
                 no_video=not body.video, json=True)
    return run_job("sim", cmd)
