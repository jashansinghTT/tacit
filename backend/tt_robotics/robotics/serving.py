# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Serving one model: `tt robotics serve MODEL` is `tt serve MODEL` with the same flags (v3 D6, DEVSTACK-676).

tt does the work and the talking: its checklist, its confirmation for an unverified community bundle, its ready
card. TT-Robotics adds only what tt cannot know: the device config for a catalog model (v3 D17: tt would otherwise
probe the chips with tt-smi; a bundle id never probes, and there `--device` only draws a warning), and the next
steps for a robot policy.
"""
from __future__ import annotations

import contextlib
import threading
from collections.abc import Iterator

from . import catalog, tools

#: `tt serve`'s flags that TT-Robotics names in its own help, in the order they are passed on.
FLAGS = ("device_id", "port", "profile", "yes", "dry_run", "detach", "offline", "json")


def is_bundle(model: str) -> bool:
    """A tt-model bundle id (`namespace/name`) or a local package's manifest: tt serves it through tt-model."""
    return "/" in model or model.endswith(".json")


def serve_argv(model: str, *, device_id: int | None = None, port: int | None = None, profile: str | None = None,
               yes: bool = False, dry_run: bool = False, detach: bool = False, offline: bool = False, json: bool = False,
               extra: list[str] | tuple[str, ...] = ()) -> list[str]:
    """The `tt serve` command for these flags, spelled as tt takes them (`device_id` is tt-model's `--device-id`,
    which tt passes through for a bundle). `extra` goes last, unchanged."""
    argv = [tools.tt(), "serve", model]
    if device_id is not None:
        argv += ["--device-id", str(device_id)]
    if port is not None:
        argv += ["--port", str(port)]
    if profile:
        argv += ["--profile", profile]
    argv += [flag for flag, on in (("--yes", yes), ("--dry-run", dry_run), ("--detach", detach), ("--offline", offline),
                                   ("--json", json)) if on]
    extra = list(extra)
    if not is_bundle(model) and "--device" not in extra:
        device = catalog.device_config()
        if device:
            argv += ["--device", device]
    return argv + extra


SERVED_KEEP = 50   # records of `serve` kept per home (a stale one matches nothing: it names a container start time)
NOTE_EVERY_S = 2.0   # while `tt serve` runs, how often to look for the container it starts
_NOTE_LOCK = threading.Lock()


def _served_file():
    from .. import config
    return config.RUN_DIR / "served.json"


def served_here() -> set[tuple[str, str]]:
    """(container, docker's start time) of every model this home's `serve` started: `status` says TT-Robotics started
    them, and `stop` stops them without asking."""
    import json as _json
    try:
        doc = _json.loads(_served_file().read_text())
    except (OSError, ValueError):
        return set()
    return {(name, r.get("since") or "") for name, r in doc.items() if isinstance(r, dict)} if isinstance(doc, dict) else set()


def note_served(container, model: str) -> None:
    """Record that this home's `serve` started `container` (a board.Container) for `model`."""
    with _NOTE_LOCK:     # a serve notes its container while tt runs (noting_serve) and again when it returns
        _note_served(container, model)


def _note_served(container, model: str) -> None:
    import json as _json
    import time
    p = _served_file()
    try:
        doc = _json.loads(p.read_text())
        doc = doc if isinstance(doc, dict) else {}
    except (OSError, ValueError):
        doc = {}
    doc[container.name] = {"since": container.started_at, "model": model, "at": time.time()}
    doc = dict(sorted(doc.items(), key=lambda kv: (kv[1] or {}).get("at", 0) if isinstance(kv[1], dict) else 0)[-SERVED_KEEP:])
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".part")
        tmp.write_text(_json.dumps(doc, indent=1))
        tmp.replace(p)
    except OSError:
        pass   # a read-only home: the model serves; stop just asks before stopping it


