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
    device_id: int | str | None = None     # a chip, or "0,1" for a two-chip bundle (tt-model's --device-id)
    port: int | None = None
    profile: str | None = None
    dry_run: bool = False          # the plan only: `serve … --dry-run` (a stack: `tt-model deploy up --print`)


UNVERIFIED_RISKS = ["Untested: Tenstorrent has not run it on hardware, so it may not work.",
                    "Unreviewed: Tenstorrent has not checked its code for security issues."]


@router.post("/serve")
def serve(body: ServeBody):
    """Start `tt robotics serve MODEL --json` as a job (kind `serve`); its result names the instance, its chips and
    its endpoint. Refused before anything starts: an unverified bundle without `yes` (409 confirm_required, as tt
    would ask; for a stack, the unverified bundles it would start, in `members`), a model already serving (409
    already_running), a model `tt robotics list` does not show (404)."""
    from .. import commands, jobs
    from . import serving
    if body.stack and body.model:
        return _err(400, "bad_request", "Give a model or a stack, not both.", {"next_step": commands.render_robotics("list")["command"]})
    if body.stack:
        only_model = [k for k, v in (("device_id", body.device_id is not None), ("port", body.port is not None),
                                     ("profile", body.profile is not None), ("offline", body.offline)) if v]
        if only_model:   # refused, never dropped (as the CLI): chips, ports and profiles come from the stack file
            return _err(400, "bad_request", f"{', '.join(only_model)} cannot be used with a stack.",
                        {"next_step": commands.render_robotics("serve", stack=body.stack, dry_run=True)["command"]})
        got = _stack_or_error(body.stack)
        if isinstance(got, JSONResponse):
            return got
        if not body.yes and not body.dry_run:   # the bundles it would start that are not verified: asked once (Nate #11)
            from . import stacks
            try:
                states = stacks.plan(got)
            except stacks.StackError as e:
                return _err(502, "docker_unavailable", str(e), {"detail": e.detail})
            # a held chip: the job's card says so before anything starts, so nothing to ask about
            blocked = any(x.state == "blocked" for x in states)
            ask = [] if blocked else stacks.unverified(got, [x.name for x in states if x.state == "absent"])
            if ask:
                again = commands.render_robotics("serve", stack=body.stack, yes=True)["command"]
                return _err(409, "confirm_required", f"{', '.join(i.model for i in ask)} "
                            f"{'is not a verified bundle' if len(ask) == 1 else 'are not verified bundles'}: serve anyway?",
                            {"stack": body.stack, "members": [{"name": i.name, "model": i.model} for i in ask],
                             "risks": UNVERIFIED_RISKS, "next_step": again})
        cmd = commands.render_robotics("serve", stack=body.stack, dry_run=body.dry_run, yes=body.yes, json=True)
        job = jobs.run_command(cmd["argv"], "serve")
        return {"job": job.to_dict(), "command": job.cli}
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
    try:      # the preflight (v3 D39): a taken chip or port is refused here, before any job, with the same document
        pf = serving.preflight(body.model, device_id=body.device_id, port=body.port, profile=body.profile, offline=body.offline)
    except ValueError as e:
        return _err(400, "bad_request", str(e), {"next_step": commands.render_robotics("serve", body.model)["command"]})
    if not pf["ok"]:
        return _err(409, "preflight", pf["error"]["cause"], pf)
    cmd = commands.render_robotics("serve", body.model, device_id=body.device_id, port=body.port, profile=body.profile,
                                   yes=body.yes, offline=body.offline, dry_run=body.dry_run, json=True)
    job = jobs.run_command(cmd["argv"], "serve")
    return {"job": job.to_dict(), "command": job.cli}


@router.get("/serve/preflight")
def serve_preflight(model: str, chips: str | None = None, port: int | None = None, profile: str | None = None):
    """What `serve MODEL` would use and whether it may start (v3 D39, D43): the chip(s) and port, picked when not given,
    or why not (`reason` already_serving (with `serving`: where it answers) | no_such_model | chip_taken | port_taken |
    no_free_chip | no_such_chip, the `holders` with their `stop` commands, the `error` card). An instant read: nothing
    is started and no chip is opened. `serve MODEL --dry-run
    --json`, POST /serve's 409 `preflight` and a serve job's result carry the same document."""
    from . import serving
    try:
        return serving.preflight(model, device_id=chips, port=port, profile=profile)
    except ValueError as e:
        return _err(400, "bad_request", str(e))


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
    yes: bool = False        # stop a model this TT-Robotics home did not start (the page asked, saying whose it is)


