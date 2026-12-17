# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""TT-Robotics' side of the tt contract (CONTRACT 5, ttcli.md section 4): recipes and status as JSON,
`up` (serve the model groups, start the app) and `down` (stop what `up` started, nothing else).

Provenance lives in `$TT_ROBOTICS_HOME/run/state.json`: which groups this home started (`started_by_tt_robotics`)
and which it found running and reused, and whether it started the app. The app itself records where it
listens in `run/app.json` (`tt-robotics serve`).
"""
from __future__ import annotations

import json
import os
import re
import signal
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import __version__, _legacy, board, config, disk, recipes
from .cli.common import prog, start_hint, stop_hint
from .cli.ui import Failure, Ui, elapsed, tilde

STATE = "state.json"
APP_PORT_TRIES = 20


class Declined(Exception):
    """The person said no to what `up` would download and write (`plan`); nothing was started."""

    def __init__(self, plan: disk.Plan):
        super().__init__("declined")
        self.plan = plan


# ----------------------------------------------------------------------------------------- logs
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
_ERROR = re.compile(r"^(error|Error|ERROR)\b|^✗ |\b[A-Z]\w*(Error|Exception)\b:|is not a pulled container package|"
                    r"could not start|did not come up|not enough disk|No space left|[Pp]ermission denied|\bfailed\b")


def log_since(log: Path, mark: int) -> list[str]:
    """The lines a log gained after byte `mark` (a tqdm line keeps its last state), without colour codes."""
    try:
        with log.open("rb") as f:
            f.seek(mark)
            text = f.read().decode(errors="replace")
    except OSError:
        return []
    lines = text.split("\n")          # not splitlines(): a progress bar's \r is not a new line
    if lines and not lines[-1]:
        lines.pop()
    return [_ANSI.sub("", ln.rstrip("\r").split("\r")[-1]).rstrip() for ln in lines]


def first_error(lines: list[str], names: list[str] = ()) -> str:
    """The first thing a tt-model run says went wrong, for a card: its `✗ NAME: why` line for one of `names` (with the
    indented lines that explain it), else the exception a traceback ends in (not its frames), else the first line that
    reads as an error. "" when nothing does."""
    lines = [_ANSI.sub("", ln) for ln in lines]

    def with_next(i: int) -> str:
        """The line and the indented ones after it, up to tt-model's `log ·` / `try:` part: without a terminal it
        wraps its notes at 80 columns, so one sentence of the explanation can span two lines."""
        t, more = lines[i].strip().removeprefix("✗").strip(), []
        for nxt in lines[i + 1:]:
            if not nxt.startswith(" ") or not nxt.strip() or nxt.strip().startswith(("log ·", "try:", "last output:", "✓", "✗", "→")):
                break
            more.append(nxt.strip())
        if more:
            t = f"{t} {' '.join(more)}" if t.endswith(":") else f"{t}: {' '.join(more)}"
        return t[:300]

    for i, ln in enumerate(lines):
        t = ln.strip()
        if any(t.startswith((f"✗ {n}:", f"could not start {n}:")) or f": could not start {n}:" in t for n in names):
            return with_next(i)
    for i, ln in enumerate(lines):
        t = ln.strip()
        if not t or t.startswith("$ "):
            continue
        if t.startswith("Traceback (most recent call last)"):
            exc = next((x.strip() for x in lines[i + 1:] if x.strip() and not x.startswith((" ", "\t"))), "")
            if exc:
                return exc[:300]
            continue
        if _ERROR.search(t):
            return with_next(i)
    return ""


def _not_pulled(lines: list[str]) -> list[str]:
    """The bundles tt-model refused because they are not pulled ("X is not a pulled container package")."""
    out = []
    for ln in lines:
        m = re.search(r"([\w.-]+/[\w.-]+) is not a pulled container package", ln)
        if m and m.group(1) not in out:
            out.append(m.group(1))
    return out


# ----------------------------------------------------------------------------------- state.json
def state_path() -> Path:
    return config.RUN_DIR / STATE


def read_state() -> dict:
    try:
        return _legacy.normalize_state(json.loads(state_path().read_text()))
    except (OSError, ValueError):
        return {}


def write_state(st: dict) -> None:
    p = state_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    st["updated_at"] = time.time()
    tmp = p.with_suffix(".json.part")
    tmp.write_text(json.dumps(st, indent=2))
    tmp.replace(p)


# -------------------------------------------------------------------------------------- recipes
def recipe_json(r: dict) -> dict:
    """One recipe in the shape tt reads (a superset of `ttdr recipes --json`)."""
    host = r.get("host", "127.0.0.1")
    groups, models = [], []
    for g in r.get("groups", []):
        ports = sorted(m["port"] for m in g["members"]) + ([g["status_port"]] if g.get("status_port") else [])
        row = {"name": g["name"], "bundle": g["bundle"], "source": g.get("source", "hub"), "manifest_name": g["manifest_name"],
               "profile": g["profile"], "chips": str(g["chips"]), "container": g["container"], "ports": ports,
               "optional": bool(g.get("optional"))}
        if g.get("status_port"):
            row["status_url"] = f"http://{host}:{g['status_port']}/"
        if g.get("source") == "local":
            row["manifest"] = g["manifest_path"]
        groups.append(row)
        cohost = g["name"] if len(g["members"]) > 1 else None
        for m in g["members"]:
            models.append({"name": m["name"], "roles": m.get("roles", []), "model": m.get("model_id") or m.get("model"),
                           "bundle": g["bundle"], "url": board.member_url(host, m),
                           "health": f"http://{host}:{m['port']}{m['health']}", "chips": str(g["chips"]), "cohosted_with": cohost})
    return {"name": r["name"], "default": bool(r.get("default")), "path": r["path"], "description": r.get("description", ""),
            "requires": r.get("requires", {}), "bundles": [g["bundle"] for g in r.get("groups", [])], "groups": groups,
            "models": models, "ui": True, "app_port": int(r.get("app_port", 8710))}


def all_recipes() -> list[dict]:
    return [recipe_json(recipes.load(str(p))) for p in recipes.paths()]


# ------------------------------------------------------------------------------------------- app
def app_info() -> dict | None:
    try:
        return json.loads((config.RUN_DIR / "app.json").read_text())
    except (OSError, ValueError):
        return None


def _is_ours(cmdline: str) -> bool:
    """A command line of this package's app (or of an older version's, which was called tacit)."""
    return "tt_robotics" in cmdline or "tt-robotics" in cmdline or _legacy.is_old_process(cmdline)


def find_apps(box: board.Box, host: str | None = None, port: int | None = None) -> list[dict]:
    """Every TT-Robotics app answering on the app's ports (the recipe's port and the next APP_PORT_TRIES - 1, where
    an app is started), from any home: url, port, version, home, pid, this_home. Only open ports are asked
    `/api/health`; an answer without `home` is not a TT-Robotics app (v3 D38)."""
    if host is None or port is None:
        h, p = config.backend_bind()
        host, port = host or h, port or p
    found = []
    for p in range(port, port + APP_PORT_TRIES):
        if not box.port_open(host, p):
            continue
        url = f"http://{host}:{p}"
        code, body = box.get(f"{url}/api/health", timeout=1.0)
        if code == 200 and isinstance(body, dict) and body.get("home"):
            found.append({"url": url, "port": p, "version": body.get("version"), "home": body["home"],
                          "pid": body.get("pid"), "this_home": body["home"] == str(config.HOME)})
    return found


def app_status(box: board.Box, host: str | None = None, port: int | None = None) -> dict:
    """Is this home's app running and answering? (`running`, `pid`, `url`, `healthy`: this home's only, the v2 shape.)
    `elsewhere` lists the TT-Robotics apps of other homes answering on the app's ports (v3 D38: status names the app
    that answers even when this home did not start it, and nothing starts a second one beside it)."""
    info = app_info()
    elsewhere = [a for a in find_apps(box, host, port) if not a["this_home"]]
    if not info:
        return {"running": False, "pid": None, "url": None, "healthy": False, "version": None, "home": None,
                "elsewhere": elsewhere}
    pid, url = info.get("pid"), info.get("url")
    alive = bool(pid) and box.alive(pid) and _is_ours(box.cmdline(pid))
    code, body = box.get(f"{url}/api/health") if alive else (0, None)
    healthy = code == 200 and isinstance(body, dict) and body.get("home") == str(config.HOME)
    return {"running": alive, "pid": pid if alive else None, "url": url, "healthy": healthy,
            "version": body.get("version") if healthy else None, "home": str(config.HOME) if healthy else None,
            "elsewhere": elsewhere}


def answering(app: dict) -> dict | None:
    """The app a person reaches: this home's when it answers, else the first other home's (url, version, home, pid,
    this_home); None when no TT-Robotics app answers."""
    if app.get("healthy"):
        return {"url": app["url"], "port": int(str(app["url"]).rsplit(":", 1)[1]), "version": app.get("version"),
                "home": str(config.HOME), "pid": app["pid"], "this_home": True}
    return (app.get("elsewhere") or [None])[0]


def replace_hint() -> str:
    return f"{prog()} ui --replace"


def not_this_home(a: dict) -> str:
    """`2.0.0b2 from ~/.tacit, not this home's (… replaces it)`: said wherever an app of another home is shown."""
    return (f"{('TT-Robotics ' + a['version']) if a.get('version') else 'TT-Robotics'} from {tilde(a['home'])}, not this "
            f"home's ({tilde(config.HOME)}); `{replace_hint()}` replaces it")


def stop_other_apps(box: board.Box, wait: float = 10.0) -> list[dict]:
    """Stop the TT-Robotics apps of other homes answering on the app's ports (`ui --replace`): the app process only,
    never a model. Each is signalled only when the pid its `/api/health` names is alive, is TT-Robotics' (or the old
    tacit's) and still answers for that home; SIGKILL only if it is still there after `wait`. Returns each app with
    `stopped` true, or false and `why`."""
    out = []
    for a in [x for x in find_apps(box) if not x["this_home"]]:
        pid = a.get("pid")
        if not pid or not box.alive(pid) or not _is_ours(box.cmdline(pid)):
            out.append({**a, "stopped": False, "why": f"pid {pid or '?'} is not a TT-Robotics process here"})
            continue
        box.kill(pid, signal.SIGTERM)
        t0 = time.monotonic()
        while box.alive(pid) and time.monotonic() - t0 < wait:
            time.sleep(0.1)
        if box.alive(pid) and _is_ours(box.cmdline(pid)):
            box.kill(pid, signal.SIGKILL)
        out.append({**a, "stopped": True})
    return out


def _free_port(box: board.Box, host: str, start: int) -> int | None:
    for port in range(start, start + APP_PORT_TRIES):
        if not box.port_open(host, port):
            return port
    return None


def web_note() -> str | None:
    """Said when an app starts from an install without the web build (qa F12: the app on :8711, started from a
    checkout's venv before `npm run build`, answered GET / with "web not built yet"); None when the build is there."""
    if (config.WEB_DIST / "index.html").is_file():
        return None
    return (f"This install has no web build ({tilde(config.WEB_DIST)}): the app answers its API, but its pages only "
            "say \"web not built yet\". Build it (cd web && npm run build, in a checkout), or start the app from an "
            "installed tt robotics.")


def start_app(box: board.Box, host: str, port: int | None, default_port: int, wait: float = 90.0) -> dict:
    """Start `tt-robotics demo serve` detached on `port` (pinned) or the first free port from `default_port`. Never
    beside a TT-Robotics app of another home (v3 D38): that is refused, naming it and the command that replaces it."""
    other = [a for a in find_apps(box, host, default_port) if not a["this_home"]]
    if other:
        a = other[0]
        raise Failure(f"A TT-Robotics app already answers at {a['url']}", detail=not_this_home(a),
                      consequence="No second app was started.",
                      actions=[f"Use it: open {a['url']}", f"Replace it with this home's app: {replace_hint()}"])
    if port is not None:
        if box.port_open(host, port):
            raise Failure(f"Port {port} is in use", detail="--port pins the app's port, and something already answers there.",
                          consequence="The models are up; the app was not started.",
                          actions=[f"Pick another: {start_hint()} --port {port + 1}", "Or leave --port out to take the next free port"])
        chosen = port
    else:
        chosen = _free_port(box, host, default_port)
        if chosen is None:
            raise Failure(f"No free port from {default_port} to {default_port + APP_PORT_TRIES - 1}",
                          consequence="The models are up; the app was not started.")
    log = config.LOGS_DIR / "app.log"
    env = {**os.environ, "TT_ROBOTICS_HOME": str(config.HOME), "TT_ROBOTICS_HOST": host}
    env.pop("TT_ROBOTICS_PORT", None)
    pid = box.spawn([sys.executable, "-m", "tt_robotics.cli", "demo", "serve", "--port", str(chosen)], log, env=env)
    url = f"http://{host}:{chosen}"
    t0 = time.monotonic()
    try:
        while time.monotonic() - t0 < wait:
            code, body = box.get(f"{url}/api/health", timeout=1.0)
            if code == 200 and isinstance(body, dict) and body.get("home") == str(config.HOME):
                return {"pid": pid, "port": chosen, "url": url}
            if not box.alive(pid):
                break
            time.sleep(0.25)
    except KeyboardInterrupt:   # it runs in its own session, so the Ctrl-C did not reach it: nothing has it on record yet
        box.kill(pid)
        raise
    tail = [ln for ln in log.read_text(errors="replace").splitlines() if ln.strip()] if log.exists() else []
    box.kill(pid)
    raise Failure("The app did not start", evidence=tail[-1][:300] if tail else "", log_path=str(log),
                  consequence="The models are up; the app is not.", actions=[f"Read the log: less {tilde(log)}"])


def stop_app(box: board.Box, wait: float = 10.0) -> str:
    """Stop this home's app, only after checking the pid is TT-Robotics' and answers for this home."""
    info = app_info()
    if not info or not info.get("pid"):
        return "not running"
    pid = info["pid"]
    if not box.alive(pid):
        (config.RUN_DIR / "app.json").unlink(missing_ok=True)
        return "not running (stale app.json removed)"
    if not _is_ours(box.cmdline(pid)):
        return f"left alone: pid {pid} is not TT-Robotics"
    code, body = box.get(f"{info.get('url')}/api/health")
    if code == 200 and isinstance(body, dict) and body.get("home") not in (None, str(config.HOME)):
        return f"left alone: the app at {info.get('url')} belongs to {body.get('home')}"
    box.kill(pid, signal.SIGTERM)
    t0 = time.monotonic()
    while box.alive(pid) and time.monotonic() - t0 < wait:
        time.sleep(0.1)
    if box.alive(pid) and _is_ours(box.cmdline(pid)):
        box.kill(pid, signal.SIGKILL)
    return "stopped"


# ---------------------------------------------------------------------------------------- status
def status(recipe: dict, box: board.Box | None = None) -> dict:
    """Probes with timeouts of 2 s or less; never starts or stops anything."""
    box = box or board.Box()
    st = read_state()
    b = board.read(recipe, box, st)
    app = app_status(box, recipe.get("host", "127.0.0.1"), int(recipe.get("app_port", 8710)))
    required = [g for g in b["groups"] if not g["optional"]]
    ready = bool(required) and all(g["state"] == "ready" for g in required) and app["healthy"]
    degraded = any(g["state"] != "ready" for g in b["groups"] if g["optional"])
    return {"version": __version__, "home": str(config.HOME), "recipe": recipe["name"], "ready": ready, "degraded": degraded,
            "docker": b["docker"], "app": app, "groups": b["groups"]}


# --------------------------------------------------------------------------------------------- up
def serve_argv(tt_model: str, group: dict) -> list[str]:
    argv = [tt_model, "serve", recipes.serve_target(group), "--device-id", str(group["chips"]), "--port", str(group["port"])]
    if group.get("profile") and group["profile"] != "default":
        argv += ["--profile", group["profile"]]
    return argv + ["--detach"]


def _stop_group(box: board.Box, tt_model: str, group: dict, target: str | None = None) -> int:
    """Stop one group: `tt-model deploy down` for an instance of the recipe's stack (its container carries the
    instance name), else `tt-model stop` for what it was served from."""
    if group.get("stack_instance") and not target:
        from .robotics import stacks
        f = stacks.render(stacks.load(group["stack_path"]), [group["stack_instance"]],
                          config.RUN_DIR / "stacks" / f"{group['stack_instance']}.down.yaml")
        return box.run([tt_model, "deploy", "down", str(f)], config.LOGS_DIR / "serve.log")
    return box.run([tt_model, "stop", target or recipes.serve_target(group)], config.LOGS_DIR / "serve.log")


@dataclass
class _Run:
    """What one `up` has started so far, for its Ctrl-C handler (`_interrupted`)."""
    box: board.Box
    by_name: dict
    tt_model: str | None = None
    st: dict = field(default_factory=lambda: {"groups": {}})
    groups: list[str] = field(default_factory=list)   # recorded in state.json before tt-model was asked to start them
    pulling: bool = False                              # pulls or the vision build began
    app: bool = False                                  # this run started the app


def up(recipe: dict, ui: Ui, *, port: int | None = None, wait: float = 1800.0, box: board.Box | None = None,
       tt_model: str | None = None, build_vision: Callable[[dict, Ui], dict] | None = None, poll: float = 5.0,
       setup: Callable[[Ui], object] | None = None, with_optional: bool = False,
       confirm: Callable[[disk.Plan], bool] | None = None) -> dict:
    """Serve what is absent, wait for what boots, reuse what runs, then start the app (or reuse it).
    The recipe's stack file's groups that are absent start with one `tt-model deploy up` on a file holding only
    them (v3 D7); tt-model rolls those back if one fails. Optional groups (DECISIONS 22; not in the stack file) are
    reused when they run and served, not waited for, only `with_optional`; one that cannot run only gets a note.
    Before anything is pulled, built or served, what the absent groups still download and write is stated and checked
    against the free space (`disk.plan`), and `confirm(plan)` is asked; False raises Declined. Without `confirm` a run
    that downloads or writes anything is refused (nothing can ask). Bundles tt-model has not pulled are pulled, with
    their weights, before the deploy. Ctrl-C at any point stops what this run started, and says so (`_interrupted`)."""
    run = _Run(box or board.Box(), {g["name"]: g for g in recipe.get("groups", [])}, tt_model)
    try:
        return _up(recipe, ui, run, port=port, wait=wait, build_vision=build_vision, poll=poll, setup=setup,
                   with_optional=with_optional, confirm=confirm)
    except KeyboardInterrupt:
        _interrupted(run, ui)
        raise


def _up(recipe: dict, ui: Ui, run: _Run, *, port: int | None, wait: float, build_vision: Callable[[dict, Ui], dict] | None,
        poll: float, setup: Callable[[Ui], object] | None, with_optional: bool,
        confirm: Callable[[disk.Plan], bool] | None) -> dict:
    """`up`, keeping `run` current: the state it writes, the groups it recorded, the app it started."""
    box, by_name, tt_model = run.box, run.by_name, run.tt_model
    st = read_state()
    if st.get("recipe") and st.get("recipe") != recipe["name"] and any(v.get("started_by_tt_robotics") for v in st.get("groups", {}).values()):
        raise Failure(f"TT-Robotics is running recipe {st['recipe']}", consequence="Nothing was started.",
                      actions=[f"Stop it first: {stop_hint()}", f"Or keep it: {start_hint()} --recipe {st['recipe']}"])
    groups = {n: g for n, g in st.get("groups", {}).items() if n in by_name or g.get("started_by_tt_robotics")}
    st = run.st = {"recipe": recipe["name"], "recipe_path": recipe["path"], "groups": groups, "app": st.get("app", {})}
    with ui.step(f"recipe {recipe['name']} · {len(by_name)} groups") as s:
        b = board.read(recipe, box, st)
        s.detail = ", ".join(f"{g['name']} {g['state']}" for g in b["groups"])
    for g in b["groups"]:
        if g["state"] == "blocked" and g["optional"]:
            ui.row("○", f"{g['name']:<7} chip {','.join(map(str, g['chips']))}  not served (optional): {g['blocked_by']}", "muted")
    blocked = [g for g in b["groups"] if g["state"] == "blocked" and not g["optional"]]
    if blocked:
        g = blocked[0]
        holder = _holder_target(box, g["chips"])
        raise Failure(f"Chip {g['chips'][0] if g['chips'] else '?'} is not free for the {g['name']} group",
                      detail=g["blocked_by"], consequence="Nothing was pulled, built or served.",
                      actions=["See what holds it: tt model ps"]
                      + ([f"Stop it if it is yours: tt model stop {holder}"] if holder else [])
                      + [f"Also blocked: {x['name']} ({x['blocked_by']})" for x in blocked[1:]])
    app = app_status(box, recipe.get("host", "127.0.0.1"), int(recipe.get("app_port", 8710)))
    reach = answering(app)
    if all(g["state"] == "ready" for g in b["groups"] if not g["optional"]) and reach:
        for g in b["groups"]:
            if g["state"] in ("ready", "booting"):
                st["groups"].setdefault(g["name"], {"container": g["container"], "started_by_tt_robotics": False})
        write_state(st)
        _note_optional(b["groups"], ui)
        if not reach["this_home"]:      # never a second app beside another home's (v3 D38)
            ui.row("!", f"app     {reach['url']}  answers: {not_this_home(reach)}", "warning")
        ui.say(f"The reference app is already running: {reach['url']}")
        _about(recipe, ui)
        return {"already_running": True, "url": reach["url"], "started": [],
                "reused": [g["name"] for g in b["groups"] if g["state"] in ("ready", "booting")]}

    noted: set[str] = set()   # optional groups already reported
    absent = [by_name[g["name"]] for g in b["groups"] if g["state"] == "absent"]
    for g in b["groups"]:
        if g["state"] in ("ready", "booting") and not st["groups"].get(g["name"], {}).get("started_by_tt_robotics"):
            st["groups"][g["name"]] = {"container": g["container"], "started_by_tt_robotics": False}
            ui.row("○", f"{g['name']:<7} chip {','.join(map(str, g['chips']))}  already running, reused", "muted",
                   detail="" if g["state"] == "ready" else
                   "(still booting; optional, the app does not wait for it)" if g["optional"] else "(still booting)")
            if g["optional"]:
                noted.add(g["name"])
    started: list[str] = []
    for g in [g for g in absent if g.get("optional") and not with_optional]:
        ui.row("○", f"{g['name']:<7} chip {','.join(map(str, g['chip_list']))}  not served (optional; "
                    f"{start_hint()} --with-optional serves it)", "muted")
        noted.add(g["name"])
    absent = [g for g in absent if not g.get("optional") or with_optional]
    attempted = [g["name"] for g in absent]
    failed: list[str] = []
    rolled_back: list[str] = []   # what tt-model's deploy up stopped again when one of its instances failed
    evidence, missing = "", []    # the first error tt-model gave, and the bundles it said are not pulled
    if absent:
        if tt_model is None:
            from .cli import tt_model as ttm
            with ui.step("tt-model with the co-host runtime and deploy") as s:
                tt_model = run.tt_model = str(ttm.require_cohost(deploy=any(g.get("stack_instance") for g in absent)))
                s.detail = tilde(tt_model)
        log = config.LOGS_DIR / "serve.log"
        plan = _check_disk(recipe, absent, box, tt_model, ui, confirm)
        pulls = {n.group: n for n in plan.to_pull}
        run.pulling = True
        for g in absent:
            if g.get("source") == "local":
                if build_vision is None:
                    from .cli import vision
                    build_vision = lambda grp, u: vision.build(grp, u, checked_tt_model=tt_model)  # noqa: E731 - shown above
                build_vision(g, ui)
            elif g["name"] in pulls:
                _pull(box, tt_model, pulls[g["name"]], log, ui)
        in_stack = [g for g in absent if g.get("stack_instance")]
        if in_stack:
            from .robotics import stacks
            names = [g["name"] for g in in_stack]
            full = stacks.load(recipe["stack_path"])
            mine = stacks.Stack(full.name, full.path, [i for i in full.instances if i.name in {g["stack_instance"] for g in in_stack}])
            try:   # one bring-up at a time on the box; a chip another run claimed, or a taken container name, refuses
                with stacks.bring_up_lock(f"demo up ({full.name})"):
                    blocked = [x for x in stacks.plan(mine, containers=[c for c in box.containers() if c.running])
                               if x.state == "blocked"]
                    if blocked:
                        raise stacks.StackError(f"{blocked[0].name}: {blocked[0].why}", instance=blocked[0].name)
                    for name in names:   # recorded first: what a run stopped half-way leaves, `demo down` stops
                        st["groups"][name] = {"container": by_name[name]["container"], "started_by_tt_robotics": True,
                                              "stack_instance": by_name[name]["stack_instance"], "started_at": time.time()}
                    run.groups += names
                    write_state(st)
                    with ui.step(f"serve {', '.join(names)} (tt-model deploy up {tilde(recipe['stack_path'])})") as s:
                        st_file = stacks.render(stacks.load(recipe["stack_path"]), [g["stack_instance"] for g in in_stack],
                                                config.RUN_DIR / "stacks" / f"{recipe.get('stack_name', 'stack')}.up.yaml")
                        mark = log.stat().st_size if log.exists() else 0
                        rc = box.run([tt_model, "deploy", "up", str(st_file)], log)
                        if rc == 0:
                            started += names
                            s.detail = "every instance ready"
                        else:
                            lines = log_since(log, mark)
                            failed = stacks._failed_instances(lines, names) or names
                            rolled_back = names
                            evidence, missing = first_error(lines, names), _not_pulled(lines)
                            for name in names:          # tt-model stopped what its deploy started
                                st["groups"].pop(name, None)
                            s.detail = f"tt-model deploy up failed for {', '.join(failed)}; it stopped what it started"
            except stacks.StackError as e:
                raise Failure(str(e), detail=e.detail, consequence="Nothing was started for the stack.",
                              actions=[f"See who holds what: {prog()} status", f"Then: {start_hint()}"], code=1) from None
            write_state(st)
        for g in [g for g in absent if not g.get("stack_instance")]:   # optional, asked for: served, not waited for
            st["groups"][g["name"]] = {"container": g["container"], "started_by_tt_robotics": True,   # recorded first too
                                       "target": recipes.serve_target(g), "started_at": time.time()}
            run.groups.append(g["name"])
            write_state(st)
            rc = box.run(serve_argv(tt_model, g), log)
            if rc == 0:
                started.append(g["name"])
            else:
                st["groups"].pop(g["name"], None)
                ui.note(f"{g['name']} (optional) did not start: tt-model serve exited {rc}; see {tilde(log)}")
            write_state(st)
    else:
        write_state(st)

    # wait for every group to be ready (or for the ones that fail to settle)
    waiting = {g["name"] for g in b["groups"] if g["state"] == "booting" and not g["optional"]} | \
        {n for n in started if not by_name[n]["optional"]}
    t0 = time.monotonic()
    while waiting and time.monotonic() - t0 < wait:
        now = board.read({**recipe, "groups": [by_name[n] for n in waiting]}, box, st)
        for g in now["groups"]:
            if g["state"] == "ready":
                waiting.discard(g["name"])
                ui.row("✓", f"{g['name']:<7} chip {','.join(map(str, g['chips']))}  ready", "success", time.monotonic() - t0)
            elif g["state"] in ("absent", "blocked"):
                waiting.discard(g["name"])
                failed.append(g["name"])
                ui.row("✗", f"{g['name']:<7} chip {','.join(map(str, g['chips']))}  {g['state']}"
                       + (f": {g['blocked_by']}" if g.get("blocked_by") else " (its container stopped)"), "error")
        if waiting:
            time.sleep(poll)
    timed_out = sorted(waiting)
    for n in timed_out:
        ui.row("✗", f"{n:<7} chip {by_name[n]['chips']}  not ready after {elapsed(wait)}", "error")
    bad = sorted(set(failed) | set(timed_out))
    if bad:
        stopped = _rollback(box, tt_model, by_name, st, [n for n in bad if n in attempted], ui)
        kept = [n for n in bad if n not in attempted]
        serve_log = config.LOGS_DIR / "serve.log"
        live = _live(box)
        # every hint works as typed: a model's log only while its container runs (a stopped one has none to show)
        actions = ([f"Pull it: tt model pull {m}" for m in missing]
                   + [f"See its log: tt model logs {recipes.serve_target(by_name[n])}" for n in kept
                      if live is not None and set(by_name[n].get("containers") or [by_name[n]["container"]]) & live]
                   + ([f"Read what tt-model said: less {tilde(serve_log)}"] if serve_log.exists() else [])
                   + [f"Then: {start_hint()}" if missing else f"Try again: {start_hint()}"])
        raise Failure(f"{', '.join(bad)} did not come up", evidence=evidence,
                      log_path=str(serve_log) if serve_log.exists() else None,
                      consequence=(f"tt-model stopped what this run's deploy started: {', '.join(rolled_back)}. " if rolled_back else "")
                      + ("Stopped what this run started and did not come up: " + ", ".join(stopped) + ". " if stopped else "")
                      + (f"Left running (it was running before): {', '.join(kept)}. " if kept else "")
                      + "Ready groups stay up; the app was not started.",
                      actions=actions)

    optional = [g for g in recipe.get("groups", []) if g.get("optional") and g["name"] not in noted]
    if optional:
        _note_optional(board.read({**recipe, "groups": optional}, box, st)["groups"], ui)
    from .steps import setup_state
    if not setup_state()["done"]:   # the MediaPipe models (required) and the sample videos (best effort)
        if setup is None:
            from . import assets
            setup = lambda u: assets.run(u, strict=False)  # noqa: E731
        try:
            setup(ui)
        except Failure as f:
            f.consequence = f.consequence or "The models are up; the app was not started."
            raise
    if app["healthy"]:
        ui.row("○", f"app     {app['url']}  already running, reused", "muted")
        url = app["url"]
    elif app["elsewhere"]:              # never a second app beside another home's (v3 D38)
        a = app["elsewhere"][0]
        ui.row("!", f"app     {a['url']}  answers: {not_this_home(a)}", "warning")
        url = a["url"]
    else:
        with ui.step("app") as s:
            info = start_app(box, recipe.get("host", "127.0.0.1"), port, int(recipe.get("app_port", 8710)))
            s.detail = info["url"]
        st["app"] = {"started_by_tt_robotics": True, "pid": info["pid"], "port": info["port"], "url": info["url"]}
        run.app = True
        url = info["url"]
        if web_note():
            ui.say(web_note(), "warning")
    write_state(st)
    ui.say(f"The reference app is running: {url}")
    _about(recipe, ui)
    return {"already_running": False, "url": url, "started": started,
            "reused": [n for n, v in st["groups"].items() if not v.get("started_by_tt_robotics")]}


def _holder_target(box: board.Box, chips: list[int]) -> str | None:
    """What `tt model stop` takes for the tt-model container holding one of `chips` (its bundle id); None when that is
    not a tt-model container served from a bundle (a hint naming it would not work)."""
    try:
        live = [c for c in box.containers() if c.running and set(c.chips) & set(chips)]
    except board.DockerUnavailable:
        return None
    return next((c.labels.get("org.tenstorrent.tt-model.repo") for c in live
                 if c.labels.get("org.tenstorrent.tt-model.repo")), None)


def _about(recipe: dict, ui: Ui) -> None:
    """What the reference app is, and the licences that limit its models (679.5, 706.3)."""
    ui.note("An example of what the chips do together (teach a robot by showing it), not a product.")
    if recipe.get("licences"):
        ui.note(f"Licences: {recipe['licences']}")


def _note_optional(rows: list[dict], ui: Ui) -> None:
    for g in rows:
        if g.get("optional") and g["state"] not in ("ready", "blocked"):   # a blocked one was noted at the start
            ui.row("○", f"{g['name']:<7} chip {','.join(map(str, g['chips']))}  {g['state']} (optional; the app does not wait for it)",
                   "warning")


def _live(box: board.Box) -> set[str] | None:
    """The names of the running containers; None when docker cannot be read."""
    try:
        return {c.name for c in box.containers() if c.running}
    except board.DockerUnavailable:
        return None


def _rollback(box: board.Box, tt_model: str | None, by_name: dict, st: dict, names: list[str], ui: Ui,
              only_live: bool = True) -> list[str]:
    """Stop the groups this run started (or tried to) that did not come up, if a container of theirs runs (with
    `only_live` False, each of them: a container whose start was under way when the run was stopped may run by now).
    state.json drops each one as it stops, so what a second Ctrl-C cuts short still names only what is left."""
    live = _live(box)
    stopped = []
    for n in names:
        if only_live and live is not None and not set(by_name[n].get("containers") or [by_name[n]["container"]]) & live:
            st["groups"].pop(n, None)
            write_state(st)
            continue
        rc = _stop_group(box, tt_model or "tt-model", by_name[n], st["groups"].get(n, {}).get("target"))
        ui.row("✓" if rc == 0 else "✗", f"{n:<7} stopped (this run started it)", "muted" if rc == 0 else "error")
        if rc == 0:
            stopped.append(n)
            st["groups"].pop(n, None)
            write_state(st)
    write_state(st)
    return stopped


def _interrupted(run: _Run, ui: Ui) -> None:
    """Ctrl-C during `up`: stop what this run started and say what is left, whatever step it was in. That is the app it
    started and each group it recorded and has not stopped (tt-model's `deploy up` got the same Ctrl-C and was
    stopped with this run before it could stop them; a start under way may land, so each is stopped, answering yet or
    not). A second Ctrl-C leaves the rest to `demo down`, and the last line names them."""
    _clear_echo(ui)
    st = run.st
    names = [n for n in run.groups if st["groups"].get(n, {}).get("started_by_tt_robotics")]
    app = run.app and bool(st.get("app"))
    if not names and not app:
        if run.groups:      # tt-model or this run's failure path stopped them already
            ui.say(f"Stopped. Nothing this run started is left running; {start_hint()} starts again.")
        elif run.pulling:
            ui.say(f"Stopped before anything was served; what was downloaded stays. Go on: {start_hint()}", "warning")
        else:
            ui.say("Stopped. Nothing was pulled, built or served.")
        return
    ui.say(f"Ctrl-C: stopping what this run started ({', '.join((['the app'] if app else []) + names)}); "
           "Ctrl-C again leaves them running.", "warning")
    try:
        if app:
            res = stop_app(run.box)
            ok = res == "stopped" or res.startswith("not running")
            ui.row("✓" if ok else "✗", f"{'app':<7} {'stopped (this run started it)' if ok else res}", "muted" if ok else "error")
            if ok:
                st["app"] = {}
                write_state(st)
        _rollback(run.box, run.tt_model, run.by_name, st, names, ui, only_live=False)
    except KeyboardInterrupt:
        _clear_echo(ui)
        write_state(st)     # what stopped before the second Ctrl-C, if its own write was cut short
    left = (["the app"] if app and st.get("app") else []) + [n for n in names if n in st["groups"]]
    if left:
        ui.say(f"Left running: {', '.join(left)}. Stop them: {stop_hint()}", "warning")
    else:
        ui.say(f"Stopped. Nothing this run started is left running; {start_hint()} starts again.")


def _clear_echo(ui: Ui) -> None:
    """Start the line again: the terminal echoed ^C where the cursor was (a no-op when stderr is not a terminal)."""
    from rich.control import Control, ControlType
    ui.console.control(Control((ControlType.CARRIAGE_RETURN,), (ControlType.ERASE_IN_LINE, 2)))


def _check_disk(recipe: dict, groups: list[dict], box: board.Box, tt_model: str, ui: Ui,
                confirm: Callable[[disk.Plan], bool] | None) -> disk.Plan:
    """Say what serving `groups` downloads and writes, refuse when a disk cannot hold it, and ask before going on
    (finding 1 of tt-cli#163: a `demo up` that said nothing filled a 50 GB disk in four minutes)."""
    p = disk.plan(groups, box, tt_model, vision_build=f"{prog()} demo vision build")
    if not p.worth_asking():
        return p
    ui.say(p.headline())
    for n in p.needs:
        ui.note(n.line())
    for line in p.place_lines():
        ui.note(line)
    what = f"the {recipe.get('stack') or recipe['name']} stack"
    if p.short:
        worst = max(p.short, key=lambda x: x.short)
        raise Failure(f"Not enough disk space for {what}",
                      detail=f"It needs about {disk.gb(worst.need)} on {worst.mount}, and {disk.gb(worst.free)} is free there.",
                      consequence="Nothing was pulled, built or served.",
                      actions=[f"Free at least {disk.gb(worst.short)} on {worst.mount}, then: {start_hint()}"])
    if confirm is None:
        raise no_terminal(p, start_hint())
    if not confirm(p):
        raise Declined(p)
    return p


def no_terminal(plan: disk.Plan, again: str) -> Failure:
    """The refusal when a run would download or write gigabytes and nothing can ask first (tt's rule: no silent yes)."""
    what = (f"download about {disk.gb(plan.download)}" if plan.download
            else f"write about {disk.gb(plan.cache)} on the models' first start")
    return Failure(f"This run would {what}", detail="stdin is not a terminal (or --json is on), so it cannot ask first.",
                   consequence="Nothing was pulled, built or served.",
                   actions=[f"Go ahead: {again} --yes"] + [f"Or download it first: {c}" for c in plan.pull_commands()],
                   code=2)


def _pull(box: board.Box, tt_model: str, need: disk.Need, log: Path, ui: Ui) -> None:
    """`tt-model pull BUNDLE --with-weights` (what `tt model pull` does), so the first start converts weights that are
    already here instead of fetching them silently inside the container."""
    mark = log.stat().st_size if log.exists() else 0
    with ui.step(f"pull {need.bundle}") as s:
        s.detail = f"about {disk.gb(need.download)}" if need.sized and need.download else ""
        rc = box.run([tt_model, "pull", need.bundle, "--with-weights"], log)
        if rc != 0:
            raise Failure(f"Could not pull {need.bundle}", evidence=first_error(log_since(log, mark)), log_path=str(log),
                          consequence="Nothing was served. What was downloaded stays.",
                          actions=[f"Pull it here to see why: tt model pull {need.bundle}", f"Then: {start_hint()}"])


# ------------------------------------------------------------------------------------------- down
def down(recipe: dict | None, ui: Ui, *, keep_models: bool = False, box: board.Box | None = None,
         tt_model: str | None = None) -> dict:
    """Stop the app and the groups `up` started; leave reused groups running, and an app `ui` started unless
    `keep_models` (stop only the app). Idempotent."""
    box = box or board.Box()
    st = read_state()
    out = {"app": None, "stopped": [], "left_running": [], "gone": []}
    if st.get("app", {}).get("by") == "ui" and not keep_models:   # the web UI on its own (`ui`), not the reference
        info = app_info()                                                # app's: it keeps running unless asked for
        if info and box.alive(info.get("pid") or 0):
            ui.row("○", f"app     {info.get('url')}  left running (started by {prog()} ui; {prog()} ui --stop stops it)",
                   "muted")
            out["app"] = "left running"
    elif st.get("app", {}).get("started_by_tt_robotics"):
        with ui.step("app") as s:
            out["app"] = stop_app(box)
            s.detail = out["app"]
        st["app"] = {}
    else:
        info = app_info()
        if info and box.alive(info.get("pid") or 0):
            ui.row("○", f"app     {info.get('url')}  left running (not started by demo up)", "muted")
            out["app"] = "left running"
    by_name = {g["name"]: g for g in (recipe or {}).get("groups", [])}
    try:
        live = {c.name for c in box.containers() if c.running}
    except board.DockerUnavailable:
        live = None
    # A recipe group that runs but is not in the state: served outside TT-Robotics after tt-robotics up ran (tt saw the stack ready
    # and did not call up), so nobody recorded it as reused. Said only while this stack is up (state.json exists).
    for name in sorted(set(by_name) - set(st.get("groups", {})) if st else []):
        if live is not None and by_name[name].get("container") in live:
            out["left_running"].append(name)
            ui.row("○", f"{name:<7} left running (not started by demo up)", "muted")
    for name, g in sorted(st.get("groups", {}).items()):
        if not g.get("started_by_tt_robotics"):
            out["left_running"].append(name)
            ui.row("○", f"{name:<7} left running (it was running before demo up)", "muted")
            continue
        if keep_models:
            out["left_running"].append(name)
            ui.row("○", f"{name:<7} kept (--keep-models)", "muted")
            continue
        if live is not None and g.get("container") not in live:
            out["gone"].append(name)
            ui.row("○", f"{name:<7} already stopped", "muted")
            continue
        if tt_model is None:
            from .cli import tt_model as ttm
            tt_model = str(ttm.find())
        with ui.step(f"{name:<7} stop") as s:
            if g.get("stack_instance") and name in by_name:   # served by `deploy up`: its container has the instance name
                target = f"tt-model deploy down ({g['stack_instance']})"
                rc = _stop_group(box, tt_model, by_name[name])
            else:
                target = g.get("target") or (recipes.serve_target(by_name[name]) if name in by_name else None)
                if target is None:
                    raise Failure(f"Do not know how {name} was served", detail="state.json has no target for it.")
                rc = box.run([tt_model, "stop", target], config.LOGS_DIR / "serve.log")
            if rc != 0:
                bundle = g.get("target") or (recipes.serve_target(by_name[name]) if name in by_name else None)
                raise Failure(f"{target if target.startswith('tt-model ') else 'tt-model stop ' + target} failed (exit {rc})",
                              log_path=str(config.LOGS_DIR / "serve.log"),
                              consequence=f"{name} may still be running.",
                              actions=[f"Try: tt model stop {bundle}"] if bundle else [f"See what runs: {prog()} status"])
            s.detail = target
        out["stopped"].append(name)
    keep = {n: g for n, g in st.get("groups", {}).items() if n not in out["stopped"] and n not in out["gone"]}
    if keep_models:
        st["groups"] = keep
        write_state(st)
    elif out["app"] == "left running" and st.get("app", {}).get("by") == "ui":
        write_state({"app": st["app"]})   # the web UI keeps running: so does its record (`ui --stop` reads it)
    elif state_path().exists():
        state_path().unlink()
    if not out["stopped"] and out["app"] in (None, "not running") and not out["left_running"]:
        ui.say("Nothing to stop.")
    return out