@contextlib.contextmanager
def noting_serve(model: str, before) -> Iterator[None]:
    """While `tt serve MODEL` runs: record the container it starts (one docker did not show as `before`) as this home's
    as soon as docker shows it, so `status` and `stop` in another shell say TT-Robotics started it while it boots, not
    only once tt returns. It said "started_by": "tt" for the whole boot of TT-Robotics' own serve, and `stop` would
    have asked as for someone else's model (robotics e2e run, e2e-new-5 c). The serve notes it again when tt returns."""
    done = threading.Event()

    def watch() -> None:
        while not done.wait(NOTE_EVERY_S):
            try:
                c = running_container(model)
            except Exception:  # noqa: BLE001 - docker unreadable for a moment: look again, never end the serve
                c = None
            if c is not None and (before is None or c.started_at != before.started_at):
                note_served(c, model)
                return

    t = threading.Thread(target=watch, name="tt-robotics-note-serve", daemon=True)
    t.start()
    try:
        yield
    finally:
        done.set()
        t.join(timeout=NOTE_EVERY_S + 30)   # a docker call in flight finishes (docker inspect's own timeout is 20 s)


def role_of(model: str) -> str | None:
    """`policy`, `perception` or None for a bundle (`catalog.roles`: the same with or without a catalog copy)."""
    return catalog.roles().get(model)


def running_container(model: str, container: str | None = None):
    """The running tt-model container serving `model` (by name when tt named it, else by its repo label), or None.
    Read from docker's container list (never from the chips, v3 D17)."""
    from .. import board
    try:
        live = [c for c in board.Box().containers() if c.running]
    except board.DockerUnavailable:
        return None
    return next((c for c in live if container and c.name == container), None) or \
        next((c for c in live if c.labels.get("org.tenstorrent.tt-model.repo") == model), None)


# ------------------------------------------------------------------------------------------------ preflight
#: tt-model's port when none is given ("default: 20000, walking up 20001, 20002, ... past busy ports; the manifest's
#: port is not used"); the preflight walks the same way, at most PORT_WALK ports.
DEFAULT_PORT = 20000
PORT_WALK = 200
_PLANS: dict[tuple, dict] = {}   # tt's plan per (model, profile, extra): what a bundle needs does not change while we run


def parse_chips(device_id) -> list[int] | None:
    """`3`, `"3"` or `"0,1"` (tt-model's --device-id) as a list of chips; None when nothing was asked for."""
    if device_id is None or device_id == "":
        return None
    try:
        return [int(x) for x in str(device_id).split(",") if x.strip() != ""]
    except ValueError:
        raise ValueError(f"--device-id takes chip numbers (3, or 0,1), not {device_id!r}") from None


def plan(model: str, *, profile: str | None = None, offline: bool = False, extra: tuple = ()) -> dict:
    """What tt says the model needs (`tt serve MODEL --dry-run --json`: the bundle's `device_count`, its co-host
    `members`), cached for this process; {} when tt cannot say (then one chip and one port are assumed, and tt reports
    its own error when the serve runs)."""
    import json as _json
    import subprocess
    fake = _seam()
    if fake is not None:
        return fake.get("plan") or {}
    key = (model, profile, offline, tuple(extra))
    if key not in _PLANS:
        argv = serve_argv(model, profile=profile, offline=offline, dry_run=True, json=True, extra=extra)
        try:
            p = subprocess.run(argv, capture_output=True, text=True, timeout=120, check=False)
            doc = _json.loads(p.stdout) if p.returncode == 0 and p.stdout.strip().startswith("{") else {}
        except (OSError, subprocess.TimeoutExpired, ValueError):
            doc = {}
        _PLANS[key] = doc if isinstance(doc, dict) else {}
    return _PLANS[key]


def _chip_holders() -> tuple[list[int], dict]:
    """This box's chips and who holds each (train's `chips.holders`: driver and docker, never opening a chip, v3 D17),
    leaving out this process's own claims and the telemetry readers."""
    from . import chips
    ids = chips.chip_ids()
    try:
        found = chips.holders()
    except (OSError, ValueError, RuntimeError):
        found = {}
    import os
    return ids, {c: h for c, h in found.items()
                 if h is not None and h.kind != "unknown" and not (h.kind == "claim" and h.pid == os.getpid())}


def held_chips() -> dict:
    """chip -> Holder of every held chip, exactly as the preflight reads them (`status` counts free chips the same
    way, so a chip a training run holds is not called free)."""
    return _Box().chips()[1]


