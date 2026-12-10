# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The pipeline verbs' HTTP client of the running app (CONTRACT 4, DECISIONS 19), and the job follower.

Where the app is: `TT_ROBOTICS_URL` if set, else `$TT_ROBOTICS_HOME/run/app.json` (written by `tt-robotics serve`), else
http://127.0.0.1:8710. Errors become failure cards; a job is followed by printing its log lines on
stderr until it ends, and a failed job ends in its own failure card (exit 1).
"""
from __future__ import annotations

import json
import os
import sys
import time
from typing import Any

import httpx

from .common import frontend_tt, start_hint
from .ui import Failure, Ui

DEFAULT_URL = "http://127.0.0.1:8710"
SESSION: httpx.Client | None = None   # tests put a TestClient here


def app_url() -> str:
    if os.environ.get("TT_ROBOTICS_URL"):
        return os.environ["TT_ROBOTICS_URL"].rstrip("/")
    try:
        from ..config import RUN_DIR
        url = json.loads((RUN_DIR / "app.json").read_text()).get("url")
        if url:
            return str(url).rstrip("/")
    except (OSError, ValueError):
        pass
    return DEFAULT_URL


def tt(cmd: str) -> str:
    """A command as the user should type it: `tt robotics …` under tt, `tt-robotics …` otherwise."""
    return f"tt robotics {cmd}" if frontend_tt() else f"tt-robotics {cmd}"


def demo(cmd: str) -> str:
    """A verb of the reference app, as the user should type it (`tt robotics demo …`)."""
    return tt(f"demo {cmd}")


def _request(method: str, path: str, timeout: float, **kw) -> httpx.Response:
    if SESSION is not None:
        return SESSION.request(method, path, **kw)
    with httpx.Client(base_url=app_url(), timeout=timeout) as c:
        return c.request(method, path, **kw)


def call(method: str, path: str, *, timeout: float = 30.0, ok: tuple[int, ...] = (), **kw) -> Any:
    """One API call; the JSON body, or a Failure card (exit 7 for `unsupported`)."""
    try:
        r = _request(method, path, timeout, **kw)
    except httpx.TransportError:
        raise Failure(f"TT-Robotics is not running at {app_url()}", consequence="Nothing was sent.",
                      actions=[f"Start it: {start_hint()}", f"Or point at it: TT_ROBOTICS_URL=http://host:port {tt('…')}"]) from None
    if r.status_code < 400 or r.status_code in ok:
        try:
            return r.json()
        except ValueError:
            return r.content
    try:
        e = r.json().get("error") or {}
    except (ValueError, AttributeError):
        e = {}
    if not e:
        try:
            e = {"message": str(r.json().get("detail"))}
        except (ValueError, AttributeError):
            e = {"message": r.text[:300]}
    msg = e.get("message") or f"HTTP {r.status_code}"
    detail = e.get("detail") if isinstance(e.get("detail"), dict) else {}
    nxt = [detail["next_step"]] if detail.get("next_step") else []   # any error that says what to do next shows it
    if r.status_code == 501 or e.get("code") == "unsupported":
        raise Failure(f"Not supported: {msg}", actions=nxt, code=7)
    raise Failure(msg, detail=f"{method} {path} → {r.status_code} {e.get('code', '')}".strip(), actions=nxt)


def job_failure(snap: dict) -> Failure:
    """A failed job's own card (CONTRACT 2 `error`) as a CLI failure."""
    e = snap.get("error") or {}
    return Failure(e.get("cause") or f"Job {snap.get('id')} failed", detail=e.get("detail") or "", evidence=e.get("evidence") or "",
                   consequence=e.get("consequence") or "",
                   actions=[f"{a['label']}: {a['command']}" if a.get("command") else a.get("label", "") for a in e.get("actions") or []],
                   log_path=e.get("log_path"))


STYLE = {"warn": "warning", "error": "error"}


def print_line(ui: Ui, line: dict) -> None:
    style = STYLE.get(line.get("level"), "muted" if line.get("text", "").startswith("  ") else "")
    ui.say(line.get("text", ""), style)


def follow(job_id: str, ui: Ui | None = None, *, quiet: bool = False, poll: float = 0.5) -> dict:
    """Print the job's log on stderr until it ends; return its final snapshot. A failed or cancelled
    job raises its Failure; Ctrl-C stops following (the job keeps running) and exits 130."""
    ui = ui or Ui()
    after = 0

    def drain() -> None:
        nonlocal after
        page = call("GET", f"/api/jobs/{job_id}/log", params={"after": after})
        for line in page.get("lines", []):
            if not quiet:
                print_line(ui, line)
        after = page.get("next", after)

    try:
        while True:
            drain()
            snap = call("GET", f"/api/jobs/{job_id}")
            if snap.get("status") in ("done", "failed", "cancelled"):
                drain()   # lines written between the two reads
                break
            time.sleep(poll)
    except KeyboardInterrupt:
        ui.say(f"Stopped following; job {job_id} keeps running in the app.", "warning")
        ui.say(f"→ Follow it again: {tt(f'logs {job_id} --follow')}")
        ui.say(f"→ Stop it: {demo(f'cancel {job_id}')}")
        raise SystemExit(130) from None
    if snap["status"] == "failed":
        raise job_failure(snap)
    if snap["status"] == "cancelled":
        raise Failure(f"Job {job_id} was cancelled", consequence="It stopped before it finished.",
                      actions=[f"Run it again: {snap['cli']}"] if snap.get("cli") else [])
    return snap


def start(path: str, ui: Ui, *, detach: bool = False, quiet: bool = False, **kw) -> tuple[dict, dict | None]:
    """POST something that starts a job, then follow it (unless `detach`). Returns (response, final snapshot)."""
    res = call("POST", path, **kw)
    job_id = res["job_id"]
    if detach:
        snap = call("GET", f"/api/jobs/{job_id}")
        ui.say(f"Job {job_id}: {snap.get('cli') or snap.get('kind')}")
        ui.say(f"→ Follow it: {tt(f'logs {job_id} --follow')}")
        return res, None
    return res, follow(job_id, ui, quiet=quiet)


def run_verb(fn, json_out: bool = False) -> Any:
    """Run a verb body; a Failure becomes a card on stderr (and `{"ok": false, "error"}` under --json)."""
    import typer

    from .common import emit_json
    try:
        return fn()
    except Failure as f:
        Ui().card(f)
        if json_out:
            emit_json({"ok": False, "error": f.to_dict()})
        raise typer.Exit(f.code) from None
