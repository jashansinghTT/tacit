# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The Adapt stage's HTTP API (v3 CONTRACT 3): the web UI's Datasets page.

`POST /dataset/validate`, `POST /dataset/convert` and `POST /finetune` start a job that runs the exact
`tt robotics dataset validate|convert …` or `tt robotics finetune … --json` command the page shows (v3 D11): `job.cli`
is that command, its stderr the job's log, its stdout JSON the result (ValidationReport, ConvertResult); a failure is
the command's own card (a mismatch, or fine-tuning not available here, exit 7). `GET /finetune` is the instant read of
`tt robotics finetune --list --json`. Paths are on this machine, absolute or from `~`.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from ...commands import render_robotics as render

router = APIRouter(prefix="/api/robotics", tags=["robotics: adapt"])
SERVE_HINT = "tt robotics list, then tt robotics serve MODEL"


def _err(status: int, code: str, message: str, next_step: str | None = None, **detail) -> JSONResponse:
    if next_step:
        detail["next_step"] = next_step
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "detail": detail}})


def _path(value: str | None, what: str, must_exist: bool = True) -> Path | JSONResponse:
    if not value or not value.strip():
        return _err(400, "bad_request", f"Give the {what}'s path.")
    p = Path(value.strip()).expanduser()
    if not p.is_absolute():
        return _err(400, "bad_request", f"The {what}'s path must be absolute or start with ~ (got {value!r}).")
    if must_exist and not p.exists():
        return _err(404, "not_found", f"No {what} at {p}.")
    return p


def _run(kind: str, verb: str, *args, **opts):
    from ... import jobs

    run_command = getattr(jobs, "run_command", None)
    shown = render(verb, *args, **opts)["command"]
    if run_command is None:                   # the Run stage's runner is not in this build
        return _err(501, "unsupported", "This build cannot run commands as jobs.", shown, command=shown)
    job = run_command(render(verb, *args, **opts, json=True)["argv"], kind)
    return {"job": job.to_dict() if hasattr(job, "to_dict") else job, "command": shown}


class ValidateBody(BaseModel):
    path: str = Field(description="the dataset: a LeRobot directory or a ROS 2 bag, on this machine")
    model: str | None = Field(None, description="a served policy (URL or name); default: the one that runs")
    spec: str | None = Field(None, description="a policy's spec on disk instead (a recording dir, /info, spec --json)")
    map: list[str] | None = Field(None, description="FIELD=KEY[a:b] pairs, as --map")


@router.post("/dataset/validate")
def validate(body: ValidateBody):
    """Start `tt robotics dataset validate PATH [--model M | --spec FILE] [--map …] --json`; its result is a
    ValidationReport. Refused before a job: no path (400), no such path (404), both model and spec (400), and, for a
    served policy, as GET /spec refuses (404 no_policy, 409 ambiguous)."""
    path = _path(body.path, "dataset")
    if isinstance(path, JSONResponse):
        return path
    if body.model and body.spec:
        return _err(400, "bad_request", "Give model or spec, not both.")
    spec = None
    if body.spec:
        spec = _path(body.spec, "spec")
        if isinstance(spec, JSONResponse):
            return spec
    else:
        from ..policy.client import Ambiguous, NoPolicy, NoTarget, target
        try:
            target(body.model)
        except Ambiguous as e:
            return _err(409, "ambiguous", str(e), "tt robotics status", names=e.names)
        except (NoPolicy, NoTarget) as e:
            return _err(404, "no_policy", f"No policy to check against: {e}.", SERVE_HINT)
    return _run("validate", "dataset validate", str(path), model=body.model, spec=str(spec) if spec else None,
                map=body.map or None)


class ConvertBody(BaseModel):
    src: str = Field(description="the dataset to convert, on this machine")
    to: str = Field(description="lerobot, lerobot-v21 or mcap")
    dst: str | None = Field(None, description="a new directory; default: next to src, named after it and the format")
    map: list[str] | None = None
    task: str | None = Field(None, description="the instruction, when the source has none")
    fps: float | None = Field(None, gt=0)


@router.post("/dataset/convert")
def convert(body: ConvertBody):
    """Start `tt robotics dataset convert SRC [DST] --to FORMAT … --json`; its result is a ConvertResult. Refused
    before a job: an unknown format (400), no such source (404), a destination that exists (409)."""
    from .convert import FORMATS, default_dst

    if body.to not in FORMATS:
        return _err(400, "bad_request", f"to is one of {', '.join(FORMATS)} (got {body.to!r}).")
    src = _path(body.src, "dataset")
    if isinstance(src, JSONResponse):
        return src
    dst = _path(body.dst, "destination", must_exist=False) if body.dst else default_dst(src, body.to)
    if isinstance(dst, JSONResponse):
        return dst
    if dst.exists() and (dst.is_file() or any(dst.iterdir())):
        return _err(409, "exists", f"{dst} exists and is not empty.", "Name a new directory as dst.", dst=str(dst))
    return _run("convert", "dataset convert", str(src), str(dst), to=body.to, map=body.map or None, task=body.task,
                fps=body.fps)


@router.get("/finetune")
def finetune_families():
    """`tt robotics finetune --list --json`: every model family, whether it can be fine-tuned here, why not, and the
    hardware a job would need."""
    from .finetune import FRAMEWORK, backends

    return {"families": backends(), "why_not": FRAMEWORK, "command": render("finetune", list=True)["command"]}


class FinetuneBody(BaseModel):
    model: str
    dataset: str
    chips: list[int] | None = None
    steps: int | None = Field(None, ge=1)


@router.post("/finetune")
def finetune(body: FinetuneBody):
    """Start `tt robotics finetune MODEL --dataset PATH [--chips …] [--steps N] --json`. While no backend fine-tunes
    the model here the job fails with the command's card (exit 7: why, what a job would need, what to do meanwhile)."""
    dataset = _path(body.dataset, "dataset")
    if isinstance(dataset, JSONResponse):
        return dataset
    return _run("finetune", "finetune", body.model, dataset=str(dataset), chips=body.chips, steps=body.steps)