def _listener(port: int) -> tuple[int, str] | None:
    """The pid and command line of this user's process listening on `port` (from /proc/net/tcp*), else None."""
    from pathlib import Path
    inodes = set()
    for f in ("/proc/net/tcp", "/proc/net/tcp6"):
        try:
            lines = Path(f).read_text().splitlines()[1:]
        except OSError:
            continue
        for ln in lines:
            parts = ln.split()
            if len(parts) > 9 and parts[3] == "0A" and int(parts[1].rsplit(":", 1)[1], 16) == port:
                inodes.add(parts[9])
    if not inodes:
        return None
    from .. import board
    for p in board.Box().processes():
        try:
            fds = list(Path(f"/proc/{p['pid']}/fd").iterdir())
        except OSError:
            continue
        for fd in fds:
            try:
                target = fd.readlink().as_posix()
            except OSError:
                continue
            if target.startswith("socket:[") and target[8:-1] in inodes:
                return p["pid"], p["cmd"]
    return None


#: How long the preflight waits for the Hugging Face Hub to say whether a bundle exists.
HUB_TIMEOUT_S = 5.0


def _hf_token() -> str | None:
    """The token tt-model would send: HF_TOKEN (tt passes its own), else huggingface_hub's token file."""
    import os
    from pathlib import Path
    if os.environ.get("HF_TOKEN"):
        return os.environ["HF_TOKEN"]
    path = Path(os.environ.get("HF_TOKEN_PATH") or Path(os.environ.get("HF_HOME") or Path.home() / ".cache" / "huggingface") / "token")
    try:
        return path.read_text().strip() or None
    except OSError:
        return None


def on_hub(model: str) -> bool | None:
    """Whether the Hugging Face Hub has the repository `model` for this user: True, False (it answers 401 or 404, as
    tt-model would be told: "Invalid username or password"), or None when it cannot tell (offline, no answer)."""
    import os
    if os.environ.get("HF_HUB_OFFLINE", "").strip().lower() in ("1", "true", "yes", "on"):
        return None
    import httpx
    token = _hf_token()
    base = (os.environ.get("HF_ENDPOINT") or "https://huggingface.co").rstrip("/")
    try:
        r = httpx.get(f"{base}/api/models/{model}", headers={"Authorization": f"Bearer {token}"} if token else {},
                      timeout=HUB_TIMEOUT_S)
    except httpx.HTTPError:
        return None
    return True if r.status_code == 200 else False if r.status_code in (401, 404) else None


def _seam() -> dict | None:
    """Tests that run the CLI in a subprocess (a serve job) name a fake box here: {"ids", "held": {chip: {kind, name,
    model, pid}}, "open_ports", "plan", "catalog": [ids], "hub": {id: true|false}}. Never set outside the test
    suite."""
    import json as _json
    import os
    path = os.environ.get("TT_ROBOTICS_PREFLIGHT_BOX")
    if not path:
        return None
    from pathlib import Path
    return _json.loads(Path(path).read_text())


class _Box:
    """What the preflight reads, in one place so tests replace it: chips and holders, running models, containers,
    open ports, listening processes."""

    def __init__(self):
        self.fake = _seam()

    def chips(self):
        if self.fake is not None:
            from .chips import Holder
            return self.fake.get("ids", [0, 1, 2, 3]), {int(c): Holder(int(c), h["kind"], h["name"], h.get("pid"), model=h.get("model"))
                                                        for c, h in (self.fake.get("held") or {}).items()}
        return _chip_holders()

    def rows(self):
        if self.fake is not None:
            return []
        from . import running
        try:
            return running.running(probe=False)
        except (OSError, RuntimeError, ValueError):
            return []

    def containers(self):
        if self.fake is not None:
            return []
        from .. import board
        try:
            return [c for c in board.Box().containers() if c.running]
        except board.DockerUnavailable:
            return []

    def port_open(self, port: int) -> bool:
        if self.fake is not None:
            return port in (self.fake.get("open_ports") or [])
        from .. import board
        return board.Box().port_open("127.0.0.1", port)

    def listener(self, port: int):
        return None if self.fake is not None else _listener(port)

    def catalog_ids(self, model: str) -> set[str] | None:
        """The ids tt's catalog lists for this box (None: it cannot be read)."""
        if self.fake is not None:
            return set(self.fake["catalog"]) if self.fake.get("catalog") is not None else None
        return catalog.ids(model)

    def on_hub(self, model: str) -> bool | None:
        if self.fake is not None:
            return (self.fake.get("hub") or {}).get(model)
        return on_hub(model)