def _container_of(name: str, member_ok: bool = False):
    """(tt's name for the container, its rows, every row) or an error response: 404 unknown, 400 a name several containers
    answer to, or (unless `member_ok`) a co-host member alone."""
    from .. import commands
    from . import running
    try:
        rows = running.running(probe=False)
        found = running.resolve(name, rows)
    except running.NotRunning:
        return None, _err(404, "not_found", f"Nothing called {name} is running.",
                          {"next_step": commands.render_robotics("status")["command"]})
    from ..cli.run import ambiguous
    several = ambiguous(name, found, "stop")
    if several is not None:   # a bundle id that runs more than once: the page names each by its status name
        each = several.detail.replace("\n", "; ")
        return None, _err(400, "ambiguous", f"{several.cause}: {each}.",
                          {"next_step": commands.render_robotics("status")["command"]})
    first = found[0]
    every = [r for r in rows if r.container == first.container]
    if first.group and name != first.group and len(every) > 1 and not member_ok:
        return None, _err(400, "cohost_member", f"{name} runs in the co-host {first.group} with "
                          f"{', '.join(r.name for r in every if r.name != first.name)}; they stop together.",
                          {"group": first.group, "next_step": commands.render_robotics("stop", first.group)["command"]})
    return (first.target, every if not first.group or name == first.group else found, rows), None


@router.post("/stop")
def stop(body: StopBody):
    """Start `tt robotics stop NAME --json` as a job (kind `stop`); 404 for a name nothing runs under, 400 for a
    co-host member alone (its co-host stops with all its members), 409 confirm_required for a model this TT-Robotics
    home did not start unless `yes` (then `--yes` is passed on)."""
    from .. import commands, jobs
    if body.stack and body.name:
        return _err(400, "bad_request", "Give a name or a stack, not both.", {"next_step": commands.render_robotics("status")["command"]})
    if body.stack:
        got = _stack_or_error(body.stack)
        if isinstance(got, JSONResponse):
            return got
        cmd = commands.render_robotics("stop", stack=body.stack, json=True)
        job = jobs.run_command(cmd["argv"], "stop")
        return {"job": job.to_dict(), "command": job.cli}
    if not body.name:
        return _err(400, "bad_request", "Say what to stop.", {"next_step": commands.render_robotics("status")["command"]})
    found, error = _container_of(body.name)
    if error is not None:
        return error
    from ..cli.run import not_ours, stop_question
    from . import running
    plan = running.stop_plan(found[1][0], found[2])
    refused = None if body.yes else not_ours(body.name, plan)
    if refused is not None:   # someone else's, served outside TT-Robotics, or it takes other instances along: the page
        first = found[1][0]   # asks first (Nate's finding 19)
        detail = refused.detail.replace("\n", " ")
        return _err(409, "confirm_required", f"{refused.cause}: {detail} {stop_question(plan)}",
                    {"name": first.group or first.name, "owner": first.owner, "started_by": first.started_by,
                     "also": plan.also, "next_step": commands.render_robotics("stop", body.name, yes=True)["command"]})
    job = jobs.run_command(commands.render_robotics("stop", body.name, yes=body.yes, json=True)["argv"], "stop")
    return {"job": job.to_dict(), "command": job.cli}


@router.get("/logs/{name}")
def logs(name: str, tail: int = 200):
    """The last `tail` lines of a running model's container log (`tt model logs NAME --tail N`), and the command."""
    from ..cli.run import model_log
    _, error = _container_of(name, member_ok=True)
    if error is not None:
        return error
    from . import running
    row = running.resolve(name)[0]   # a co-host member's log is its co-host's
    from .. import commands
    res = model_log(row.target, container=row.container, tail=max(1, min(int(tail), 5000)), capture=True)
    return {"name": name, "lines": res["lines"], "command": commands.render_robotics("logs", name, follow=True)["command"],
            "code": res["code"]}


def _stack_or_error(name: str):
    """The stack a request names, or a 404 naming the ones there are."""
    from .. import commands
    from . import stacks
    try:
        return stacks.load(name)
    except stacks.StackError as e:
        return _err(404 if e.code == 2 else 400, "not_found" if e.code == 2 else "bad_request", str(e),
                    {"detail": e.detail, "next_step": commands.render_robotics("status")["command"]})


@router.get("/stacks")
def stacks_():
    """The stack files TT-Robotics ships (`stacks/`), each with its instances as they are now: running (and by which
    container), absent, or blocked (and by what); `state` up | partial | down; `unverified`, the instances whose bundle
    tt's catalog does not verify (serving them asks first); the commands that act on it."""
    from .. import commands
    from . import stacks
    out = []
    for st in stacks.all_stacks():
        try:
            states = [x.to_dict() for x in stacks.plan(st)]
        except stacks.StackError as e:
            return _err(502, "docker_unavailable", str(e), {"detail": e.detail})
        running = sum(1 for x in states if x["state"] == "running")
        out.append({"name": st.name, "path": st.path, "description": st.description, "instances": states,
                    "unverified": [{"name": i.name, "model": i.model} for i in stacks.unverified(st)],
                    "state": "up" if running == len(states) else "down" if running == 0 else "partial",
                    "commands": {v: commands.render_robotics(v, stack=st.name)["command"] for v in ("serve", "stop", "status")}})
    return {"stacks": out}


def routers() -> list[APIRouter]:
    """This module's router, then every other robotics router module that exists, by module name."""
    here = Path(__file__).parent
    names = sorted({p.stem for p in here.glob("*_api.py")} | {f"{p.parent.name}.api" for p in here.glob("*/api.py")})
    return [router] + [importlib.import_module(f"{__package__}.{n}").router for n in names]
