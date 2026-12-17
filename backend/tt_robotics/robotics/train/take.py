# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`train --take-chips` (DEVSTACK-680.3, 680.4): stop the models served on the chips a run needs, train, then serve
exactly those models again (same model, profile, chips, port) when the run ends, however it ends.

Before anything stops, a restore record is written to `DATA/train/take-chips/<run id>.json`: each model as it ran and
how it comes back. A model that is an instance of a stack file (`stacks/`: the reference stack's vision, speech and
llm) comes back through that stack's `tt-model deploy up`, for the stopped instances only (core's `stacks.up`, so the
file's args and local packages apply); any other model through `tt serve MODEL --device-id CHIPS --port PORT --profile
PROFILE --yes`, which returns once the endpoint answers. A run killed before it gave the models back leaves its record
pending: `train --restore` finishes it.

Only models served through tt can be taken, and only your own: a chip held by a process, a container tt did not start,
another run or a model another user served is refused by name before anything stops. Each model is stopped once with `tt model stop`; a refusal is a card (v3 D29),
and what was already stopped is served again."""
from __future__ import annotations

import contextlib
import json
import os
import subprocess
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ...cli.ui import Failure, Ui, tilde

STOP_WAIT_S = 120          # a stopped model's chips must read free within this
SERVE_TIMEOUT_S = 30 * 60  # `tt serve` returns once the endpoint answers; a cold model can take many minutes


@dataclass
class Model:
    """One model a run took: as it ran, and how it comes back."""
    name: str                       # tt's name for it (`tt model ps`)
    target: str                     # what `tt model stop` and `tt serve` take (a local package: its manifest path)
    container: str
    chips: list[int]
    port: int | None
    profile: str | None
    stack: str | None = None        # the stack file it is an instance of: it comes back through that stack
    instance: str | None = None
    image: str | None = None        # the image its container ran (a local package must come back as the same build)
    state: str = "running"          # running | stopped | restored | failed
    error: str | None = None
    commands: dict = field(default_factory=dict)   # stop, restore: as a person types them

    def where(self) -> str:
        chips = ",".join(map(str, self.chips))
        return f"chip{'s' if len(self.chips) > 1 else ''} {chips}" + (f", port {self.port}" if self.port else "")


def _prog() -> str:
    from ...cli.common import prog
    return prog()


def record_dir() -> Path:
    from . import runs_dir
    return runs_dir() / "take-chips"


def _tt() -> str:
    from .. import tools
    return tools.tt()


def _serve_argv(m: Model) -> list[str]:
    from .. import serving
    return serving.serve_argv(m.target, device_id=",".join(map(str, m.chips)), port=m.port, profile=m.profile, yes=True)


def _shown(argv: list[str]) -> str:
    import shlex
    return shlex.join(["tt", *argv[1:]])


# --------------------------------------------------------------------------------------------------- what to take
def plan(chips: list[int]) -> list[Model]:
    """The models to stop so that `chips` are free. Refuses (Failure, nothing stopped) a chip held by anything that is
    not a model served through tt, and a model `tt model stop` could not stop alone."""
    from ... import board
    from .. import chips as box
    from .. import running, stacks

    held = box.holders(include_claims=False)
    others = {c: h for c, h in held.items() if c in chips and h is not None and h.kind != "model"}
    if others:
        raise Failure(f"Chip{'s' if len(others) > 1 else ''} {', '.join(map(str, sorted(others)))} cannot be taken",
                      detail="\n".join(f"chip {c}: {h.describe()}" for c, h in sorted(others.items())),
                      consequence="Nothing was stopped; --take-chips stops only models served through tt.",
                      actions=[f"See who holds what: {_prog()} status"], code=1)
    names = sorted({h.name for c, h in held.items() if c in chips and h is not None})
    if not names:
        return []
    try:
        served = {s.get("container"): s for s in running.tt_ps()}
        rows = running.running(probe=False)
        containers = {c.name: c for c in board.Box().containers() if c.running}
    except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as e:
        raise Failure("Cannot read what tt serves", detail=str(e), consequence="Nothing was stopped.", code=1) from None
    try:
        files = stacks.all_stacks()
    except stacks.StackError:
        files = []
    recipe = running._recipe()
    out = []
    for name in names:
        s, c = served.get(name), containers.get(name)
        mine = [r for r in rows if r.container == name]
        if s is None or c is None or not mine:
            raise Failure(f"{name} holds a chip this run needs, and tt does not list it",
                          detail="--take-chips stops and restores only models served through tt (`tt model ps`).",
                          consequence="Nothing was stopped.", actions=[f"See who holds what: {_prog()} status"], code=1)
        owner = mine[0].owner
        if owner is not None and owner != running.me():   # Nate's QB2 test, finding 19: never another person's model
            held_here = sorted(set(c.chips) & set(chips))
            raise Failure(f"{name} on chip {', '.join(map(str, held_here))} is {owner}'s",
                          detail=f"Its container runs as {owner}: --take-chips stops, and serves again, only models "
                                 "that are yours.",
                          consequence="Nothing was stopped.",
                          actions=[f"Ask {owner} to free chip {', '.join(map(str, held_here))}",
                                   f"See which chips are free: {_prog()} status"], code=1)
        target = mine[0].target or s.get("name", "")
        also = sorted({r.container for r in rows if r.target == target and r.container != name})
        if also:
            raise Failure(f"tt model stop {target} would also stop {', '.join(also)}",
                          detail=f"{target} runs more than once; --take-chips stops only what holds the chips it needs.",
                          consequence="Nothing was stopped.", code=1)
        m = Model(name=s.get("name", name), target=target, container=name, chips=sorted(c.chips), port=s.get("port"),
                  profile=s.get("profile"), image=c.image or None)
        found = [(st, i) for st in files for i in st.instances if stacks.serves(c, i)
                 and (i.chips is None or sorted(i.chips) == m.chips) and (i.port is None or i.port == m.port)
                 and (not i.profile or not m.profile or i.profile == m.profile)]
        if found:   # several stack files can hold the same instance (vision): the one that runs it
            # the stack that started it, else the reference app's when the container has the name its recipe gives
            # (status labels a row only with the stack that started it; a restore only needs the likeliest file)
            hint = mine[0].stack or ((recipe.get("stack_name") or "reference")
                                     if running._recipe_group(recipe, name) else None)
            st, inst = max(found, key=lambda f: _owns(f[0], f[1], name, hint, list(containers.values())))
            m.stack, m.instance = st.path, inst.name
        m.commands = {"stop": _shown([_tt(), "model", "stop", m.target]),
                      "restore": (f"{_prog()} serve --stack {Path(m.stack).stem}" if m.stack else _shown(_serve_argv(m)))}
        out.append(m)
    _check_stacks(out)
    return out


def _owns(st, inst, container: str, row_stack: str | None, containers: list) -> tuple[bool, bool, int]:
    """How surely stack `st` runs `container` as `inst`: its record says it started it; the status row names it (the
    reference app's groups); how many of its instances run."""
    from .. import stacks
    started = stacks.read_record(st).get("started", {}).get(inst.name, {}).get("container") == container
    running = sum(1 for i in st.instances for c in containers
                  if stacks.serves(c, i) and (i.chips is None or sorted(c.chips) == sorted(i.chips)))
    return started, row_stack == st.name, running


def _check_stacks(ms: list[Model]) -> None:
    """Before anything stops: each stack instance taken can be served again from here (its stack's tt-model has
    `deploy`, and the file renders: a locally built co-host needs its build in this TT-Robotics home)."""
    import tempfile

    from .. import stacks

    for path in sorted({m.stack for m in ms if m.stack}):
        names = [m.instance for m in ms if m.stack == path]
        try:
            stacks.require_deploy()
            st = stacks.load(path)
            with tempfile.TemporaryDirectory() as tmp:      # what `up` will render: a co-host only as the build that ran
                stacks.render(st, names, Path(tmp) / "check.yaml", images=_images([m for m in ms if m.stack == path]))
        except stacks.StackError as e:
            raise Failure(f"{', '.join(names)} could not be served again as it runs: {e}", detail=e.detail,
                          consequence="Nothing was stopped.",
                          actions=["Train on chips these models do not hold, or on the CPU (--backend cpu)",
                                   f"See who holds what: {_prog()} status"], code=1) from None


def _images(ms: list[Model]) -> dict[str, str]:
    """{instance: image that ran}: core's render() then serves a locally built co-host only from a build of that image
    (any home's), and refuses when none is on this box."""
    return {m.instance: m.image for m in ms if m.instance and m.image}


# ----------------------------------------------------------------------------------------------------- the record
def _path(run_id: str) -> Path:
    return record_dir() / f"{run_id}.json"


def _since(pid: int) -> str | None:
    from .. import chips as box
    return box._process(pid)["since"]


def write(rec: dict) -> None:
    p = _path(rec["run"])
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".part")
    tmp.write_text(json.dumps(rec, indent=1) + "\n")
    tmp.replace(p)


def new_record(run_id: str, chips: list[int], models: list[Model]) -> dict:
    """The restore record, written before anything stops."""
    rec = {"run": run_id, "pid": os.getpid(), "pid_since": _since(os.getpid()), "chips": sorted(chips),
           "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "state": "taking", "models": [asdict(m) for m in models]}
    write(rec)
    return rec


def models(rec: dict) -> list[Model]:
    return [Model(**m) for m in rec["models"]]


def _save(rec: dict, ms: list[Model]) -> None:
    rec["models"] = [asdict(m) for m in ms]
    write(rec)


def summary(rec: dict | None) -> list[dict] | None:
    """What TrainRun.taken says of the models a run took."""
    if not rec:
        return None
    return [{"name": m["name"], "chips": m["chips"], "port": m["port"], "state": m["state"], "error": m["error"]}
            for m in rec["models"]]


# ------------------------------------------------------------------------------------------------------- stopping
def stop(rec: dict, ui: Ui) -> None:
    """Stop each model of the record with `tt model stop` (once), then wait until their chips read free. On a refusal
    or a failure, raise a Failure: the caller serves again what was stopped."""
    from .. import chips as box

    ms = models(rec)
    for m in ms:
        if m.state != "running":
            continue
        argv = [_tt(), "model", "stop", m.target]
        t0 = time.monotonic()
        proc = subprocess.run(argv, capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)
        if proc.returncode != 0:
            said = [ln.strip() for ln in (proc.stdout + "\n" + proc.stderr).splitlines() if ln.strip()]
            m.error = said[-1] if said else f"exited {proc.returncode}"
            _save(rec, ms)
            raise Failure(f"tt did not stop {m.name}", detail=f"{_shown(argv)} exited {proc.returncode}: {m.error}",
                          consequence="The run did not start; what was stopped for it is served again.",
                          actions=[f"See who holds what: {_prog()} status"], code=1)
        m.state = "stopped"
        _save(rec, ms)
        ui.row("✓", f"Stopped {m.name}", "success", time.monotonic() - t0, f"{m.where()} · {m.commands['stop']}")
    freed = sorted({c for m in ms for c in m.chips})
    deadline = time.monotonic() + STOP_WAIT_S
    while True:
        held = {c: h for c, h in box.holders(include_claims=False).items() if c in freed and h is not None}
        if not held:
            break
        if time.monotonic() > deadline:
            raise Failure(f"Chip{'s' if len(held) > 1 else ''} {', '.join(map(str, sorted(held)))} still held after "
                          f"{STOP_WAIT_S} s", detail="\n".join(f"chip {c}: {h.describe()}" for c, h in sorted(held.items())),
                          consequence="The run did not start; what was stopped for it is served again.", code=1)
        time.sleep(1)
    rec["state"] = "taken"
    write(rec)


# ------------------------------------------------------------------------------------------------------ restoring
def _running_again(m: Model) -> str | None:
    """The container that serves this model on its chips now, if one does (it was served again by other means)."""
    from ... import board
    from .. import running
    try:
        served = {s.get("container"): s for s in running.tt_ps()}
        live = [c for c in board.Box().containers() if c.running]
    except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired, board.DockerUnavailable):
        return None
    for c in live:
        s = served.get(c.name)
        if s and sorted(c.chips) == m.chips and (s.get("name") == m.name or c.name == m.container):
            return c.name
    return None


def _log(rec: dict) -> Path:
    return _path(rec["run"]).with_suffix(".log")


def _serve(m: Model, log: Path) -> str | None:
    """Serve one model again with `tt serve` (it returns once the endpoint answers). None, or what went wrong."""
    argv = _serve_argv(m)
    with log.open("a") as f:
        f.write(f"\n$ {_shown(argv)}  # {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n")
        f.flush()
        try:
            code = subprocess.run(argv, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                  timeout=SERVE_TIMEOUT_S, check=False).returncode
        except subprocess.TimeoutExpired:
            return f"tt serve did not return in {SERVE_TIMEOUT_S // 60} min"
    if code == 0:
        return None
    lines = [ln.strip() for ln in log.read_text(errors="replace").splitlines() if ln.strip()]
    return f"tt serve exited {code}" + (f": {lines[-1]}" if lines else "")


def _stack_up(path: str, ms: list[Model], log: Path) -> dict[str, str | None]:
    """Serve these instances of one stack again (one `tt-model deploy up` for them, the others keep running).
    instance -> None, or what went wrong."""
    from .. import stacks
    try:
        st = stacks.load(path)
    except stacks.StackError as e:
        return {m.instance: f"{e}" for m in ms}
    names = {m.instance for m in ms}
    sub = stacks.Stack(name=st.name, path=st.path, instances=[i for i in st.instances if i.name in names],
                       description=st.description)
    try:
        with log.open("a") as f:
            stacks.up(sub, keep_going=True, on_line=lambda ln: (f.write(ln + "\n"), f.flush()), images=_images(ms))
        return {m.instance: None for m in ms}
    except stacks.StackError as e:
        try:
            after = {s.name: s.state for s in stacks.plan(sub)}
        except stacks.StackError:
            after = {}
        why = f"{e}" + (f": {e.detail}" if e.detail else "")
        return {m.instance: None if after.get(m.instance) == "running" else why for m in ms}


def restore(rec: dict, ui: Ui, *, skip: dict[str, str] | None = None) -> bool:
    """Serve again every model of the record that was stopped; mark each restored or failed. True when all are back.
    `skip`: container -> why a model cannot be served now (its chip is held by something else); it stays failed."""
    ms = models(rec)
    skip = skip or {}
    for m in ms:
        if m.container in skip:
            m.state, m.error = "failed", skip[m.container]
            ui.row("✗", f"{m.name} not served again yet", "error", None, f"{m.where()} · {skip[m.container]}")
    # a run killed between `tt model stop` and writing the record leaves a model marked running that is gone
    todo = [m for m in ms if m.container not in skip and
            (m.state in ("stopped", "failed") or (m.state == "running" and not _running_again(m)))]
    rec["state"] = "restoring"
    _save(rec, ms)
    log = _log(rec)
    log.parent.mkdir(parents=True, exist_ok=True)
    by_stack: dict[str, list[Model]] = {}
    for m in todo:
        again = _running_again(m)
        if again:
            m.state, m.error = "restored", None
            ui.row("○", f"{m.name} is running again", "muted", None, f"{m.where()} · {again}")
            continue
        if m.stack:
            by_stack.setdefault(m.stack, []).append(m)
            continue
        t0 = time.monotonic()
        ui.note(f"serving {m.name} again on {m.where()}: {m.commands['restore']}")
        from .. import serving
        before = serving.running_container(m.target, m.container)
        err = _serve(m, log)
        m.state, m.error = ("failed", err) if err else ("restored", None)
        c = serving.running_container(m.target, m.container)
        if c is not None and (before is None or c.started_at != before.started_at):
            serving.note_served(c, m.target)   # TT-Robotics started it, also when tt failed and left it running
        _save(rec, ms)
        ui.row("✓" if not err else "✗", f"Served {m.name} again" if not err else f"{m.name} was not served again",
               "success" if not err else "error", time.monotonic() - t0, m.where())
    for path, group in by_stack.items():
        t0 = time.monotonic()
        label = ", ".join(m.instance or m.name for m in group)
        ui.note(f"serving {label} again: {group[0].commands['restore']} (these instances only)")
        errs = _stack_up(path, group, log)
        for m in group:
            err = errs.get(m.instance)
            m.state, m.error = ("failed", err) if err else ("restored", None)
            ui.row("✓" if not err else "✗", f"Served {m.instance} again" if not err else f"{m.instance} was not served again",
                   "success" if not err else "error", time.monotonic() - t0, m.where())
        _save(rec, ms)
    ok = all(m.state in ("restored", "running") for m in ms)
    rec["state"] = "restored" if ok else "failed"
    rec["restored_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _save(rec, ms)
    return ok


def failure(rec: dict) -> Failure:
    """The card for models that did not come back."""
    bad = [m for m in models(rec) if m.state not in ("restored", "running")]
    return Failure(f"{', '.join(m.name for m in bad)} {'was' if len(bad) == 1 else 'were'} not served again",
                   detail="\n".join(f"{m.name} ({m.where()}): {m.error or m.state}" for m in bad),
                   consequence=f"The restore record stays: {tilde(_path(rec['run']))}",
                   actions=[f"Try again: {_prog()} train --restore", f"Read what tt said: less {tilde(_log(rec))}"],
                   log_path=str(_log(rec)), code=1)


# ------------------------------------------------------------------------------------------------- train --restore
def pending() -> list[dict]:
    """Restore records whose models are not all back, oldest first."""
    out = []
    root = record_dir()
    for f in sorted(root.glob("*.json")) if root.is_dir() else []:
        with contextlib.suppress(OSError, ValueError):
            rec = json.loads(f.read_text())
            if rec.get("state") != "restored":
                out.append(rec)
    return out


def taker_alive(rec: dict) -> bool:
    """Whether the run that took the chips still has them: its process (pid and start time) runs, and it has not yet
    tried to serve the models again (a record it left `failed` is for `train --restore`)."""
    from . import _alive
    pid = rec.get("pid")
    return (rec.get("state") in ("taking", "taken", "restoring") and bool(pid) and _alive(pid)
            and (rec.get("pid_since") is None or _since(pid) == rec.get("pid_since")))


def restore_pending(ui: Ui) -> list[dict]:
    """`train --restore`: serve again what killed runs took. A run that still runs is left to give its models back
    itself. Returns the records it worked on."""
    from .. import chips as box

    done = []
    for rec in pending():
        if taker_alive(rec):
            ui.note(f"{rec['run']}: still running (pid {rec['pid']}); it serves its models again when it ends")
            continue
        ui.say(f"Run {rec['run']} took chip{'s' if len(rec['chips']) > 1 else ''} {', '.join(map(str, rec['chips']))} "
               f"at {rec['at']} and " + ("could not serve every model again" if rec.get("state") == "failed" else
                                         "ended before it served its models again"))
        # Serve again what can come back now; a model whose chip something else holds (it may have opened the chip
        # the moment the run let go) waits, named, for the next `train --restore`.
        held = box.holders(include_claims=False)
        ms = models(rec)
        skip: dict[str, str] = {}
        for m in ms:
            if m.state in ("restored", "running"):
                continue
            again = _running_again(m)
            busy = {c: held[c] for c in m.chips if held.get(c) is not None and held[c].name != again}
            if busy:
                skip[m.container] = "; ".join(f"chip {c} is held by {h.describe()}" for c, h in sorted(busy.items()))
        chips = sorted({c for m in ms if m.state not in ("restored", "running") and m.container not in skip for c in m.chips})
        claim = None
        if chips:
            try:
                claim = box.claim(chips, f"tt-robotics train --restore ({rec['run']})",
                                  allow=frozenset(c for m in ms if _running_again(m) for c in m.chips))
            except box.ChipBusy as e:      # another TT-Robotics run took one meanwhile
                raise Failure(f"Chip{'s' if len(e.busy) > 1 else ''} {', '.join(map(str, sorted(e.busy)))} "
                              f"{'are' if len(e.busy) > 1 else 'is'} in use", detail=str(e),
                              consequence=f"Nothing was served; the restore record stays: {tilde(_path(rec['run']))}",
                              actions=[f"See who holds what: {_prog()} status", f"Then: {_prog()} train --restore"],
                              code=1) from None
        try:
            restore(rec, ui, skip=skip)
        finally:
            if claim is not None:
                claim.release()
        done.append(rec)
    return done