def _choose(free: list[int], need: int) -> list[int] | None:
    """tt-model's rule (`container.pick_free_devices`): the lowest free chip, or for a multi-chip bundle a whole board
    (`need` chips from a multiple of `need`, all free); None when there is no such set."""
    if need == 1:
        return free[:1] or None
    have = set(free)
    return next(([b + i for i in range(need)] for b in sorted(have) if b % need == 0 and all(b + i in have for i in range(need))), None)


def _stop_command(name: str) -> str:
    from .. import commands
    return commands.render_robotics("stop", name)["command"]


def _model_holder(container: str, model: str | None, rows) -> dict:
    """A tt-model container as a holder: named as `status` names it, with the `stop` that frees it (a co-host member's
    container stops with its group)."""
    row = next((r for r in rows if r.container == container), None)
    if row is not None:
        name = row.group or row.name
        return {"name": name, "model": row.bundle or row.model, "container": container, "kind": "model", "stop": _stop_command(name)}
    return {"name": model or container, "model": model, "container": container, "kind": "model",
            "stop": _stop_command(model or container)}


def _chip_holder(chip: int, h, rows) -> dict:
    if h.kind == "model":
        return {"chip": chip, "port": None, **_model_holder(h.name, h.model, rows)}
    return {"chip": chip, "port": None, "name": h.name, "model": h.model, "container": h.name if h.kind == "container" else None,
            "kind": h.kind, "pid": h.pid, "stop": None}


def _port_holder(port: int, box, rows, containers) -> dict:
    for c in containers:
        if port in c.ports:
            if c.labels.get("org.tenstorrent.tt-model") or c.name.startswith("tt-model-"):
                return {"chip": (c.chips or [None])[0], "port": port, **_model_holder(c.name, c.labels.get("org.tenstorrent.tt-model"), rows)}
            return {"chip": None, "port": port, "name": c.name, "model": None, "container": c.name, "kind": "container", "stop": None}
    found = box.listener(port)
    if found:
        return {"chip": None, "port": port, "name": found[1][:120] or f"pid {found[0]}", "model": None, "container": None,
                "kind": "process", "pid": found[0], "stop": None}
    return {"chip": None, "port": port, "name": f"something answers on port {port}", "model": None, "container": None,
            "kind": "unknown", "stop": None}


def _port_of(endpoint: str) -> int | None:
    from urllib.parse import urlsplit
    try:
        return urlsplit(endpoint).port
    except ValueError:
        return None


def _who(h: dict) -> str:
    what = {"model": f"{h['model']}" if h.get("model") else "a model container", "claim": f"a TT-Robotics run, pid {h.get('pid')}",
            "container": "a container tt did not start", "process": f"pid {h.get('pid')}", "unknown": "cannot tell"}[h["kind"]]
    return f"{h['name']} ({what})"


def _where(h: dict) -> str:
    """`chip 3`, `port 20000` or `chip 3 and port 20000`: what a holder holds."""
    return " and ".join([*([f"chip {h['chip']}"] if h.get("chip") is not None else []),
                         *([f"port {h['port']}"] if h.get("port") is not None else [])])


def _free_actions(holders: list[dict]) -> list[dict]:
    """Each holder's freeing command (`failures.action`: label, kind, command), or a note for what TT-Robotics must not
    stop."""
    from ..failures import action
    out = []
    for h in holders:
        where = _where(h)
        out.append(action(f"Free {where}", "command", h["stop"]) if h["stop"] else
                   action(f"{where}: {_who(h)} is not TT-Robotics' to stop; free it where it was started", "note"))
    return out


