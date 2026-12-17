# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Stacks: several models from one tt-model deployment file (DEVSTACK-674 here, v3 D6, D7, CONTRACT 4).

A stack file is tt-model's deployment YAML, unchanged (`deployment:` and `instances: [{name, model, profile, chips,
port, args}]`); `stacks/` ships the reference app's (`reference.yaml`) and an example (`policy-perception.yaml`).
tt-model's `deploy up` starts every instance and waits for all, rolling back what it started when one fails
(`--keep-going` keeps the rest); it never reuses a running instance, whose chips simply count as taken. So `up`
here first reads what runs (docker's containers, by tt-model labels; nothing opens a chip, v3 D17):

- an instance whose model already runs on its chips is **reused**,
- one whose chips something else holds is **refused**, by that holder's name, before anything starts,
- the others are started with one `tt-model deploy up` on a file holding only them,

and records what it started in `$TT_ROBOTICS_HOME/run/stacks/<name>.json`, so `down` stops that and nothing else.
`tt-robotics/cohost-vision` names the reference stack's local co-host: tt-model is handed the manifest that
`demo vision build` wrote.
"""
from __future__ import annotations

import contextlib
import fcntl
import json
import os
import subprocess
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml

from .. import config

KNOWN_KEYS = frozenset({"name", "model", "profile", "chips", "port", "args"})
LOCAL_VISION = "tt-robotics/cohost-vision"   # built here by `demo vision build`


class StackError(RuntimeError):
    """A stack file that cannot run as written, or a stack that cannot come up; `name` is the instance, if one."""

    def __init__(self, message: str, *, instance: str | None = None, detail: str = "", log: str | None = None,
                 code: int = 1):
        super().__init__(message)
        self.instance, self.detail, self.log, self.code = instance, detail, log, code


@dataclass
class Instance:
    name: str
    model: str
    profile: str | None = None
    chips: list[int] | None = None
    port: int | None = None
    args: list[str] = field(default_factory=list)


@dataclass
class Stack:
    name: str
    path: str
    instances: list[Instance]
    description: str = ""


@dataclass
class InstanceState:
    name: str
    model: str
    chips: list[int] | None
    port: int | None
    state: str                     # running | absent | blocked
    container: str | None = None   # what runs it (or holds its chips)
    why: str = ""
    started_by_stack: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------------------------------------- files
def builtin_names() -> list[str]:
    """The stacks TT-Robotics ships, as `--stack` takes them (`policy-perception`, `reference`): their files live in
    the installed package, so a path such as `stacks/reference.yaml` exists only in a checkout (tacit#8)."""
    return sorted(f.stem for f in config.STACKS_DIR.glob("*.yaml"))


def typed(names: list[str] | None = None) -> str:
    """The built-in stacks the way they are typed: `--stack policy-perception, --stack reference`."""
    return ", ".join(f"--stack {n}" for n in (builtin_names() if names is None else names))


def find(name_or_path: str) -> Path:
    """A stack file by path, or a built-in stack by name (`reference`, `policy-perception`)."""
    p = Path(name_or_path).expanduser()
    if p.is_file():
        return p
    for cand in (config.STACKS_DIR / name_or_path, config.STACKS_DIR / f"{name_or_path}.yaml"):
        if cand.is_file():
            return cand
    raise StackError(f"No stack file {name_or_path}", detail=f"Not a file, and not a built-in stack ({typed()}).", code=2)


def _description(text: str) -> str:
    first = next((ln for ln in text.splitlines() if ln.startswith("#")), "")
    return first.lstrip("# ").strip()


def load(name_or_path: str) -> Stack:
    """Read a stack file with tt-model's own rules (a mapping with a non-empty `instances` list, `name` and `model`
    on each, no unknown keys, `chips` a list of ids or `auto`, `port` a number or `auto`, unique names)."""
    path = find(name_or_path)
    text = path.read_text()
    try:
        raw = yaml.safe_load(text) or {}
    except yaml.YAMLError as e:
        raise StackError(f"{path} is not YAML", detail=str(e).splitlines()[0], code=2) from None
    if not isinstance(raw, dict) or not isinstance(raw.get("instances"), list) or not raw["instances"]:
        raise StackError(f"{path}: expected a mapping with a non-empty `instances:` list", code=2)
    out = []
    for i, item in enumerate(raw["instances"]):
        if not isinstance(item, dict) or not item.get("name") or not item.get("model"):
            raise StackError(f"{path}: instance {i + 1} needs `name` and `model`", code=2)
        unknown = set(item) - KNOWN_KEYS
        if unknown:
            raise StackError(f"{path}: instance {item['name']}: unknown key(s) {', '.join(sorted(unknown))}",
                             detail="tt-model refuses keys it does not know.", code=2)
        chips, port = item.get("chips", "auto"), item.get("port", "auto")
        if chips != "auto" and not (isinstance(chips, list) and all(isinstance(c, int) for c in chips)):
            raise StackError(f"{path}: instance {item['name']}: `chips` is `auto` or a list of chip ids", code=2)
        if port != "auto" and not isinstance(port, int):
            raise StackError(f"{path}: instance {item['name']}: `port` is `auto` or a number", code=2)
        out.append(Instance(name=str(item["name"]), model=str(item["model"]), profile=item.get("profile"),
                            chips=None if chips == "auto" else chips, port=None if port == "auto" else port,
                            args=[str(a) for a in item.get("args") or []]))
    names = [i.name for i in out]
    if len(set(names)) != len(names):
        raise StackError(f"{path}: an instance name is used twice", code=2)
    return Stack(name=str(raw.get("deployment") or path.stem), path=str(path), instances=out,
                 description=_description(text))


def is_local(model: str) -> bool:
    """A package built on this box (the vision co-host, or a manifest path): the author's own build, which tt never
    asks about."""
    return model == LOCAL_VISION or model.endswith(".json")


def unverified(stack: Stack, names: list[str] | None = None) -> list[Instance]:
    """The instances (of `names`, default every one) whose bundle tt's catalog does not mark verified: `tt serve` asks
    before it serves one, and a stack serves through `tt-model deploy up`, which does not, so the CLI and the API ask
    for them once (Nate #11). When tt's catalog cannot be read, every bundle counts (tt fails closed too)."""
    from . import catalog
    candidates = [i for i in stack.instances if (names is None or i.name in names) and not is_local(i.model)]
    if not candidates:
        return []     # nothing to look up: tt is not asked
    verified = catalog.verified_ids()
    return [i for i in candidates if verified is None or i.model.lower() not in verified]


def all_stacks() -> list[Stack]:
    out = []
    for f in sorted(config.STACKS_DIR.glob("*.yaml")):
        try:
            out.append(load(str(f)))
        except StackError:
            continue
    return out


VISION_NAME = "cohost-vision"   # the local co-host's package name: its containers' org.tenstorrent.tt-model label


def last_vision_build() -> Path:
    """Where `demo vision build` notes this user's latest co-host build, whichever home built it: a restore from
    another home takes that one, not an older build that happens to sit in ~/.tacit."""
    return Path.home() / ".cache" / "tt-robotics" / "cohost-vision.json"


def note_vision_build(manifest: Path, image: str | None) -> None:
    """Note a co-host build this user made or served: the latest at the top level (`manifest`, `image`, `home`,
    `at`), and every one by image under `builds`, so a restore from any home finds the build of the image that ran."""
    p = last_vision_build()
    home = manifest.parents[2] if manifest.parent.parent.name == "build" else config.HOME   # <home>/build/cohost-vision/
    entry = {"manifest": str(manifest), "image": image, "home": str(home),
             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    builds = _manifest(p).get("builds") or {}
    if image:
        builds[image] = {k: entry[k] for k in ("manifest", "home", "at")}
    with contextlib.suppress(OSError):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({**entry, "builds": builds}, indent=1))


def vision_manifests() -> list[Path]:
    """Where `demo vision build` may have written the co-host's manifest: this home's build/, the latest build
    noted by any home (`last_vision_build`), every other noted build (a home such as the demo home that is not one of
    the defaults), then the other TT-Robotics homes' (~/.tt-robotics, ~/.tacit; newest first). Only those that
    exist, each once."""
    here = config.BUILD_DIR / "cohost-vision" / "tt_kernel_manifest.json"
    note = _manifest(last_vision_build())
    latest = Path(note.get("manifest") or "/nonexistent")
    noted = [Path(b["manifest"]) for b in sorted((note.get("builds") or {}).values(), key=lambda b: b.get("at", ""),
                                                 reverse=True) if b.get("manifest")]
    others = [h / "build" / "cohost-vision" / "tt_kernel_manifest.json" for h in (Path.home() / ".tt-robotics", Path.home() / ".tacit")]
    others = sorted((p for p in others if p.is_file()), key=lambda p: p.stat().st_mtime, reverse=True)
    out: list[Path] = []
    for p in [here, latest, *noted, *others]:
        if p.is_file() and p not in out:
            out.append(p)
    return out


def vision_source(stack: Stack, names: list[str], images: dict[str, str] | None = None) -> str | None:
    """A note when a bring-up of these instances serves the co-host from another home's build (which home, which
    image); None when it is this home's or the stack has no local co-host among them."""
    if not any(i.model == LOCAL_VISION and i.name in names for i in stack.instances):
        return None
    wanted = next(((images or {}).get(i.name) for i in stack.instances if i.model == LOCAL_VISION and i.name in names), None)
    m = vision_manifest(image=wanted, exact=True) if wanted else local_manifest(LOCAL_VISION)
    if m is None or m == config.BUILD_DIR / "cohost-vision" / "tt_kernel_manifest.json":
        return None
    return f"vision: this home has no co-host build; using {m} (image {manifest_image(m) or '?'})"


def _manifest(p: Path) -> dict:
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return {}


def manifest_image(p: Path) -> str | None:
    """The image a built package's manifest serves (`tt-model/cohost-vision:<id>`)."""
    return ((_manifest(p).get("container") or {}).get("image") or {}).get("tag")


def vision_manifest(name: str | None = None, image: str | None = None, *, exact: bool = False) -> Path | None:
    """The co-host's manifest from this home or another one, taken only when its package name is `name` (a running
    container's label; the co-host's by default). One that built `image` (the running container's) comes first, so a
    stop or a restore names the package that runs; with `exact`, only that one (None when no home has that build:
    train's restore refuses rather than serve another image)."""
    found = [p for p in vision_manifests() if _manifest(p).get("name") == (name or VISION_NAME)]
    if image:
        same = next((p for p in found if manifest_image(p) == image), None)
        if same is not None or exact:
            return same
    return found[0] if found else None


def local_manifest(model: str) -> Path | None:
    """The manifest of a local package: the co-host's (`tt-robotics/cohost-vision`, wherever it was built), or a
    manifest path given as the model."""
    if model != LOCAL_VISION:
        return Path(model) if model.endswith(".json") and Path(model).is_file() else None
    return vision_manifest()


def _manifest_name(model: str) -> str | None:
    """A local package's name (the `org.tenstorrent.tt-model` label its container carries)."""
    m = local_manifest(model)
    if m is not None:
        try:
            return json.loads(m.read_text()).get("name") or None
        except (OSError, ValueError):
            return None
    return model.rsplit("/", 1)[-1] if model == LOCAL_VISION else None


# ---------------------------------------------------------------------------------------------- state
def _record_file(stack: Stack) -> Path:
    return config.RUN_DIR / "stacks" / f"{stack.name}.json"


def read_record(stack: Stack) -> dict:
    try:
        return json.loads(_record_file(stack).read_text())
    except (OSError, ValueError):
        return {}


def _write_record(stack: Stack, rec: dict) -> None:
    p = _record_file(stack)
    p.parent.mkdir(parents=True, exist_ok=True)
    if not rec.get("started"):
        p.unlink(missing_ok=True)
        return
    tmp = p.with_suffix(".part")
    tmp.write_text(json.dumps(rec, indent=1))
    tmp.replace(p)


def serves(container, inst: Instance) -> bool:
    """Whether a running container serves this instance's model (its repo label, or a local package's name)."""
    labels = container.labels or {}
    if labels.get("org.tenstorrent.tt-model.repo") == inst.model:
        return True
    name = _manifest_name(inst.model)
    return bool(name) and labels.get("org.tenstorrent.tt-model") == name


def plan(stack: Stack, containers: list | None = None) -> list[InstanceState]:
    """What each instance is now: running (reused), absent (to start), or blocked (its chips are held)."""
    from .. import board
    if containers is None:
        try:
            containers = [c for c in board.Box().containers() if c.running]
        except board.DockerUnavailable as e:
            raise StackError("docker is not readable", detail=str(e), code=1) from None
    started = read_record(stack).get("started", {})
    out = []
    held = None
    for inst in stack.instances:
        same = next((c for c in containers if serves(c, inst) and (inst.chips is None or sorted(c.chips) == sorted(inst.chips))), None)
        if same is not None:
            rec = started.get(inst.name, {})
            port, why = inst.port, "already running"
            if inst.port and same.ports and inst.port not in same.ports:   # e.g. served by hand before, on another port
                port = min(same.ports)
                why = f"reused on port {port}, not {inst.port}"
            out.append(InstanceState(inst.name, inst.model, same.chips, port, "running", same.name,
                                     why, started_by_stack=rec.get("container") == same.name
                                     and rec.get("since") == same.started_at))
            continue
        holder = next((c for c in containers if inst.chips and set(c.chips) & set(inst.chips)), None)
        if holder is not None:
            what = holder.labels.get("org.tenstorrent.tt-model.repo") or holder.labels.get("org.tenstorrent.tt-model") or holder.image
            out.append(InstanceState(inst.name, inst.model, inst.chips, inst.port, "blocked", holder.name,
                                     f"chip {','.join(map(str, sorted(set(holder.chips) & set(inst.chips))))} is held by "
                                     f"{holder.name} ({what})"))
            continue
        # the same instance name on other chips: tt-model would give it that container's name and replace it
        twin = next((c for c in containers if c.name.endswith(f".{inst.name}") and serves(c, inst)), None)
        if twin is not None:
            out.append(InstanceState(inst.name, inst.model, inst.chips, inst.port, "blocked", twin.name,
                                     f"its container name {twin.name} is taken by {_owner(twin, inst, stack)} on chip "
                                     f"{','.join(map(str, twin.chips))}; starting it would replace that one"))
            continue
        if inst.chips:   # a chip held by what docker does not show: another run's claim, a process (not our own claim)
            if held is None:
                held = _chip_holders()
            h = next((held[c] for c in inst.chips if c in held), None)
            if h is not None:
                out.append(InstanceState(inst.name, inst.model, inst.chips, inst.port, "blocked", h.name,
                                         f"chip {h.chip} is held by {h.describe()}"))
                continue
        out.append(InstanceState(inst.name, inst.model, inst.chips, inst.port, "absent"))
    return out


def _owner(container, inst: Instance, stack: Stack) -> str:
    """Which other stack's instance a container is, for messages: "reference's vision" (the stack whose record
    started it, else every stack it could be)."""
    could: list[str] = []
    with contextlib.suppress(StackError):
        for st in all_stacks():
            if st.name != stack.name and any(i.name == inst.name and serves(container, i)
                                             and sorted(i.chips or []) == sorted(container.chips) for i in st.instances):
                if read_record(st).get("started", {}).get(inst.name, {}).get("container") == container.name:
                    return f"{st.name}'s {inst.name}"
                could.append(st.name)
    return f"{' or '.join(could)}'s {inst.name}" if could else f"another deployment's {inst.name}"


def _chip_holders() -> dict:
    """chip -> Holder for every held chip (train's `chips.holders`: driver pids, containers, TT-Robotics claims; the
    telemetry readers that keep every chip open are watchers there, not holders), leaving out this process's own
    claims (`train --take-chips` restores while it holds its chips) and "unknown" (a driver that lists no processes:
    docker's view above is what there is, as before)."""
    from . import chips
    try:
        found = chips.holders()
    except (OSError, ValueError, RuntimeError):
        return {}
    return {c: h for c, h in found.items()
            if h is not None and h.kind != "unknown" and not (h.kind == "claim" and h.pid == os.getpid())}


_lock_depth = 0   # this process already holds the bring-up lock (the CLI takes it before it shows the plan)


@contextlib.contextmanager
def bring_up_lock(label: str):
    """One stack bring-up at a time on this box (box-wide, like the chip claims): two at once can give two instances
    the same container name and replace each other. Raises StackError naming the other one. Re-entrant in a process."""
    global _lock_depth
    if _lock_depth:
        _lock_depth += 1
        try:
            yield
        finally:
            _lock_depth -= 1
        return
    from . import chips
    path = chips.LOCKS / "tt-robotics-stack-up.lock"
    f = path.open("a+")
    with contextlib.suppress(OSError):
        path.chmod(0o666)
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        f.seek(0)
        try:
            other = json.loads(f.read() or "{}")
        except ValueError:
            other = {}
        f.close()
        raise StackError(f"another stack is being brought up: {other.get('label', 'unknown')}"
                         + (f" (pid {other['pid']}, since {other.get('since', '?')})" if other.get("pid") else ""),
                         detail="Wait for it to finish, then run this again.", code=1) from None
    try:
        f.seek(0)
        f.truncate()
        f.write(json.dumps({"pid": os.getpid(), "label": label, "since": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}))
        f.flush()
        _lock_depth = 1
        yield
    finally:
        _lock_depth = 0
        with contextlib.suppress(OSError):
            f.seek(0)
            f.truncate()
        fcntl.flock(f, fcntl.LOCK_UN)
        f.close()


def render(stack: Stack, names: list[str], path: Path, images: dict[str, str] | None = None) -> Path:
    """A deployment file with only these instances, the local co-host's model replaced by its manifest path.
    `images` ({instance: image}, a restore of what ran): the co-host is served only from a build of that image."""
    rows = []
    for inst in stack.instances:
        if inst.name not in names:
            continue
        model = inst.model
        if model == LOCAL_VISION and (images or {}).get(inst.name):
            image = images[inst.name]
            m = vision_manifest(image=image, exact=True)
            if m is None:
                raise StackError(f"{inst.name}: no build of {image} (the image that ran) on this box", instance=inst.name,
                                 detail="Looked in " + ", ".join(str(x) for x in vision_manifests()) + ". Serving "
                                 "another build would bring back a different image.", code=1)
            model = str(m)
        elif model == LOCAL_VISION:
            m = local_manifest(model)
            if m is None:
                from ..cli.common import prog
                looked = [config.BUILD_DIR] + [Path.home() / h / "build" for h in (".tt-robotics", ".tacit")]
                raise StackError(f"{inst.name}: the vision co-host is not built on this box",
                                 instance=inst.name, detail="No cohost-vision/tt_kernel_manifest.json in "
                                 + ", ".join(str(x) for x in dict.fromkeys(looked))
                                 + f". Build it: {prog()} demo vision build (or run from the home that built it).",
                                 code=1)
            model = str(m)
        row = {"name": inst.name, "model": model}
        row.update({k: v for k, v in (("profile", inst.profile), ("chips", inst.chips), ("port", inst.port),
                                      ("args", inst.args or None)) if v is not None})
        rows.append(row)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# rendered by tt-robotics from {stack.path}\n"
                    + yaml.safe_dump({"deployment": stack.name, "instances": rows}, sort_keys=False))
    return path


# ---------------------------------------------------------------------------------------------- tt-model
def require_deploy() -> str:
    from . import tools
    tm = tools.tt_model()
    if tm is None:
        raise StackError("tt-model is not installed", detail="Stacks are served with tt-model's deploy.",
                         code=7)
    if not tools.has_deploy(tm):
        raise StackError(f"{tm} has no `deploy`", detail="Stacks need tt-model-manager d121c50 or newer (the one tt pins).",
                         code=7)
    return tm


def _deploy(tm: str, verb: str, file: Path, log: Path, *, keep_going: bool = False, print_only: bool = False,
            on_line=None) -> tuple[int, list[str]]:
    """Run `tt-model deploy VERB FILE`, its output into `log` (and each line to `on_line`); (exit code, lines).
    `print_only`: `deploy up --print`, tt-model's placement only; it starts nothing."""
    argv = [tm, "deploy", verb, str(file)] + (["--keep-going"] if keep_going and verb == "up" else [])
    if print_only:
        assert verb == "up", "only deploy up has --print"
        argv.append("--print")
    log.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    with log.open("a") as f:
        f.write(f"\n$ {' '.join(argv)}  # {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n")
        proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True)
        assert proc.stdout is not None
        for line in proc.stdout:
            f.write(line)
            lines.append(line.rstrip())
            if on_line and line.strip():
                on_line(line.rstrip())
        code = proc.wait()
    return code, lines


def _failed_instances(lines: list[str], names: list[str]) -> list[str]:
    """The instances tt-model says did not come up: its `✗ NAME: why` lines, `could not start NAME`, and the names
    before `did not come up` in its error."""
    said: set[str] = set()
    for ln in lines:
        t = ln.strip()
        if "did not come up" in t:
            said |= {n.strip() for n in t.split("did not come up")[0].rsplit(": ", 1)[-1].split(",")}
    text = "\n".join(lines)
    return [n for n in names if n in said or f"✗ {n}:" in text or f"could not start {n}:" in text]


def preview(stack: Stack, *, on_line=None, tt_model: str | None = None, images: dict[str, str] | None = None) -> dict:
    """What `up` would do, starting nothing: the plan, and tt-model's placement of the instances it would start
    (`deploy up --print`). Raises the StackError `up` would raise for a held chip. Writes no record."""
    states = plan(stack)
    blocked = [s for s in states if s.state == "blocked"]
    if blocked:
        b = blocked[0]
        raise StackError(f"{b.name}: {b.why}", instance=b.name, code=1,
                         detail="; ".join(f"Also {s.name}: {s.why}" for s in blocked[1:]))
    absent = [s.name for s in states if s.state == "absent"]
    out = {"stack": stack.name, "path": stack.path, "dry_run": True, "to_start": absent,
           "reused": [s.name for s in states if s.state == "running"], "instances": [s.to_dict() for s in states],
           "placement": []}
    if absent:
        tm = tt_model or require_deploy()
        file = render(stack, absent, config.RUN_DIR / "stacks" / f"{stack.name}.print.yaml", images)
        out["vision_manifest_note"] = vision_source(stack, absent, images)
        if out["vision_manifest_note"] and on_line:
            on_line(out["vision_manifest_note"])
        code, lines = _deploy(tm, "up", file, config.LOGS_DIR / f"stack-{stack.name}.log", print_only=True, on_line=on_line)
        if code != 0:
            raise StackError(f"tt-model cannot place {', '.join(absent)}", instance=absent[0], code=1,
                             detail=next((ln.strip() for ln in reversed(lines) if ln.strip()), f"exit {code}"))
        out["placement"] = lines
    return out


def up(stack: Stack, *, keep_going: bool = False, on_line=None, tt_model: str | None = None,
       images: dict[str, str] | None = None) -> dict:
    """Make the stack run: reuse what runs, refuse a held chip by name, start the rest with one `deploy up`.
    Returns `{stack, started, reused, failed, instances, log}`; raises StackError when it did not all come up."""
    with bring_up_lock(f"serve --stack {stack.name}"):
        return _up(stack, keep_going=keep_going, on_line=on_line, tt_model=tt_model, images=images)


def _up(stack: Stack, *, keep_going: bool, on_line, tt_model: str | None, images: dict[str, str] | None = None) -> dict:
    states = plan(stack)
    blocked = [s for s in states if s.state == "blocked"]
    if blocked:
        b = blocked[0]
        raise StackError(f"{b.name}: {b.why}", instance=b.name, code=1,
                         detail="; ".join(f"Also {s.name}: {s.why}" for s in blocked[1:]))
    absent = [s.name for s in states if s.state == "absent"]
    rec = read_record(stack)
    rec.setdefault("started", {})
    log = config.LOGS_DIR / f"stack-{stack.name}.log"
    out = {"stack": stack.name, "path": stack.path, "started": [], "reused": [s.name for s in states if s.state == "running"],
           "failed": [], "log": str(log)}
    if absent:
        tm = tt_model or require_deploy()
        file = render(stack, absent, config.RUN_DIR / "stacks" / f"{stack.name}.up.yaml", images)
        for row in yaml.safe_load(file.read_text())["instances"]:   # what it serves of the co-host is noted by image
            if str(row["model"]).endswith(".json"):
                note_vision_build(Path(row["model"]), manifest_image(Path(row["model"])))
        note = vision_source(stack, absent, images)
        if note and on_line:
            on_line(note)
        out["vision_manifest_note"] = note
        code, lines = _deploy(tm, "up", file, log, keep_going=keep_going, on_line=on_line)
        after = {s.name: s for s in plan(stack)}
        came = [n for n in absent if after[n].state == "running"]
        for n in came:
            from .. import board
            c = next((c for c in board.Box().containers() if c.name == after[n].container), None)
            rec["started"][n] = {"container": after[n].container, "since": c.started_at if c else "", "at": time.time()}
        _write_record(stack, rec)
        out["started"] = came
        out["failed"] = [n for n in absent if n not in came]
        if code != 0 or out["failed"]:
            # the instance tt-model says failed, not the ones its rollback stopped with it (still booting then)
            failed = _failed_instances(lines, absent) or out["failed"]
            why = next((ln.strip() for ln in reversed(lines) if "did not come up" in ln or "could not start" in ln
                        or ln.strip().startswith("✗")), lines[-1].strip() if lines else f"tt-model deploy up exited {code}")
            raise StackError(f"{', '.join(failed) or stack.name} did not come up", instance=(failed or [None])[0],
                             detail=why, log=str(log), code=1)
    out["instances"] = [s.to_dict() for s in plan(stack)]
    return out


def down(stack: Stack, *, on_line=None, tt_model: str | None = None) -> dict:
    """Stop what this stack started (and still runs), nothing else. `{stack, stopped, left_running, log}`."""
    states = plan(stack)
    mine = [s.name for s in states if s.state == "running" and s.started_by_stack]
    left = [s.name for s in states if s.state == "running" and not s.started_by_stack]
    log = config.LOGS_DIR / f"stack-{stack.name}.log"
    out = {"stack": stack.name, "path": stack.path, "stopped": [], "left_running": left, "log": str(log)}
    rec = read_record(stack)
    if mine:
        tm = tt_model or require_deploy()
        file = render(stack, mine, config.RUN_DIR / "stacks" / f"{stack.name}.down.yaml")
        code, lines = _deploy(tm, "down", file, log, on_line=on_line)
        after = {s.name: s for s in plan(stack)}
        out["stopped"] = [n for n in mine if after[n].state != "running"]
        for n in out["stopped"]:
            rec.get("started", {}).pop(n, None)
        _write_record(stack, rec)
        if code != 0 or len(out["stopped"]) != len(mine):
            raise StackError(f"{', '.join(n for n in mine if n not in out['stopped'])} did not stop",
                             detail=lines[-1].strip() if lines else f"tt-model deploy down exited {code}", log=str(log))
    else:
        for n in list(rec.get("started", {})):   # gone by other means: forget it
            rec["started"].pop(n, None)
        _write_record(stack, rec)
    return out
