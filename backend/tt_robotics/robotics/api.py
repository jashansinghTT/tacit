# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The Run stage's HTTP API under /api/robotics (v3 CONTRACT 3), and the list of every card's robotics router.

Instant reads call the same library functions as the CLI (v3 D11). A card adds its endpoints in its own module,
`tt_robotics/robotics/<name>_api.py` or `tt_robotics/robotics/<package>/api.py`, with a `router` whose prefix is
/api/robotics; `routers()` finds them, so no card edits app.py or this file for its endpoints.
"""
from __future__ import annotations

import importlib
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from . import catalog

router = APIRouter(prefix="/api/robotics", tags=["robotics"])


def _err(status: int, code: str, message: str, detail: dict | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "detail": detail or {}}})


@router.get("/models")
def models(all: bool = False, cached: bool = False, refresh: bool = False):   # `all`: the query parameter's name
    """`tt robotics list --json`: the robotics rows of tt's catalog, and where and when they were read."""
    try:
        return catalog.list_models(all=all, cached=cached, refresh=refresh).to_dict()
    except catalog.CatalogError as e:
        return _err(502, "catalog_unavailable", str(e), {"evidence": e.evidence,
                                                         "next_step": " ".join(["tt", *e.argv[1:]])})


class ServeBody(BaseModel):
    model: str | None = None
    stack: str | None = None
    yes: bool = False
    offline: bool = False
    device_id: int | None = None
    port: int | None = None
    profile: str | None = None


UNVERIFIED_RISKS = ["Untested: Tenstorrent has not run it on hardware, so it may not work.",
                    "Unreviewed: Tenstorrent has not checked its code for security issues."]


@router.post("/serve")
def serve(body: ServeBody):
    """Start `tt robotics serve MODEL --json` as a job (kind `serve`); its result names the instance, its chips and
    its endpoint. Refused before anything starts: an unverified bundle without `yes` (409 confirm_required, as tt
    would ask), a model already serving (409 already_running), a model `tt robotics list` does not show (404)."""
    from .. import commands, jobs
    from . import serving
    if body.stack:
        return _err(400, "unsupported", "Serving a stack file is not in this build yet.",
                    {"next_step": commands.render_robotics("list")["command"]})
    if not body.model:
        return _err(400, "bad_request", "Say which model to serve.", {"next_step": commands.render_robotics("list")["command"]})
    try:
        listing = catalog.list_models()
    except catalog.CatalogError as e:
        return _err(502, "catalog_unavailable", str(e), {"evidence": e.evidence, "next_step": " ".join(["tt", *e.argv[1:]])})
    row = next((m for m in listing.models if m.id == body.model), None)
    if row is None:
        return _err(404, "not_found", f"{body.model} is not a robotics model tt lists for this box.",
                    {"next_step": commands.render_robotics("list")["command"]})
    if not row.verified and not body.yes:
        again = commands.render_robotics("serve", body.model, yes=True)["command"]
        return _err(409, "confirm_required", f"{body.model} is not a verified bundle: serve it anyway?",
                    {"model": body.model, "risks": UNVERIFIED_RISKS, "next_step": again})
    c = serving.running_container(body.model)
    if c is not None:
        return _err(409, "already_running", f"{body.model} is already serving ({c.name}, chip {','.join(map(str, c.chips))}).",
                    {"container": c.name, "chips": c.chips, "next_step": commands.render_robotics("stop", body.model)["command"]})
    cmd = commands.render_robotics("serve", body.model, device_id=body.device_id, port=body.port, profile=body.profile,
                                   yes=body.yes, offline=body.offline, json=True)
    job = jobs.run_command(cmd["argv"], "serve")
    return {"job": job.to_dict(), "command": job.cli}


@router.get("/status")
def status():
    """`tt robotics status --json`: every running model (co-host members too) with its health, the reference app,
    the free chips."""
    from ..cli.run import status_dict
    from . import running
    try:
        return status_dict(running.running())
    except (OSError, RuntimeError, ValueError) as e:
        return _err(502, "status_unavailable", f"Cannot read what runs on this box: {e}", {"next_step": "tt model ps"})


class StopBody(BaseModel):
    name: str | None = None
    stack: str | None = None


def _container_of(name: str):
    """(tt's name for the container, its rows) or an error response: 404 unknown, 400 a co-host member alone."""
    from .. import commands
    from . import running
    try:
        rows = running.running(probe=False)
        found = running.resolve(name, rows)
    except running.NotRunning:
        return None, _err(404, "not_found", f"Nothing called {name} is running.",
                          {"next_step": commands.render_robotics("status")["command"]})
    first = found[0]
    every = [r for r in rows if r.container == first.container]
    if first.group and name != first.group and len(every) > 1:
        return None, _err(400, "cohost_member", f"{name} runs in the co-host {first.group} with "
                          f"{', '.join(r.name for r in every if r.name != first.name)}; they stop together.",
                          {"group": first.group, "next_step": commands.render_robotics("stop", first.group)["command"]})
    return (first.target, every if not first.group or name == first.group else found), None


@router.post("/stop")
def stop(body: StopBody):
    """Start `tt robotics stop NAME --json` as a job (kind `stop`); 404 for a name nothing runs under, 400 for a
    co-host member alone (its co-host stops with all its members)."""
    from .. import commands, jobs
    if body.stack:
        return _err(400, "unsupported", "Stopping a stack file is not in this build yet.",
                    {"next_step": commands.render_robotics("status")["command"]})
    if not body.name:
        return _err(400, "bad_request", "Say what to stop.", {"next_step": commands.render_robotics("status")["command"]})
    _, error = _container_of(body.name)
    if error is not None:
        return error
    job = jobs.run_command(commands.render_robotics("stop", body.name, json=True)["argv"], "stop")
    return {"job": job.to_dict(), "command": job.cli}


@router.get("/logs/{name}")
def logs(name: str, tail: int = 200):
    """The last `tail` lines of a running model's container log (`tt model logs NAME --tail N`), and the command."""
    from ..cli.run import model_log
    _, error = _container_of(name)
    if error is not None and error.status_code != 400:
        return error
    from . import running
    row = running.resolve(name)[0]   # a co-host member's log is its co-host's
    from .. import commands
    res = model_log(row.target, container=row.container, tail=max(1, min(int(tail), 5000)), capture=True)
    return {"name": name, "lines": res["lines"], "command": commands.render_robotics("logs", name, follow=True)["command"],
            "code": res["code"]}


def routers() -> list[APIRouter]:
    """This module's router, then every other robotics router module that exists, by module name."""
    here = Path(__file__).parent
    names = sorted({p.stem for p in here.glob("*_api.py")} | {f"{p.parent.name}.api" for p in here.glob("*/api.py")})
    return [router] + [importlib.import_module(f"{__package__}.{n}").router for n in names]