def _cmd_action(label: str, command: str) -> dict:
    from ..failures import action
    return action(label, "command", command)


def _profile_of(container: str, containers) -> str | None:
    """The profile a tt-model container serves, from its label (None when it has none)."""
    c = next((c for c in containers if c.name == container), None)
    return (c.labels.get("org.tenstorrent.tt-model.profile") if c is not None else None) or None


def already_serving(model: str, rows, containers, *, profile: str | None = None, extra=()) -> list | None:
    """The status rows of the container that already serves `model` (its members, for a co-host), or None. tt-model
    would refuse a second serve of the same bundle and profile ("already running. Stop it first"), so the preflight
    says it before it picks a chip (tt-cli#176). A serve with `--name` starts another instance and is not this."""
    if "--name" in extra or any(str(a).startswith("--name=") for a in extra) or model.endswith(".json"):
        return None
    mine = [r for r in rows if (r.bundle or r.model).lower() == model.lower()]
    if not mine:
        return None
    container = mine[0].container
    if profile:
        theirs = _profile_of(container, containers)
        if theirs is not None and theirs != profile:
            return None
        if theirs is None and not (container.endswith(f"-{profile}") or f"-{profile}." in container):
            return None
    return [r for r in mine if r.container == container]


def unknown_model(model: str, box, *, offline: bool = False) -> dict | None:
    """Why `model` names nothing tt can serve, checked before a chip is picked (Nate #12: a mistyped bundle got a
    green preflight, then "Invalid username or password" from the Hub): `{cause, detail, near}`, or None when it is
    known or it cannot be told. A bundle id is known when tt's catalog lists it for this box or the Hub has it; a tt
    catalog name is left to tt, which refuses an unknown one at once with its own suggestions."""
    import difflib
    from pathlib import Path
    if model.endswith(".json"):
        if Path(model).expanduser().is_file():
            return None
        return {"cause": f"No package manifest at {model}", "detail": "A local package is served from its "
                "tt_kernel_manifest.json; there is no file at that path.", "near": []}
    if "/" not in model:
        return None
    ids = box.catalog_ids(model)
    known = {i.lower(): i for i in ids or ()}
    if model.lower() in known:
        return None
    hub = None if offline else box.on_hub(model)
    if hub:
        return None
    near = [known[n] for n in difflib.get_close_matches(model.lower(), list(known), n=3, cutoff=0.75)]
    if hub is None and not near:
        return None
    said = []
    if ids is not None:
        device = catalog.device_config()
        said.append(f"not in tt's catalog for this box{f' ({device})' if device else ''}")
    if hub is False:
        said.append("the Hugging Face Hub has no repository by that name" + (" that your token can read" if _hf_token() else ""))
    elif hub is None:
        said.append("the Hugging Face Hub was not asked" + (" (--offline)" if offline else " (no answer)"))
    detail = ", and ".join(said)
    detail = detail[:1].upper() + detail[1:] + "."
    if near:
        detail += f" Did you mean {' or '.join(near)}?"
    return {"cause": f"No bundle named {model}", "detail": detail, "near": near}


