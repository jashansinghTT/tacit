# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Everything that still answers to this project's old name, Tacit.

The project was renamed to TT-Robotics on 2026-12-04 (DECISIONS 43). This is the only module that keeps the old
name, because four things outside this repository could not change in the same step:

1. The `TACIT_*` environment variables: tt-cli sets `TACIT_HOME`, `TACIT_FRONTEND` and `TACIT_TT_MODEL` for every
   run, and the demo that is already running was started with `TACIT_ALLOWED_HOSTS` and friends.
   `adopt_env()` copies each one to its `TT_ROBOTICS_*` name unless that is already set.
2. The `tacit` command: tt-cli runs `tacit status --json`, `tacit up --recipe ...` and `tacit down`
   (tt-cli PRs #140 and #141, `[tools.tacit]`). `tacit_main` is the console script behind it.
3. State that older versions wrote: the state directory `~/.tacit` (not read since round 2 of v3, D38: named once a
   day with the command that moves it in, `tt-robotics home migrate`), the database `tacit.db`, the
   `started_by_tacit` flags in `run/state.json`, app and policy-server processes whose command line says `tacit`,
   and the `X-Tacit-User` request header.
4. `tacit status --json` consumers: tt-cli reads `started_by_tacit`, so the status keeps both spellings.
   Robot Lab policy files from before the rename say `tacit-bc-chunk-mlp/1` (`tt_robotics_sim.policy.FORMATS`).
5. The reference app's verbs were top-level until v3 (`up`, `down`, `skill`, `run`, ...); they are `demo up`, ...
   now (v3 D3). `add_aliases` keeps the old names for one release as hidden commands that say the new name once on
   stderr. Five old names are robotics verbs now (`TAKEN`); the `tacit` command still means the reference app's.

WHEN TO DELETE THIS FILE: when tt-cli runs `tt-robotics` instead of `tacit` and sets `TT_ROBOTICS_*` (its
`tt tacit` and `tt launch tacit` become `tt robotics ...`), no box keeps state in `~/.tacit`, and the release after
v3 has shipped. Then remove this file, the `tacit = ...` line under `[project.scripts]` in pyproject.toml, and the
call sites: `grep -rn "_legacy" backend sim pyproject.toml`. Nothing else in the repository needs to change.
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

OLD_PREFIX = "TACIT_"
NEW_PREFIX = "TT_ROBOTICS_"
#: Substrings that mark a process older versions started (the app, the policy server).
PROCESS_MARKERS = ("tacit",)

_adopted: list[str] = []
_told = False


def _machine_readable(argv: list[str]) -> bool:
    """`--json` and `--version` output is parsed by tt-cli: no notice there, whatever stream it would use."""
    return any(a in ("--json", "--version", "-V") for a in argv)


def _invoked_as_tacit() -> bool:
    return os.path.basename(sys.argv[0] or "") in ("tacit", "tacit.exe")


def notice(message: str, argv: list[str] | None = None) -> None:
    """One line on stderr, once per process; never for machine-readable output or when silenced."""
    global _told
    if _told or os.environ.get("TT_ROBOTICS_NO_LEGACY_NOTICE") or _machine_readable(argv if argv is not None else sys.argv[1:]):
        return
    _told = True
    print(message, file=sys.stderr, flush=True)


def adopt_env(environ=None) -> list[str]:
    """Copy `TACIT_X` to `TT_ROBOTICS_X` when the new name is not set; say so once. Returns the old names adopted.

    Children inherit the copied names, so they find nothing to adopt and stay quiet."""
    env = os.environ if environ is None else environ
    adopted = []
    for key in list(env):
        if key.startswith(OLD_PREFIX):
            new = NEW_PREFIX + key[len(OLD_PREFIX):]
            if new not in env:
                env[new] = env[key]
                adopted.append(key)
    if adopted:
        _adopted.extend(adopted)
        if not _invoked_as_tacit():          # the alias says it in its own line
            notice(f"tt-robotics: {', '.join(sorted(adopted))} {'is' if len(adopted) == 1 else 'are'} deprecated, "
                   f"use {', '.join(NEW_PREFIX + k[len(OLD_PREFIX):] for k in sorted(adopted))} (read for now)")
    return adopted


def tacit_main() -> None:
    """The deprecated `tacit` console script: the same command line as `tt-robotics`, except that the five verbs
    the robotics group took over (`TAKEN`) keep their old meaning, the reference app's (old tt-cli builds run
    `tacit status --json` and read the reference app's status)."""
    line = "tt-robotics: `tacit` is deprecated, run `tt-robotics` instead"
    if _adopted:
        line += f" (and use {NEW_PREFIX}* for {', '.join(sorted(_adopted))})"
    notice(line)
    from .cli import app
    argv = sys.argv[1:]
    if argv[:1] and argv[0] in TAKEN:
        argv = ["demo", *argv]
    app(args=argv, prog_name="tt-robotics")


# --------------------------------------------------------------------------- the old top-level verbs (v3 D3)
#: The reference app's verbs that were top-level before v3 and live under `demo` now: hidden aliases for one release.
OLD_VERBS = ("up", "down", "open", "setup", "recipes", "vision", "skill", "lesson", "audit", "run", "jobs", "cancel",
             "task", "eval", "export", "deploy")
#: Old top-level names that are robotics verbs now (`tt-robotics status` is every model's status, not the app's).
TAKEN = ("serve", "status", "dataset", "train", "sim")


def _name(info) -> str:
    """A Typer command's or group's name as Typer derives it."""
    return info.name or info.callback.__name__.lower().replace("_", "-")


def add_aliases(app, demo_app) -> list[str]:
    """Register each OLD_VERBS command and group of `demo_app` on `app` too, hidden, unless `app` already has that
    name. Returns the names added."""
    import copy
    taken = {_name(i) for i in app.registered_commands} | {i.name for i in app.registered_groups}
    added = []
    for infos, target in ((demo_app.registered_commands, app.registered_commands),
                          (demo_app.registered_groups, app.registered_groups)):
        for info in infos:
            name = _name(info) if infos is demo_app.registered_commands else info.name
            if name in OLD_VERBS and name not in taken:
                alias = copy.copy(info)
                alias.name, alias.hidden = name, True
                target.append(alias)
                added.append(name)
    return added


def alias_notice(name: str, args: list[str], prog: str) -> None:
    """The one stderr line an old top-level verb prints (`notice`: none with --json)."""
    notice(f"{prog}: `{name}` is now `{prog} demo {name}`; the old name works until the next release", args)


# ------------------------------------------------------------------------------------- state written before
_old_home: Path | None = None   # set when default_home() found an old ~/.tacit beside the home; home_notice() says so


def default_home() -> Path:
    """The state directory of an installed (non-checkout) run: `~/.tt-robotics`, always (v3 D38: one home, never a
    guess). An old `~/.tacit` is not read; `tt-robotics home migrate` moves it in (cli/home.py). Says nothing itself:
    it runs when the config is imported, for every command, and only commands that read the state say so
    (`home_notice`)."""
    global _old_home
    new, old = Path.home() / ".tt-robotics", Path.home() / ".tacit"
    _old_home = old if old.is_dir() else None
    return new


HOME_NOTICE_EVERY_S = 24 * 3600


def home_notice() -> None:
    """From a command that reads the state directory (`demo …`, `status`, `stop`, `logs`, `ui`): one line saying an old
    `~/.tacit` is here, is not read, and the command that moves it in (none with --json; never from --help, --version
    or `list`, which read no state). At most once a day (qa F6: every command said it on a box that keeps ~/.tacit),
    named as the person typed the command. After `home migrate` there is no ~/.tacit, so nothing is said."""
    if _old_home is None or not _old_home.is_dir():
        return
    mark = Path.home() / ".cache" / "tt-robotics" / "old-home-notice"
    try:
        if time.time() - mark.stat().st_mtime < HOME_NOTICE_EVERY_S:
            return
    except OSError:
        pass
    from .cli.common import prog
    from .cli.ui import tilde
    before = _told
    new = _old_home.with_name(".tt-robotics")
    notice(f"{prog()}: an old state directory {tilde(_old_home)} is here and is not read; `{prog()} home migrate` moves "
           f"it into {tilde(new)} (said once a day; TT_ROBOTICS_NO_LEGACY_NOTICE=1 silences it)")
    if _told and not before:
        try:
            mark.parent.mkdir(parents=True, exist_ok=True)
            mark.touch()
        except OSError:
            pass


def db_name(data: Path) -> str:
    """`tt_robotics.db`, or the old `tacit.db` when that is the one that exists."""
    if (data / "tacit.db").exists() and not (data / "tt_robotics.db").exists():
        return "tacit.db"
    return "tt_robotics.db"


def normalize_state(state: dict) -> dict:
    """`run/state.json` from an older version: `started_by_tacit` becomes `started_by_tt_robotics`."""
    for item in [*(state.get("groups") or {}).values(), state.get("app")]:
        if isinstance(item, dict) and "started_by_tacit" in item and "started_by_tt_robotics" not in item:
            item["started_by_tt_robotics"] = item["started_by_tacit"]
    return state


def with_status_aliases(status: dict) -> dict:
    """`status --json` as tt-cli reads it: every `started_by_tt_robotics` also as `started_by_tacit`."""
    for item in [*(status.get("groups") or []), status.get("app")]:
        if isinstance(item, dict) and "started_by_tt_robotics" in item:
            item.setdefault("started_by_tacit", item["started_by_tt_robotics"])
    return status


def is_old_process(cmdline: str) -> bool:
    """Whether a command line belongs to a process an older version started."""
    return any(m in cmdline for m in PROCESS_MARKERS)


# ------------------------------------------------------------------------------------------- the old header
class LegacyUserHeader:
    """ASGI middleware: a request that sends `X-Tacit-User` and not `X-TT-Robotics-User` is read as the latter."""

    OLD, NEW = b"x-tacit-user", b"x-tt-robotics-user"

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] in ("http", "websocket"):
            headers = list(scope.get("headers") or [])
            names = {k.lower() for k, _ in headers}
            if self.OLD in names and self.NEW not in names:
                value = next(v for k, v in headers if k.lower() == self.OLD)
                scope = {**scope, "headers": [*headers, (self.NEW, value)]}
        await self.app(scope, receive, send)
