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
                    {"container": c.name, "chips": c.chips, "next_step": commands.render_tt("model", "stop", body.model)["command"]})
    cmd = commands.render_robotics("serve", body.model, device_id=body.device_id, port=body.port, profile=body.profile,
                                   yes=body.yes, offline=body.offline, json=True)
    job = jobs.run_command(cmd["argv"], "serve")
    return {"job": job.to_dict(), "command": job.cli}


def routers() -> list[APIRouter]:
    """This module's router, then every other robotics router module that exists, by module name."""
    here = Path(__file__).parent
    names = sorted({p.stem for p in here.glob("*_api.py")} | {f"{p.parent.name}.api" for p in here.glob("*/api.py")})
    return [router] + [importlib.import_module(f"{__package__}.{n}").router for n in names]
