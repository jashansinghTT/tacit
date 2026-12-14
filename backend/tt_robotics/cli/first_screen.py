# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt robotics` with no arguments: the first screen (v3 D40).

What runs on this box now (one line per model group), the web app's address, how to reach it from a laptop when this
shell came in over SSH, and three commands to try next. It reads what `status` reads, without the health probes (no
chip opened, no network, no 2 s timeouts), so it answers in well under a second; `tt robotics status` has the health.
`--help` is unchanged. `tt robotics --json` prints the same as one document, which GET /api/robotics/first returns
(v3 D43). The address lines are the ones `ui`, `demo up` and `demo open` end with (`tunnel_note`).
"""
from __future__ import annotations

import getpass
import json
import os
import shlex
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

LOOPBACK = ("127.0.0.1", "localhost", "::1")


def ssh_tunnel(url: str | None, env=None) -> str | None:
    """The `ssh -L` command that reaches an app on this box's loopback from the machine this shell came in from
    (`SSH_CONNECTION` = client address, client port, this box's address, its SSH port); None when the shell did not
    come in over SSH or the app does not listen on loopback."""
    env = os.environ if env is None else env
    conn = (env.get("SSH_CONNECTION") or "").split()
    if len(conn) != 4 or not url:
        return None
    u = urlsplit(url)
    try:
        port = u.port
    except ValueError:
        return None
    if u.hostname not in LOOPBACK or not port:
        return None
    user = env.get("USER") or env.get("LOGNAME") or _whoami()
    via = "" if conn[3] == "22" else f" -p {conn[3]}"
    return f"ssh -L {port}:127.0.0.1:{port}{via} {user}@{conn[2]}"


def _whoami() -> str:
    try:
        return getpass.getuser()
    except (KeyError, OSError):
        return "you"


def tunnel_note(url: str | None) -> str | None:
    """The line under an app's address when this shell came in over SSH."""
    line = ssh_tunnel(url)
    return f"From your laptop: {line}, then open {url}" if line else None


def sample_video() -> Path | None:
    """The first sample video `demo setup` fetched into this home (a video a newcomer can ingest as is), if any."""
    from .. import config
    try:
        items = json.loads((config.SAMPLES / "samples.json").read_text())
    except (OSError, ValueError):
        return None
    for item in items if isinstance(items, list) else []:
        name = os.path.basename(str(item.get("video") or "")) if isinstance(item, dict) else ""
        if name and (config.SAMPLES / name).is_file():
            return config.SAMPLES / name
    return None


def ingest_next() -> str:
    """`demo ingest` with the sample video, as the person types it: the reference app's first step."""
    from .client import demo
    p = sample_video()
    return demo(f"ingest {shlex.quote(str(p)) if p else 'VIDEO'}")


def _typed(rendered: dict, prog_name: str) -> dict:
    """A rendered `tt robotics …` command as `prog_name` (`tt robotics` or `tt-robotics`) types it."""
    argv = [*prog_name.split(), *rendered["argv"][2:]]
    return {**rendered, "command": shlex.join(argv), "argv": argv}


def groups(models: list[dict]) -> list[dict]:
    """One entry per model group (a co-host's members together), by chip."""
    out: dict[str, dict] = {}
    for m in models:
        key = m.get("group") or m["name"]
        g = out.setdefault(key, {"name": key, "models": [], "chips": list(m.get("chips") or []), "role": None,
                                 "stack": m.get("stack")})
        g["models"].append(m.get("model") or m["name"])
        if m.get("role") == "policy" or (m.get("role") and not g["role"]):
            g["role"] = m["role"]
    return sorted(out.values(), key=lambda g: (min(g["chips"]) if g["chips"] else 1 << 20, g["name"]))


def newcomer(models: list[dict]) -> bool:
    """Nothing of the person's own runs yet: nothing serves, or only the reference app's models (what `demo up`
    serves), so the commands to try are the ones that get a first model going (the web UI shows them only then)."""
    return all(m.get("stack") == "reference" for m in models)


def gather(prog_name: str | None = None) -> dict:
    """The first screen as data: `tt robotics --json`, and GET /api/robotics/first (v3 D43). Commands are written as
    `prog_name` (default: as this person runs it; the web UI's: `tt robotics`)."""
    from .. import __version__, _legacy, commands
    from ..robotics import running
    from .common import git_sha, prog
    from .run import status_dict
    p = prog_name or prog()
    error = None
    try:
        rows = running.running(probe=False)
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as e:
        rows, error = [], str(e) or type(e).__name__
    status = status_dict(rows)
    app = dict(status["app"])
    said = app.get("command") or f"{prog()} ui"   # status's: `ui`, or `ui --replace` for another home's app (D38)
    app["command"] = p + said[len(prog()):] if said.startswith(prog()) else said
    old = _legacy._old_home   # an old ~/.tacit beside an installed run's home, as `home_notice` reads it (v3 D44)
    video = sample_video()
    return {"version": __version__, "commit": git_sha(), "running": groups(status["models"]),
            "free_chips": status["free_chips"], "error": error, "app": app,
            "ssh": ssh_tunnel(app.get("url")) if app.get("running") else None,
            "try": [_typed(c, p) for c in commands.first_steps(status, str(video) if video else None)],
            "newcomer": newcomer(status["models"]) if error is None else True,
            "old_home": str(old) if old is not None and old.is_dir() else None,
            "commands": {"status": f"{p} status", "home": f"{p} home", "help": f"{p} --help"}}


def _tag(g: dict) -> str:
    if g["role"] == "policy":
        return "policy"
    return "reference app" if g["stack"] == "reference" else g["role"] or ""


def render(d: dict) -> None:
    """The first screen as text on stdout; lines never hard-wrap."""
    from rich.console import Console
    from rich.text import Text

    from .. import __version__
    from .. import stack as lifecycle
    from .ui import tilde
    con = Console(highlight=False, soft_wrap=True)

    def line(text: str = "", style: str = "", dim: str = "") -> None:
        t = Text(text, style=style)
        if dim:
            t.append(dim, style="dim")
        con.print(t)

    commit = f" ({d['commit']})" if d["commit"] else ""
    line(f"TT-Robotics {d['version']}", "bold", f"{commit} · robot policies on Tenstorrent")
    if d.get("old_home"):   # named only when one is here (v3 D44)
        line(f"An old home, {tilde(d['old_home'])}, is here and is not read: {d['commands']['home']} says how to "
             "move it in", "yellow")
    line()
    line("Running on this box", "bold")
    free = f"Free chips: {', '.join(map(str, d['free_chips'])) or 'none'}"
    if d["error"]:
        line(f"  Not read: {d['error']}", "yellow")
    elif not d["running"]:
        line(f"  Nothing yet. {free}")
    else:
        chips = [("chips " if len(g["chips"]) > 1 else "chip ") + (",".join(map(str, g["chips"])) or "-")
                 for g in d["running"]]
        what = [", ".join(g["models"]) for g in d["running"]]
        wc, wn, ww = (max(map(len, col)) for col in (chips, [g["name"] for g in d["running"]], what))
        for c, g, w in zip(chips, d["running"], what, strict=True):
            line(f"  {c:<{wc}}  {g['name']:<{wn}}  {w:<{ww}}  ", dim=_tag(g))
        line(f"  {free} · health and endpoints: {d['commands']['status']}")
    line()
    line("Web app", "bold")
    a = d["app"]
    if a.get("running"):   # an app of another home or version is named, so an old app is not mistaken (v3 D38)
        older = a.get("this_home", True) and a.get("version") and a["version"] != __version__
        line(f"  {a['url']}", dim=f"  (TT-Robotics {a['version']})" if older else "")
        if a.get("this_home") is False:
            line(f"  {lifecycle.not_this_home(a)}", "yellow")
        if d.get("ssh"):
            line(f"  From your laptop: {d['ssh']}, then open {a['url']}")
    else:
        line(f"  Not running. Start it: {a['command']}")
    line()
    line("Try", "bold")
    width = max(len(c["command"]) for c in d["try"])
    for c in d["try"]:
        line(f"  {c['command']:<{width}}  ", dim=c["why"])
    line()
    line(f"Every command: {d['commands']['help']}")


def show(json_out: bool = False) -> None:
    from .common import emit_json
    d = gather()   # an old home is a line of the screen itself, not home_notice's stderr line
    if json_out:
        emit_json(d)
    else:
        render(d)
