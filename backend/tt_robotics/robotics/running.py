# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt robotics status`: every model this machine serves, one row per model (v3 D4, DEVSTACK-677).

What runs comes from tt (`tt model ps --json --no-probe`) and docker's container list (chips, start time, published
ports, tt-model labels); nothing opens a chip (v3 D17). A co-host is one container with several models: each member
is its own row, read from the co-host's status endpoint (`GET /` on its last published port: `{members: {name:
{port, ready}}, device_owner}`). The reference stack's recipe adds what it knows (its group names, member names and
health paths).

Health is probed here, never taken from docker's health field (it says `unhealthy` for gpt-oss while gpt-oss
answers): `ready` (the health URL answers, and a co-host says the member is ready), `busy` (a co-host member holding
the chip right now, or a health check that timed out from a model that answered in the last BUSY_GRACE_S, as
`models/base.py` does), `starting` (it has not answered since its container started, for up to STARTING_GRACE_S),
`down` (anything else). When each endpoint last answered is kept in `$TT_ROBOTICS_HOME/run/health.json`, so busy
and down survive between commands.
"""
from __future__ import annotations

import json
import shlex
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

import httpx

from .. import commands, config
from . import catalog, tools

BUSY_GRACE_S = 120.0
STARTING_GRACE_S = 3600.0
PROBE_TIMEOUT_S = 2.0
HOST = "127.0.0.1"
LABEL = "org.tenstorrent.tt-model"          # tt-model's package name for a container: what its `stop` acts on
INSTANCE_LABEL = f"{LABEL}.instance"        # `serve --name NAME`: one package and profile running more than once


class NotRunning(LookupError):
    """No running model goes by that name."""


@dataclass
class RunningModel:
    name: str                    # instance name: a co-host member's, the reference stack's group, a `serve --name`
                                 # instance's, else tt-model's name; one per container (see _distinct)
    model: str                   # what it is: the bundle id, or a co-host member's model
    role: str | None             # policy | perception | None
    group: str | None            # the co-host this member runs in (its instance name)
    chips: list[int]
    endpoint: str
    health: str                  # ready | busy | starting | down
    why: str                     # what the health is based on
    uptime_s: int | None
    container: str
    stack: str | None            # the stack that started it (the reference stack's groups: "reference")
    started_by: str              # tt-robotics (this home's serve, serve --stack or demo up) | tt | other
    bundle: str = ""             # the bundle its container serves, as tt lists it (a co-host's, for its members)
    target: str = ""             # what `tt model stop|logs` take for its container: tt's own name for it
    commands: dict = field(default_factory=dict)
    owner: str | None = None     # the login its container runs as (tt-model serves as the user who asked); None: unknown
    instance: str | None = None  # tt-model's instance name (`serve --name`); None for the unnamed one
    also_stops: list[str] = field(default_factory=list)   # the other models `stop` takes down with it (stop_plan)
    profile: str | None = None   # tt-model's profile for its container
    package: str = ""            # tt-model's package name for its container (`tt model stop` acts on all of them)

    def to_dict(self) -> dict:
        d = asdict(self)
        for k in ("target", "profile", "package"):
            d.pop(k)
        return d


# ------------------------------------------------------------------------------------------- inputs
def tt_ps() -> list[dict]:
    """tt's served models (no probing: health is probed here)."""
    out = subprocess.run([tools.tt(), "model", "ps", "--json", "--no-probe"], capture_output=True, text=True, timeout=60,
                         stdin=subprocess.DEVNULL, check=False)
    if out.returncode != 0:
        tail = [ln for ln in out.stderr.splitlines() if ln.strip()]
        raise RuntimeError(f"tt model ps exited {out.returncode}" + (f": {tail[-1]}" if tail else ""))
    return [s for s in json.loads(out.stdout or "{}").get("served", []) if s.get("status", "running") == "running"]


def _recipe() -> dict:
    from .. import recipes
    try:
        return recipes.load("default")
    except (OSError, KeyError, ValueError):
        return {"groups": []}


def _state() -> dict:
    from .. import stack
    return stack.read_state()


def _get(url: str) -> tuple[str, object]:
    """("ok" | "timeout" | "refused" | "http <code>" | "error", JSON body or None)."""
    try:
        r = httpx.get(url, timeout=PROBE_TIMEOUT_S)
    except httpx.TimeoutException:
        return "timeout", None
    except httpx.ConnectError:
        return "refused", None
    except httpx.HTTPError:
        return "error", None
    try:
        body = r.json()
    except ValueError:
        body = None
    return ("ok" if r.status_code < 400 else f"http {r.status_code}"), body


# ------------------------------------------------------------------------------------------- health
def _health_file() -> Path:
    return config.RUN_DIR / "health.json"


def _read_seen() -> dict:
    try:
        return json.loads(_health_file().read_text())
    except (OSError, ValueError):
        return {}


def _write_seen(seen: dict) -> None:
    p = _health_file()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".part")
        tmp.write_text(json.dumps(seen, indent=1))
        tmp.replace(p)
    except OSError:
        pass   # a read-only home: health still works, busy/down just do not carry over


def judge(result: str, *, key: str, since: str, uptime_s: int | None, seen: dict, now: float,
          member_ready: bool | None = None, owner: bool = False) -> tuple[str, str]:
    """(health, why) for one endpoint from this probe and what was seen before; records a good answer in `seen`."""
    rec = seen.get(key) if isinstance(seen.get(key), dict) else {}
    answered = bool(rec.get("ok_at")) and rec.get("since") == since
    if owner:   # holding the chip: a request, or (not answered since its container started, still young) its warm-up
        if not answered and (uptime_s is None or uptime_s < STARTING_GRACE_S):
            return "starting", "warming up on the chip"
        return "busy", "running a request on the chip"
    if result == "ok" and member_ready is not False:
        seen[key] = {"ok_at": now, "since": since}
        return "ready", "answers"
    if result == "ok":
        return ("down", "the co-host says it is not ready") if answered else ("starting", "the co-host says it is still starting")
    if result == "timeout" and answered and now - rec["ok_at"] < BUSY_GRACE_S:
        return "busy", f"its health check timed out; it answered {now - rec['ok_at']:.0f} s ago"
    said = {"timeout": f"no answer in {PROBE_TIMEOUT_S:.0f} s: a long request, or hung", "refused": "connection refused",
            "error": "no answer"}.get(result, result)
    if not answered and (uptime_s is None or uptime_s < STARTING_GRACE_S):
        return "starting", f"not answering yet ({said})"
    return "down", f"not answering ({said})" + (f"; it last answered {_ago(int(now - rec['ok_at']))} ago" if answered else "")


def _ago(seconds: int | None) -> str:
    from ..cli.ui import elapsed
    return elapsed(float(seconds or 0))


# --------------------------------------------------------------------------------------------- rows
def _uptime(c, s: dict) -> int | None:
    if s.get("uptime_s") is not None:
        return int(s["uptime_s"])
    try:
        return int(time.time() - datetime.fromisoformat(c.started_at.replace("Z", "+00:00")[:26] + "+00:00").timestamp())
    except (AttributeError, ValueError):
        return None


def _stack_starts() -> dict[tuple[str, str], str]:
    """{(container, docker's start time): stack name} for what this home's `serve --stack` started and still records
    (`run/stacks/<name>.json`): the stack a row belongs to is the one that started that very container."""
    out: dict[tuple[str, str], str] = {}
    for f in sorted((config.RUN_DIR / "stacks").glob("*.json")):
        try:
            rec = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        for inst in (rec.get("started") or {}).values() if isinstance(rec, dict) else []:
            if isinstance(inst, dict) and inst.get("container"):
                out[(inst["container"], inst.get("since") or "")] = str(rec.get("stack") or f.stem)
    return out


def _recipe_group(recipe: dict, container: str) -> dict | None:
    return next((g for g in recipe.get("groups", []) if container in (g.get("containers") or [g.get("container")])), None)


def _distinct(rows: list[RunningModel]) -> None:
    """One name per container, so that every name `stop` and `logs` take means one of them: when two containers would
    go by the same name (the same package under two profiles, one instance name in two packages), each goes by its
    container's name without the `tt-model-` prefix instead (`xvla-base-p150-p150x2`)."""
    by: dict[str, set[str]] = {}
    for r in rows:
        by.setdefault(r.group or r.name, set()).add(r.container)
    for r in rows:
        if len(by[r.group or r.name]) > 1 and r.container:
            own = r.container.removeprefix("tt-model-")
            if r.group:
                r.group = own
            else:
                r.name = own


def running(probe: bool = True) -> list[RunningModel]:
    """One row per running model on this machine, co-host members included, in the order tt lists them."""
    from .. import board, recipes
    served = tt_ps()
    try:
        containers = {c.name: c for c in board.Box().containers()}
    except board.DockerUnavailable:
        containers = {}
    recipe, state = _recipe(), _state()
    stack_starts = _stack_starts()
    from . import serving
    served_here = serving.served_here()
    role_of = catalog.roles(fetch=probe).get   # the same with or without a catalog copy on disk
    rows: list[tuple[RunningModel, str, str, int | None, bool | None, bool]] = []   # row, probe url, since, uptime, ready, owner
    statuses: dict[str, tuple[str, object]] = {}
    for s in served:
        c = containers.get(s.get("container", ""))
        labels = c.labels if c else {}
        g = _recipe_group(recipe, s.get("container", ""))
        instance = labels.get(INSTANCE_LABEL) or None   # `serve --name`: the same bundle can run more than once
        name = g["name"] if g else instance or labels.get(LABEL) or s.get("name", "?")
        started = (state.get("groups") or {}).get(name, {}) if g else {}
        target = s.get("name", "")   # `tt model stop|logs` take the names `tt model ps` lists ...
        if g and g.get("source") == "local":   # ... except a locally built package: tt-model takes its manifest path
            local = started.get("target") or recipes.serve_target(g)
            if not Path(local).is_file():   # built in another home: its manifest, if it is this container's package
                from . import stacks
                found = stacks.vision_manifest(labels.get("org.tenstorrent.tt-model"), c.image if c else None)
                local = str(found) if found else local
            target = local if Path(local).is_file() else target
        # the stack that started this container: the reference app's `demo up` (this home's state.json), or a
        # `serve --stack` record; a container that only has a recipe group's name (served by hand, by another stack
        # with an instance of the same name, or reused by `demo up`) belongs to none
        by_stack = stack_starts.get((s.get("container", ""), c.started_at if c else ""))
        app_started = bool(started.get("started_by_tt_robotics"))
        by_serve = (s.get("container", ""), c.started_at if c else "") in served_here
        common = {"bundle": s.get("name", ""), "chips": c.chips if c else [], "uptime_s": _uptime(c, s), "container": s.get("container", ""),
                  "stack": by_stack or ((recipe.get("stack_name") or "reference") if app_started else None), "target": target,
                  "started_by": "tt-robotics" if app_started or by_stack or by_serve else
                  ("tt" if s.get("backend") == "model-manager" else "other"), "owner": login(c.user if c else ""),
                  "instance": instance, "profile": labels.get(f"{LABEL}.profile") or s.get("profile") or None,
                  "package": labels.get(LABEL) or s.get("name", "")}
        since = c.started_at if c else str(s.get("started_at"))
        if labels.get("tt.model.kind") == "cohost":
            ports = c.ports if c else []
            status_port = (g or {}).get("status_port") or (ports[-1] if ports else None)
            got = _get(f"http://{HOST}:{status_port}/") if status_port and probe else ("error", None)
            statuses[name] = got
            body = got[1] if isinstance(got[1], dict) else {}
            members = body.get("members") if isinstance(body.get("members"), dict) else {}
            known = {m["name"]: m for m in (g or {}).get("members", [])}
            if not members:   # status not answering: the recipe's members, else the container as one row
                members = {m: {"port": known[m]["port"]} for m in known} or {name: {"port": s.get("port")}}
            for m, info in members.items():
                info = info if isinstance(info, dict) else {}
                km = known.get(m, {})
                port = info.get("port") or km.get("port")
                role = "perception" if set(km.get("roles", [])) & catalog.PERCEPTION_ROLES else None   # a member's own
                row = RunningModel(name=m, model=km.get("model", m), role=role, group=name, endpoint=f"http://{HOST}:{port}",
                                   health="", why="", **common)
                rows.append((row, f"http://{HOST}:{port}{km.get('health', '/health')}", since, common["uptime_s"],
                             info.get("ready") if "ready" in info else None, body.get("device_owner") == m))
        else:
            openai = labels.get("tt.model.openai_compatible") == "true"
            km = (g or {}).get("members", [{}])[0] if g else {}
            base = f"http://{HOST}:{s.get('port')}"
            health = km.get("health") or ("/v1/models" if openai else "/health")
            role = role_of(s.get("name", ""))
            row = RunningModel(name=name, model=s.get("name", ""), role=role, group=None,
                               endpoint=s.get("base_url") if openai and s.get("base_url") else base, health="", why="", **common)
            rows.append((row, base + health, since, common["uptime_s"], None, False))
    _distinct([r[0] for r in rows])
    for row, *_ in rows:
        row.also_stops = stop_plan(row, [r[0] for r in rows]).also
    seen, now = _read_seen(), time.time()
    with ThreadPoolExecutor(max_workers=max(1, len(rows))) as pool:
        results = list(pool.map(lambda r: _get(r[1])[0] if probe else "error", rows))
    p = commands.render_robotics
    out = []
    for (row, url, since, uptime, ready, owner), result in zip(rows, results):
        row.health, row.why = judge(result, key=url, since=since, uptime_s=uptime, seen=seen, now=now,
                                    member_ready=ready, owner=owner) if probe else ("", "not probed")
        whole = row.group or row.name
        row.commands = {"logs": p("logs", whole)["command"], "stop": p("stop", whole)["command"]}
        out.append(row)
    if probe:
        _write_seen(seen)
    return out


def other_holders(rows: list[RunningModel]) -> dict:
    """chip -> Holder for the chips something other than these rows holds (a training run's claim or its process,
    another container, a process with the device open), as `serve`'s preflight sees them."""
    from . import serving
    try:
        held = serving.held_chips()
    except (OSError, RuntimeError, ValueError):
        return {}
    mine = {c for r in rows for c in r.chips}
    return {c: h for c, h in sorted(held.items()) if c not in mine}


def login(user: str) -> str | None:
    """The login of docker's `Config.User` (`1002:1002` -> `jashan`); None when it cannot tell: no user, or `0:0`,
    which tt-model passes under rootless docker (the daemon is the user's own) and a root serve would leave."""
    uid = (user or "").split(":", 1)[0]
    if not uid or uid == "0" or uid == "root":
        return None
    if not uid.isdigit():
        return uid
    import pwd
    try:
        return pwd.getpwuid(int(uid)).pw_name
    except KeyError:
        return f"uid {uid}"


def me() -> str:
    import getpass
    try:
        return getpass.getuser()
    except (KeyError, OSError):
        return f"uid {__import__('os').getuid()}"


def whose(row: RunningModel) -> str:
    """Who started a model this home's TT-Robotics did not, in words: "you (jashan), with tt serve", "alice, outside
    tt", "someone (its container does not say who), with tt serve"."""
    how = {"tt": "with tt serve", "other": "outside tt"}.get(row.started_by, "")
    if row.owner is None:
        who = "someone (its container does not say who)"
    elif row.owner == me():
        who = f"you ({row.owner})"
    else:
        who = row.owner
    return f"{who}, {how}" if how else who


def free_chips(rows: list[RunningModel], others: dict | None = None) -> list[int]:
    """This box's chips (sysfs) that no running model holds, nor anything else `serve`'s preflight counts as a
    holder (`others`, read with `other_holders` when not given)."""
    held = {c for r in rows for c in r.chips} | set(other_holders(rows) if others is None else others)
    ids = sorted(int(d.name.split("!", 1)[1]) for d in catalog.SYSFS.glob("tenstorrent!*") if d.name.split("!", 1)[1].isdigit())
    return [i for i in ids if i not in held]


def resolve(name: str, rows: list[RunningModel] | None = None) -> list[RunningModel]:
    """The rows `name` means: an instance or co-host name, a model or bundle id, an endpoint URL, or a container.
    Raises NotRunning when nothing matches."""
    rows = running(probe=False) if rows is None else rows
    key = name.rstrip("/")
    for match in (lambda r: r.name == key, lambda r: r.group == key, lambda r: key in (r.model, r.target, r.container),
                  lambda r: r.endpoint.rstrip("/") == key or r.endpoint.rstrip("/").removesuffix("/v1") == key):
        found = [r for r in rows if match(r)]
        if found:
            return found
    raise NotRunning(name)


@dataclass
class StopPlan:
    """How `stop` stops one model's container, and what else that command stops."""
    argv: list[str]
    shown: str                   # the command as a person types it
    by_tt: bool                  # `tt model stop` (takes --json), else tt's tt-model
    stops: list[RunningModel]    # one row per container the command stops, the one asked for first
    also: list[str]              # the other models it stops (their status names)


def stop_plan(row: RunningModel, rows: list[RunningModel]) -> StopPlan:
    """The narrowest command that stops `row`'s container. tt-model's `stop PACKAGE` stops every instance of the
    package: the unnamed one of each profile and each `serve --name` instance; `--profile` keeps it to one profile,
    `--name` to one instance. `tt model stop` takes no --name, so an instance is stopped with tt's tt-model
    (`tt-model stop TARGET --name NAME`). Nothing stops the unnamed instance alone: its stop takes the package's
    instances with it, and `also` names them (as it does when tt's tt-model is not found)."""
    kin = [r for r in rows if r.package == row.package] if row.package else [r for r in rows if r.container == row.container]

    def reach(profile: str | None, instance: str | None) -> list[RunningModel]:
        return [r for r in kin if (profile is None or r.profile == profile) and (instance is None or r.instance == instance)]

    ttm = tools.tt_model() if row.instance else None
    instance = row.instance if ttm else None
    profile, hits = None, reach(None, instance)
    if row.profile and len({r.container for r in reach(row.profile, instance)}) < len({r.container for r in hits}):
        profile, hits = row.profile, reach(row.profile, instance)
    tail = [row.target] + (["--name", instance] if instance else []) + (["--profile", profile] if profile else [])
    argv = [ttm, "stop", *tail] if instance else [tools.tt(), "model", "stop", *tail]
    shown = shlex.join(["tt-model", "stop", *tail] if instance else ["tt", "model", "stop", *tail])
    firsts = [row] + [r for i, r in enumerate(hits) if r.container != row.container
                      and all(x.container != r.container for x in hits[:i])]
    return StopPlan(argv=argv, shown=shown, by_tt=not instance, stops=firsts,
                    also=[r.group or r.name for r in firsts[1:]])
