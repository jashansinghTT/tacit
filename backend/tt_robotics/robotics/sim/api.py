# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The Simulate stage's HTTP API under /api/robotics (v3 CONTRACT 3): POST /sim runs `tt robotics sim … --json` as a
job (core's runner), after the same checks the command makes; GET /sim/{id}/video serves a playback's MP4 to the
browser (the SimResult's `video_url`)."""
from __future__ import annotations

import json
import re

from fastapi import APIRouter
from fastapi.responses import FileResponse
from pydantic import BaseModel

from ...cli.ui import Failure
from ...commands import render_robotics
from ..train.api import _err, _failure, run_job
from . import resolve_checkpoint, sims_dir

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


@router.get("/sim/{sim_id}/video")
def get_video(sim_id: str):
    """The MP4 of a playback kept under DATA/sim (only a file inside that result's own directory is served)."""
    if not re.fullmatch(r"sim_[A-Za-z0-9._-]+", sim_id):
        return _err(404, "not_found", f"No playback {sim_id!r}.")
    d = sims_dir() / sim_id
    try:
        video = json.loads((d / "result.json").read_text()).get("video")
    except (OSError, ValueError):
        return _err(404, "not_found", f"No playback {sim_id!r}.")
    path = d.resolve() / str(video or "")
    if not video or not path.is_file() or path.resolve().parent != d.resolve():
        return _err(404, "not_found", f"The playback {sim_id} has no video.")
    return FileResponse(path, media_type="video/mp4", filename=path.name)
