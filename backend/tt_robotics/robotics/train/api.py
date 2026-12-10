# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The Train stage's HTTP API under /api/robotics (v3 CONTRACT 3): the same library as `tt robotics train`.

POST /train checks the request with `plan()` first (unknown task, bad options and busy chips answer at once), then
runs the exact command it shows, `tt robotics train TASK --chips N … --json`, as a job through core's runner (v3 D11);
the planned chips are written into the command, so what the page shows is what runs."""
from __future__ import annotations

import csv
import re

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ...cli.ui import Failure
from ...commands import render_robotics
from . import job_from_options, plan, runs, runs_dir, tasks, tool

router = APIRouter(prefix="/api/robotics", tags=["robotics"])


def _err(status: int, code: str, message: str, detail: dict | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "detail": detail or {}}})


def _failure(f: Failure) -> JSONResponse:
    status, code = {2: (400, "bad_request"), 7: (501, "unsupported")}.get(f.code, (409, "chips_busy"))
    return _err(status, code, f.cause, {"detail": f.detail, "actions": f.actions})


def run_job(kind: str, cmd: dict):
    """Start `cmd` as a job through core's runner (501 in a build without it)."""
    from ... import jobs

    run_command = getattr(jobs, "run_command", None)
    if run_command is None:
        return _err(501, "unsupported", "This build cannot run commands as jobs.", {"command": cmd["command"]})
    job = run_command(cmd["argv"], kind)
    return {"job": job.to_dict() if hasattr(job, "to_dict") else job}   # job.cli is the command, as a person types it


class TrainBody(BaseModel):
    task: str
    backend: str | None = None
    chips: list[int] | None = None
    iterations: int | None = None
    envs: int | None = None
    seed: int | None = None
    env: str | None = None               # the remote task: tt_rsl_rl's env bridge, e.g. tcp://gpu-host:5555


@router.get("/train/tasks")
def get_tasks() -> dict:
    """`tt robotics train --list --json`: the tasks, their defaults and what a trained run looks like, and what of
    tt_rsl_rl is installed."""
    return {"tasks": [t.to_dict() for t in tasks()], "tool": tool.status()}


@router.get("/train/runs")
def get_runs(limit: int = 50) -> dict:
    """Every training run's record (TrainRun), newest first; a run whose process is gone without a result is failed."""
    return {"runs": runs(limit=max(1, min(limit, 500)))}


@router.get("/train/runs/{run_id}/metrics")
def get_metrics(run_id: str):
    """A run's curve, from its metrics.csv (upstream's Train/mean_reward and Train/mean_episode_length per iteration;
    iterations counted from 1, as the command shows them). While a run runs, the rows so far; the first iterations,
    before any episode has ended, have no reward yet and are left out."""
    if not re.fullmatch(r"tr_[A-Za-z0-9._-]+", run_id) or not (runs_dir() / run_id / "run.json").is_file():
        return _err(404, "not_found", f"No training run {run_id!r}.")
    rows = []
    try:
        with (runs_dir() / run_id / "metrics.csv").open(newline="") as f:
            for r in csv.DictReader(f):
                if r.get("Train/mean_reward") in (None, ""):
                    continue
                rows.append({"iteration": int(float(r["iteration"])) + 1, "wall_s": float(r["wall_s"]),
                             "reward": float(r["Train/mean_reward"]),
                             "episode_length": float(r["Train/mean_episode_length"]) if r.get("Train/mean_episode_length") else None})
    except OSError:
        pass                                   # not started yet: no rows
    return {"rows": rows}


@router.post("/train")
def post_train(body: TrainBody):
    """Start `tt robotics train TASK … --json` as a job; its result is the run's TrainRun."""
    try:
        p = plan(job_from_options(body.task, backend=body.backend, chips=body.chips, iterations=body.iterations,
                                  envs=body.envs, seed=body.seed, env=body.env))
    except Failure as f:
        return _failure(f)
    cmd = render_robotics("train", p.task.name, backend=body.backend, chips=p.chips or None, iterations=body.iterations,
                          envs=body.envs, seed=body.seed, env=body.env, json=True)
    return run_job("train", cmd)
