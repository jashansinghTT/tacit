# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt-robotics home` and `home migrate`: one state directory, never a guess (v3 D38).

An installed TT-Robotics keeps its state in `~/.tt-robotics` (or `TT_ROBOTICS_HOME`) and reads nothing else by default.
`home` says which directory that is, which TT-Robotics app answers on the app's ports, and whether an old `~/.tacit`
is still here. `home migrate` moves `~/.tacit` into the home: only when nothing runs from it, copying every file the
home does not already have and merging its database rows into the home's database, then renaming `~/.tacit` to
`~/.tacit-backup-<UTC time>`, which is the backup: nothing is deleted. `home migrate --from DIR` does the same for
another state directory (an old `TT_ROBOTICS_HOME`) and leaves DIR in place.
"""
from __future__ import annotations

import filecmp
import os
import shutil
import sqlite3
import time
from pathlib import Path

import typer

from .common import emit_json, prog
from .ui import Failure, Ui, tilde

PANEL = "Reference app"
LEGACY_NAME = ".tacit"
#: Not copied: what a running app keeps about itself, and caches (they are rebuilt). Databases are merged, not copied.
SKIP = ("run/app.json", "run/health.json", "run/cache/")
DB_NAMES = ("tt_robotics.db", "tacit.db")


def legacy_home() -> Path:
    return Path.home() / LEGACY_NAME


def _same(a: Path, b: Path) -> bool:
    return a.resolve() == b.resolve()


def _inside(a: Path, b: Path) -> bool:
    """Whether a is b or under it."""
    a, b = a.resolve(), b.resolve()
    return a == b or b in a.parents


# ----------------------------------------------------------------------------------------------- in use
def in_use(src: Path, box, *, move: bool) -> list[dict]:
    """What runs from `src`, each with the command that stops it: its app (by `run/app.json`, or any TT-Robotics app
    whose `/api/health` names it), a TT-Robotics process whose environment names it, and, when it is to be renamed
    (`move`), a container that serves a file under it (a co-host's manifest in its build directory)."""
    from .. import stack
    busy: list[dict] = []
    pids: set[int] = set()
    stop_app = f"TT_ROBOTICS_HOME={src} {prog()} demo down --keep-models"
    try:
        import json
        info = json.loads((src / "run" / "app.json").read_text())
    except (OSError, ValueError):
        info = {}
    pid = info.get("pid")
    if pid and box.alive(pid) and stack._is_ours(box.cmdline(pid)):
        busy.append({"what": f"its app (pid {pid}, {info.get('url', '?')})", "stop": stop_app})
        pids.add(pid)
    for a in stack.find_apps(box):
        if _same(Path(a["home"]), src) and a.get("pid") not in pids:
            busy.append({"what": f"its app (pid {a.get('pid') or '?'}, {a['url']})", "stop": stop_app})
            pids.add(a.get("pid"))
    mine = {os.getpid(), os.getppid()}
    for p in box.processes():
        if p["pid"] in mine or p["pid"] in pids or not p["home"] or not stack._is_ours(p["cmd"]):
            continue
        if _same(Path(p["home"]).expanduser(), src):
            busy.append({"what": f"pid {p['pid']}: {p['cmd'][:120]}", "stop": f"kill {p['pid']} (when it is done)"})
            pids.add(p["pid"])
    if move:
        from .. import board
        try:
            containers = box.containers()
        except board.DockerUnavailable as e:
            busy.append({"what": f"docker is not readable ({e}), so a model served from it cannot be ruled out",
                         "stop": "run this where docker works"})
            containers = []
        for c in containers:
            if c.running and any(str(v) == str(src) or str(v).startswith(f"{src}/") for v in c.labels.values()):
                busy.append({"what": f"container {c.name} serves {c.serves}", "stop": f"tt model stop {c.serves}"})
    return busy


# ----------------------------------------------------------------------------------------------- files
def _db(data: Path) -> Path | None:
    return next((data / n for n in DB_NAMES if (data / n).is_file()), None)


def _skipped(rel: str) -> bool:
    if any(rel == s or (s.endswith("/") and rel.startswith(s)) for s in SKIP):
        return True
    name = rel.rsplit("/", 1)[-1]
    return any(name == n or name.startswith(n + "-") for n in DB_NAMES)      # the database and its -wal/-shm/-journal


def copy_files(src: Path, dst: Path, data: Path, *, dry_run: bool) -> dict:
    """Every file of `src` that `dst` lacks, copied with its times (`src/data/…` goes to `data`, the home's data
    directory). A file `dst` already has is left as it is: skipped when identical, else listed as a conflict (the
    source keeps its copy)."""
    out = {"files": 0, "bytes": 0, "same": 0, "conflicts": []}
    for root, dirs, files in os.walk(src):
        dirs.sort()
        rel_dir = Path(root).relative_to(src).as_posix()
        if rel_dir != "." and not _skipped(rel_dir + "/") and not dry_run:     # empty directories come too
            (data / rel_dir[len("data/"):] if rel_dir.startswith("data/") else
             data if rel_dir == "data" else dst / rel_dir).mkdir(parents=True, exist_ok=True)
        for name in sorted(files):
            f = Path(root) / name
            rel = f.relative_to(src).as_posix()
            if _skipped(rel):
                continue
            to = data / rel[len("data/"):] if rel.startswith("data/") else dst / rel
            if to.exists() or to.is_symlink():
                if not f.is_symlink() and to.is_file() and filecmp.cmp(f, to, shallow=False):
                    out["same"] += 1
                else:
                    out["conflicts"].append(rel)
                continue
            out["files"] += 1
            out["bytes"] += f.lstat().st_size
            if not dry_run:
                to.parent.mkdir(parents=True, exist_ok=True)
                if f.is_symlink():
                    to.symlink_to(os.readlink(f))
                else:
                    shutil.copy2(f, to)
    return out


def merge_db(src_db: Path | None, data: Path, *, dry_run: bool) -> dict:
    """The source's database into the home's: copied as `tt_robotics.db` when the home has none (SQLite's backup, so a
    consistent copy), else each row whose primary key the home's table lacks is added (tables and columns both have;
    a table without a primary key is left out and named). Returns {"source", "copied"|"added": {table: rows},
    "left_out": [...]}."""
    if src_db is None:
        return {"source": None}
    dst_db = _db(data)
    if dst_db is None:
        if not dry_run:
            data.mkdir(parents=True, exist_ok=True)
            with sqlite3.connect(f"file:{src_db}?mode=ro", uri=True) as s, sqlite3.connect(data / "tt_robotics.db") as d:
                s.backup(d)
        return {"source": src_db.name, "copied": "tt_robotics.db"}
    con = sqlite3.connect(f"file:{dst_db}", uri=True, timeout=30)
    try:
        con.execute("ATTACH DATABASE ? AS src", (f"file:{src_db}?mode=ro",))
        tables = [r[0] for r in con.execute("SELECT name FROM src.sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        mine = {r[0] for r in con.execute("SELECT name FROM main.sqlite_master WHERE type='table'")}
        added, left = {}, []
        for t in tables:
            if t not in mine:
                left.append(t)
                continue
            scols = [(r[1], r[5]) for r in con.execute(f'PRAGMA src.table_info("{t}")')]
            dcols = {r[1]: r[5] for r in con.execute(f'PRAGMA main.table_info("{t}")')}
            cols = [c for c, _ in scols if c in dcols]
            pk = [c for c, k in sorted(dcols.items(), key=lambda kv: kv[1]) if k]
            if not pk or any(c not in cols for c in pk):
                left.append(t)
                continue
            q = ", ".join(f'"{c}"' for c in cols)
            match = " AND ".join(f'd."{c}" = s."{c}"' for c in pk)
            n = con.execute(f'SELECT count(*) FROM src."{t}" s WHERE NOT EXISTS (SELECT 1 FROM main."{t}" d WHERE {match})').fetchone()[0]
            if n and not dry_run:
                con.execute(f'INSERT INTO main."{t}" ({q}) SELECT {q} FROM src."{t}" s WHERE NOT EXISTS '
                            f'(SELECT 1 FROM main."{t}" d WHERE {match})')
            if n:
                added[t] = n
        if not dry_run:
            con.commit()
        return {"source": src_db.name, "target": dst_db.name, "added": added, "left_out": left}
    finally:
        con.close()


def migrate(src: Path, box, *, move: bool, dry_run: bool = False) -> dict:
    """Move (`move`: rename it to a backup afterwards) or copy `src` into this home. Refused with a Failure, before
    anything is written, when something runs from it."""
    from .. import config
    dst, data = config.HOME, config.DATA
    if not config.INSTALLED and not os.environ.get("TT_ROBOTICS_HOME"):
        raise Failure("This is a source checkout: its home is the repository", detail=f"The home here is {tilde(dst)}.",
                      consequence="Nothing was copied or moved.", code=2,
                      actions=[f"Name the home to move it into: TT_ROBOTICS_HOME=~/.tt-robotics {prog()} home migrate"
                               + ("" if move else f" --from {tilde(src)}")])
    if not src.is_dir():
        raise Failure(f"No state directory at {tilde(src)}", code=2)
    if _inside(dst, src) or _inside(src, dst):
        raise Failure(f"{tilde(src)} and the home {tilde(dst)} overlap", detail="One is inside the other.",
                      consequence="Nothing was copied or moved.", code=2)
    busy = in_use(src, box, move=move)
    if busy:
        raise Failure(f"{tilde(src)} is in use", detail="; ".join(b["what"] for b in busy),
                      consequence="Nothing was copied or moved.",
                      actions=[*dict.fromkeys(f"Stop it: {b['stop']}" for b in busy),
                               f"Then: {prog()} home migrate" + ("" if move else f" --from {tilde(src)}")])
    files = copy_files(src, dst, data, dry_run=dry_run)
    db = merge_db(_db(src / "data"), data, dry_run=dry_run)
    backup = None
    if move:
        backup = src.with_name(f"{src.name}-backup-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}")
        if not dry_run:
            src.rename(backup)
    return {"source": str(src), "target": str(dst), "moved": move, "backup": str(backup) if backup else None,
            "dry_run": dry_run, **files, "database": db}


# ----------------------------------------------------------------------------------------------- commands
def _size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return str(n)


def _db_line(db: dict, would: str) -> str | None:
    if not db.get("source"):
        return None
    if db.get("copied"):
        return f"database: {db['source']} {would}copied as {db['copied']}"
    added = ", ".join(f"{n} {t}" for t, n in db.get("added", {}).items()) or "nothing new"
    return f"database: {would}added from {db['source']} into {db['target']}: {added}" + (
        f" (left out: {', '.join(db['left_out'])})" if db.get("left_out") else "")


def print_result(ui: Ui, r: dict) -> None:
    would = "would be " if r["dry_run"] else ""
    ui.row("✓", f"nothing runs from {tilde(r['source'])}", "success")
    ui.row("✓", f"{r['files']} files ({_size(r['bytes'])}) {would}copied into {tilde(r['target'])}", "success",
           detail=f"{r['same']} already there" if r["same"] else "")
    if r["conflicts"]:
        ui.row("○", f"{len(r['conflicts'])} kept as the home has them (they differ; the source keeps its copy)", "muted",
               detail=", ".join(r["conflicts"][:5]) + (" …" if len(r["conflicts"]) > 5 else ""))
    line = _db_line(r["database"], would)
    if line:
        ui.row("✓", line, "success")
    if r["backup"]:
        ui.row("✓", f"{tilde(r['source'])} {'would be ' if r['dry_run'] else ''}kept as {tilde(r['backup'])}, the backup "
               "(nothing is deleted)", "success")
    else:
        ui.row("○", f"{tilde(r['source'])} left in place", "muted")
    if r["dry_run"]:
        ui.say(f"Dry run: nothing was written. Run it without --dry-run to {'move' if r['moved'] else 'copy'} it.")
    else:
        ui.say(f"The home is {tilde(r['target'])}.")


def register(app: typer.Typer) -> None:
    home_app = typer.Typer(help="Where TT-Robotics keeps its state (skills, jobs, records), and moving an old one in.")

    @home_app.callback(invoke_without_command=True)
    def _home(ctx: typer.Context,
              json_out: bool = typer.Option(False, "--json", help="Print it as JSON on stdout.")) -> None:
        """The state directory in use, the TT-Robotics app that answers, and an old ~/.tacit if one is here."""
        if ctx.invoked_subcommand:
            return
        from .. import board, config, stack
        apps = stack.find_apps(board.Box())
        old = legacy_home() if legacy_home().is_dir() and not _same(legacy_home(), config.HOME) else None
        if json_out:
            emit_json({"home": str(config.HOME), "data": str(config.DATA), "legacy": str(old) if old else None,
                       "apps": apps})
            return
        ui = Ui()
        typer.echo(f" home      {tilde(config.HOME)}" + ("" if config.DATA == config.HOME / "data" else f" (data {tilde(config.DATA)})"))
        for a in apps or [None]:
            typer.echo(" app       " + ("none answering" if a is None else
                                        f"{a['url']} · {a.get('version') or '?'} · " + ("this home" if a["this_home"] else f"home {tilde(a['home'])}")))
        if old:
            typer.echo(f" old home  {tilde(old)}: not read; `{prog()} home migrate` moves it into {tilde(config.HOME)}")
        if any(not a["this_home"] for a in apps):
            ui.note(f"Replace another home's app with this home's: {stack.replace_hint()}")

    @home_app.command("migrate")
    def migrate_(
        source: Path = typer.Option(None, "--from", help="Copy this state directory in and leave it in place "
                                                         "(default: move ~/.tacit in and keep it as a backup)."),
        dry_run: bool = typer.Option(False, "--dry-run", help="Say what would be copied and merged; write nothing."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Move an old ~/.tacit into this home: only when nothing runs from it, then kept as ~/.tacit-backup-<time>.

        Files the home lacks are copied, files it has are kept as they are, and the old database's rows are added to
        the home's database. Nothing is deleted. With --from DIR, DIR is copied in and left in place."""
        from .. import board
        ui = Ui()
        src = (source or legacy_home()).expanduser()
        if source is None and not src.is_dir():
            if json_out:
                emit_json({"ok": True, "source": None, "moved": False})
            ui.say(f"Nothing to migrate: there is no {tilde(src)} here.")
            return
        try:
            r = migrate(src.absolute(), board.Box(), move=source is None, dry_run=dry_run)
        except Failure as f:
            ui.card(f)
            if json_out:
                emit_json({"ok": False, "error": f.to_dict()})
            raise typer.Exit(f.code) from None
        if json_out:
            emit_json({"ok": True, **r})
        print_result(ui, r)

    app.add_typer(home_app, name="home", rich_help_panel=PANEL)