def preflight(model: str, *, device_id=None, port: int | None = None, profile: str | None = None, offline: bool = False,
              extra: tuple | list = (), box=None) -> dict:
    """Before `tt serve` starts anything (v3 D39): the chip(s) and port it would use, checked against what holds them.

    First what tt serve would refuse whatever the chips (tt-cli#176, Nate #12): a bundle that already serves
    (`already_serving`, with `serving`: its name, chips, endpoint and container; the CLI reports it and exits 0) and a
    name nothing has (`no_such_model`, with the closest ids tt lists). A requested chip or port that is taken is
    refused (`chip_taken`, `port_taken`) with the holder and the command that frees it; with nothing requested, the
    first free chip(s) and the first free port from 20000 are picked (as tt-model would) and named; with not enough
    free chips, every holder is listed with its stop command (`no_free_chip`).
    Reads only what never opens a chip (v3 D17). The document is what `serve --dry-run --json`, the job's result, POST
    /serve's 409 and GET /serve/preflight carry (CONTRACT 3)."""
    from .. import commands
    box = box or _Box()
    want_chips = parse_chips(device_id)
    p = plan(model, profile=profile, offline=offline, extra=tuple(extra)).get("bundle") or {}
    need = max(1, int(p.get("device_count") or 1))
    block = max(1, len(p.get("members") or []))           # a co-host publishes one port per member, from its base port
    ids, held = box.chips()
    rows = box.rows()
    containers = box.containers()
    cmd = commands.render_robotics("serve", model, device_id=device_id, port=port, profile=profile)["command"]
    doc = {"model": model, "ok": True, "picked": False, "chips": want_chips, "port": port, "need": {"chips": need, "ports": block},
           "summary": "", "holders": [], "reason": None, "error": None, "adds": [], "command": cmd,
           "known_issue": catalog.known_issue(model),   # it never becomes ready on this box so far (tacit#6): said, not refused
           "serving": None}                              # reason already_serving: where it serves

    def serve_cmd(**opts) -> str:
        return commands.render_robotics("serve", model, **opts, profile=profile)["command"]

    def refuse(reason: str, cause: str, detail: str, holders: list[dict], more: list[dict] = ()) -> dict:
        doc.update(ok=False, reason=reason, holders=holders, summary=cause,
                   error={"cause": cause, "detail": detail, "consequence": "Nothing was started.",
                          "actions": [*_free_actions(holders), *more]})
        return doc

    # what would fail in tt serve whatever the chips (tt-cli#176, Nate #12): it already serves; no such bundle
    same = already_serving(model, rows, containers, profile=profile, extra=extra)
    if same:
        first = same[0]
        name = first.group or first.name
        where = f"chip{'s' if len(first.chips) > 1 else ''} {','.join(map(str, first.chips))}" if first.chips else "this box"
        endpoint = first.endpoint if len(same) == 1 else ", ".join(r.endpoint for r in same)
        doc.update(chips=first.chips or None, port=_port_of(first.endpoint),
                   serving={"name": name, "model": model, "chips": first.chips, "endpoint": endpoint,
                            "container": first.container, "members": [r.name for r in same] if first.group else []})
        stop = _stop_command(name)
        return refuse("already_serving", f"{name} is already serving on {where}",
                      f"Its endpoint: {endpoint} ({first.container}). A second serve of the same bundle would not start.",
                      [], [_cmd_action("See it", commands.render_robotics("status")["command"]),
                           _cmd_action("Stop it first to serve it again", stop)])
    unknown = unknown_model(model, box, offline=offline)
    if unknown:
        return refuse("no_such_model", unknown["cause"], unknown["detail"], [],
                      [*(_cmd_action(f"Serve {'that' if len(unknown['near']) == 1 else 'this'} one",
                                     commands.render_robotics("serve", n, device_id=device_id, port=port, profile=profile)["command"])
                         for n in unknown["near"]),
                       _cmd_action("See what this box can serve", commands.render_robotics("list")["command"])])

    # a requested port is checked with the chips, so a refusal names every holder and never suggests a taken port
    # again (qa, 19:45Z: --device-id 0 --port 20000 named only chip 0's holder and suggested --port 20000)
    port_busy = [q for q in range(port, port + block) if box.port_open(q)] if port is not None else []
    port_h = _port_holder(port_busy[0], box, rows, containers) if port_busy else None
    keep_port = None if port_busy else port
    pick = "Or let serve pick a free chip" + (" and port" if port_busy else "")

    def with_port(holders: list[dict]) -> list[dict]:
        """The port's holder too: on the chip holder's entry when it is the same container, else its own entry."""
        if port_h is None:
            return holders
        same = next((h for h in holders if h.get("container") and h["container"] == port_h.get("container")), None)
        if same is not None:
            same["port"] = port_h["port"]
            return holders
        return [*holders, port_h]

    # the chips
    if want_chips is not None:
        taken = with_port([_chip_holder(c, held[c], rows) for c in want_chips if c in held])
        unknown = [c for c in want_chips if ids and c not in ids]
        if unknown:
            holders = with_port([])
            return refuse("no_such_chip", f"There is no chip {', '.join(map(str, unknown))} on this box",
                          f"This box has chips {', '.join(map(str, ids))}"
                          + "".join(f"; {_where(h)}: {_who(h)}" for h in holders) + ".",
                          holders, [_cmd_action(pick.replace("Or let", "Let"), serve_cmd(port=keep_port))])
        chip_held = [t for t in taken if t.get("chip") is not None and t["chip"] in want_chips]
        if chip_held:
            h = chip_held[0]
            if h.get("port") is not None:
                cause = f"Chip {h['chip']} and port {h['port']} are held by {h['name']}"
            elif port_h is not None:
                cause = f"Chip {h['chip']} is held by {h['name']}, port {port_h['port']} by {port_h['name']}"
            else:
                cause = f"Chip {h['chip']} is held by {h['name']}"
            return refuse("chip_taken", cause,
                          "; ".join(f"{_where(t)}: {_who(t)}" for t in taken) + ".", taken,
                          [_cmd_action(pick, serve_cmd(port=keep_port))])
        chips = want_chips
    else:
        free = [c for c in ids if c not in held]
        chips = _choose(free, need)
        if chips is None:
            holders = with_port([_chip_holder(c, held[c], rows) for c in ids if c in held])
            return refuse("no_free_chip", f"No free chip for {model}" if need == 1 else f"Not {need} free chips for {model}",
                          f"It needs {need} chip{'s' if need > 1 else ''}; " + (
                              "; ".join(f"{_where(h)}: {_who(h)}" for h in holders) or "this box has none") + ".",
                          holders, [_cmd_action("See what runs", commands.render_robotics("status")["command"])])
        doc["picked"] = True
        # tt-model picks the same way but sees only containers; when a process outside docker (or a TT-Robotics run's
        # claim) holds the chip it would take, the pick is passed on so tt serve does not land on a held chip
        if _choose([c for c in ids if c not in held or held[c].kind not in ("model", "container")], need) != chips:
            doc["adds"] = ["--device-id", ",".join(map(str, chips))]
    doc["chips"] = chips

    # the port (a block of `block` ports from it, for a co-host)
    if port is not None:
        busy = port_busy
        if busy:
            h = port_h
            nxt = next((q for q in range(port + 1, port + PORT_WALK) if not any(box.port_open(x) for x in range(q, q + block))), None)
            more = [_cmd_action("Or use a free port", serve_cmd(device_id=device_id, port=nxt))] if nxt else []
            more.append(_cmd_action("Or let serve pick one", serve_cmd(device_id=device_id)))
            return refuse("port_taken", f"Port {busy[0]} is in use by {h['name']}", f"port {busy[0]}: {_who(h)}.",
                          [h], more)
        chosen = port
    else:
        chosen = next((q for q in range(DEFAULT_PORT, DEFAULT_PORT + PORT_WALK)
                       if not any(box.port_open(x) for x in range(q, q + block))), None)
        if chosen is None:
            return refuse("port_taken", f"No free port from {DEFAULT_PORT} to {DEFAULT_PORT + PORT_WALK - 1}",
                          "Every port tt-model would walk to answers already.", [])
        doc["picked"] = True
    doc["port"] = chosen
    chip_txt = f"chip{'s' if len(chips) > 1 else ''} {','.join(map(str, chips))}"
    if doc["adds"]:
        doc["summary"] = (f"tt serves it on {chip_txt} (the first free one: a process outside docker holds the one tt-model "
                          f"would take, so {' '.join(doc['adds'])} is passed), port {chosen}"
                          + (" (as asked)" if port is not None else " (the first free one)"))
    elif want_chips is None and port is None:
        doc["summary"] = f"tt serves it on {chip_txt}, port {chosen} (picked: the first free chip and port)"
    elif want_chips is not None and port is not None:
        doc["summary"] = f"tt serves it on {chip_txt}, port {chosen} (as asked)"
    else:
        doc["summary"] = (f"tt serves it on {chip_txt} ({'as asked' if want_chips is not None else 'the first free one'}), "
                          f"port {chosen} ({'as asked' if port is not None else 'the first free one'})")
    return doc
