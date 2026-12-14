# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""One home, never a guess (v3 D38, ACCEPTANCE U1/U2): `~/.tt-robotics` is the only default home; an old `~/.tacit` is
moved in by `home migrate` only when nothing runs from it, kept as a backup, never deleted; `status`, `demo status` and
`ui` name a TT-Robotics app of another home that answers on the app's ports and never start a second one beside it.
Nothing here touches the real home, docker or a process: a fake box and a fake user directory."""
from __future__ import annotations

import json
import signal
import sqlite3
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from tt_robotics import _legacy, board, config, stack
from tt_robotics.cli import app, home

runner = CliRunner()


class Box(board.Box):
    """Apps answering on ports, processes, containers: what the home code reads, nothing real."""

    def __init__(self):
        self.apps: dict[int, dict] = {}       # port -> /api/health body
        self.procs: dict[int, dict] = {}      # pid -> {"cmd", "home"}
        self.items: list[board.Container] = []
        self.killed: list[tuple[int, int]] = []

    def app(self, port: int, home: str, version: str = "2.0.0b2", pid: int = 4189498, cmd: str = "python -m tacit.cli serve") -> int:
        self.apps[port] = {"ok": True, "version": version, "home": home, "pid": pid}
        self.procs[pid] = {"cmd": f"{cmd} --port {port}", "home": home}
        return pid

    def port_open(self, host, port):
        return port in self.apps

    def get(self, url, timeout=board.PROBE_TIMEOUT):
        port = int(url.split(":")[2].split("/")[0])
        return (200, self.apps[port]) if port in self.apps and url.endswith("/api/health") else (0, None)

    def alive(self, pid):
        return pid in self.procs

    def cmdline(self, pid):
        return self.procs.get(pid, {}).get("cmd", "")

    def kill(self, pid, sig=signal.SIGTERM):
        if pid not in self.procs:
            return False
        if sig:
            self.killed.append((pid, sig))
            self.procs.pop(pid)
            for port in [p for p, a in self.apps.items() if a.get("pid") == pid]:
                self.apps.pop(port)
        return True

    def processes(self):
        return [{"pid": p, **v} for p, v in self.procs.items()]

    def containers(self):
        return list(self.items)

    def spawn(self, argv, log, env=None):
        port = int(argv[argv.index("--port") + 1])
        pid = self.app(port, env["TT_ROBOTICS_HOME"], version="2.1.0b1", pid=50000 + port, cmd="python -m tt_robotics.cli demo serve")
        config.RUN_DIR.mkdir(parents=True, exist_ok=True)
        (config.RUN_DIR / "app.json").write_text(json.dumps({"pid": pid, "url": f"http://127.0.0.1:{port}"}))
        return pid


@pytest.fixture()
def user(tmp_path, monkeypatch):
    """A user directory with an empty `~/.tt-robotics` as this home (config pointed at it) and a fake box."""
    u = tmp_path / "user"
    u.mkdir()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: u))
    monkeypatch.setenv("HOME", str(u))
    h = u / ".tt-robotics"
    monkeypatch.setattr(config, "HOME", h)
    monkeypatch.setattr(config, "DATA", h / "data")
    monkeypatch.setattr(config, "RUN_DIR", h / "run")
    monkeypatch.setattr(config, "LOGS_DIR", h / "logs")
    box = Box()
    monkeypatch.setattr(board, "Box", lambda: box)
    monkeypatch.setattr(_legacy, "_told", False)
    return u, box


def _db(path: Path, skills: list[str], users: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as c:
        c.execute("CREATE TABLE skillrow (id TEXT PRIMARY KEY, title TEXT)")
        c.execute("CREATE TABLE user (id TEXT PRIMARY KEY, name TEXT)")
        c.executemany("INSERT INTO skillrow VALUES (?, ?)", [(s, s.upper()) for s in skills])
        c.executemany("INSERT INTO user VALUES (?, ?)", [(x, x) for x in users])


def _rows(path: Path, table: str) -> list[str]:
    with sqlite3.connect(path) as c:
        return sorted(r[0] for r in c.execute(f"SELECT id FROM {table}"))


def _legacy_home(u: Path) -> Path:
    old = u / ".tacit"
    (old / "data" / "skills" / "sk_old").mkdir(parents=True)
    (old / "data" / "skills" / "sk_old" / "skill.json").write_text('{"id": "sk_old"}')
    (old / "build" / "cohost-vision").mkdir(parents=True)
    (old / "build" / "cohost-vision" / "tt_kernel_manifest.json").write_text("{}")
    (old / "run" / "cache").mkdir(parents=True)
    (old / "run" / "cache" / "catalog.json").write_text("[]")
    (old / "run" / "app.json").write_text(json.dumps({"pid": 4189498, "url": "http://127.0.0.1:8710"}))
    (old / "run" / "state.json").write_text(json.dumps({"recipe": "default", "groups": {}}))
    _db(old / "data" / "tacit.db", ["sk_old"], ["u_maria", "x_old"])
    return old


# ------------------------------------------------------------------------------------------- the default home
def test_the_default_home_is_tt_robotics_even_when_only_an_old_tacit_exists(user, monkeypatch, capsys):
    u, _ = user
    (u / ".tacit").mkdir()
    monkeypatch.setattr(sys, "argv", ["tt-robotics", "demo", "status"])
    assert _legacy.default_home() == u / ".tt-robotics"
    assert capsys.readouterr().err == ""             # choosing the home says nothing: it runs for every command
    _legacy.home_notice()
    said = capsys.readouterr().err
    assert "an old state directory ~/.tacit is here and is not read" in said and "home migrate" in said


def test_no_notice_once_the_old_home_is_migrated(user, monkeypatch, capsys):
    u, _ = user
    _legacy_home(u)
    _legacy.default_home()
    assert runner.invoke(app, ["home", "migrate"]).exit_code == 0          # app.json names a pid that is gone
    monkeypatch.setattr(_legacy, "_told", False)
    assert not (u / ".tacit").exists()
    _legacy.home_notice()
    assert capsys.readouterr().err == ""


# ------------------------------------------------------------------------------------------- migrate
def test_migrate_moves_the_old_home_in_and_keeps_it_as_a_backup(user):
    u, _ = user
    old = _legacy_home(u)
    before = sorted(p.relative_to(old).as_posix() for p in old.rglob("*"))
    res = runner.invoke(app, ["home", "migrate", "--json"])
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)
    h = u / ".tt-robotics"
    assert out["ok"] and out["moved"] and out["target"] == str(h)
    assert (h / "data" / "skills" / "sk_old" / "skill.json").read_text() == '{"id": "sk_old"}'
    assert (h / "build" / "cohost-vision" / "tt_kernel_manifest.json").exists()
    assert (h / "run" / "state.json").exists()
    assert not (h / "run" / "app.json").exists() and not (h / "run" / "cache").exists()      # a dead app, a cache
    assert out["database"] == {"source": "tacit.db", "copied": "tt_robotics.db"}
    assert _rows(h / "data" / "tt_robotics.db", "skillrow") == ["sk_old"] and not (h / "data" / "tacit.db").exists()
    backup = Path(out["backup"])
    assert not old.exists() and backup.name.startswith(".tacit-backup-")
    assert sorted(p.relative_to(backup).as_posix() for p in backup.rglob("*")) == before    # nothing deleted


def test_migrate_merges_into_a_home_that_has_its_own_data(user):
    u, _ = user
    old = _legacy_home(u)
    (old / "data" / "skills" / "shared.txt").write_text("old")
    h = u / ".tt-robotics"
    _db(h / "data" / "tt_robotics.db", ["sk_new"], ["u_maria", "x_new"])
    (h / "data" / "skills" / "sk_new").mkdir(parents=True)
    (h / "data" / "skills" / "shared.txt").write_text("new")
    res = runner.invoke(app, ["home", "migrate", "--json"])
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)
    assert out["database"] == {"source": "tacit.db", "target": "tt_robotics.db", "added": {"skillrow": 1, "user": 1}, "left_out": []}
    assert _rows(h / "data" / "tt_robotics.db", "skillrow") == ["sk_new", "sk_old"]
    assert _rows(h / "data" / "tt_robotics.db", "user") == ["u_maria", "x_new", "x_old"]
    assert (h / "data" / "skills" / "shared.txt").read_text() == "new" and out["conflicts"] == ["data/skills/shared.txt"]
    assert (Path(out["backup"]) / "data" / "skills" / "shared.txt").read_text() == "old"


def test_migrate_refuses_while_the_old_homes_app_runs_and_names_the_stop_command(user):
    u, box = user
    old = _legacy_home(u)
    box.app(8710, str(old))                                   # the 2.0.0b2 app, started by `tacit up`
    res = runner.invoke(app, ["home", "migrate"], env={"COLUMNS": "300"})
    assert res.exit_code == 1
    assert "~/.tacit is in use" in res.stderr and "its app (pid 4189498, http://127.0.0.1:8710)" in res.stderr
    assert f"TT_ROBOTICS_HOME={old} tt-robotics demo down --keep-models" in res.stderr
    assert old.is_dir() and not (u / ".tt-robotics").exists()           # nothing copied or moved
    assert box.killed == []


def test_migrate_refuses_while_a_process_or_a_container_runs_from_the_old_home(user):
    u, box = user
    old = _legacy_home(u)
    (old / "run" / "app.json").unlink()
    box.procs[777] = {"cmd": "python -m tacit.cli skill ingest x.mp4", "home": str(old)}
    box.items.append(board.Container("tt-model-cohost-vision-p150", True, [0],
                                     {"org.tenstorrent.tt-model": f"{old}/build/cohost-vision/tt_kernel_manifest.json"}))
    res = runner.invoke(app, ["home", "migrate", "--json"])
    assert res.exit_code == 1
    err = json.loads(res.stdout)["error"]
    assert "pid 777" in err["detail"] and "container tt-model-cohost-vision-p150" in err["detail"]
    assert f"Stop it: tt model stop {old}/build/cohost-vision/tt_kernel_manifest.json" in [a["label"] for a in err["actions"]]
    assert old.is_dir()


def test_migrate_from_another_home_copies_it_and_leaves_it_in_place(user):
    """This box (v3 D38): the demo home's records and skills come in; it stays where it is as a backup, and the
    co-host it serves from its build directory does not block a copy."""
    u, box = user
    demo = u / "demo-home"
    (demo / "data" / "skills" / "sk_demo").mkdir(parents=True)
    (demo / "run" / "stacks").mkdir(parents=True)
    (demo / "run" / "stacks" / "vision.down.yaml").write_text("deployment: x\n")
    _db(demo / "data" / "tt_robotics.db", ["sk_demo"], ["u_maria"])
    box.items.append(board.Container("vision", True, [0], {"org.tenstorrent.tt-model": f"{demo}/build/m.json"}))
    res = runner.invoke(app, ["home", "migrate", "--from", str(demo), "--json"])
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)
    assert out["moved"] is False and out["backup"] is None and demo.is_dir()
    h = u / ".tt-robotics"
    assert (h / "data" / "skills" / "sk_demo").is_dir() and (h / "run" / "stacks" / "vision.down.yaml").exists()
    assert _rows(h / "data" / "tt_robotics.db", "skillrow") == ["sk_demo"]


def test_migrate_dry_run_writes_nothing(user):
    u, _ = user
    old = _legacy_home(u)
    res = runner.invoke(app, ["home", "migrate", "--dry-run", "--json"])
    out = json.loads(res.stdout)
    assert res.exit_code == 0 and out["dry_run"] and out["files"] == 3 and out["database"]["copied"] == "tt_robotics.db"
    assert old.is_dir() and not (u / ".tt-robotics").exists()


def test_migrate_refuses_in_a_checkout_unless_the_home_is_named(user, monkeypatch):
    """core, 19:02Z on this box: the worktree's tt-robotics is a checkout, whose home is the repository, so `home
    migrate` copied ~/.tacit and the demo home into the repository. A checkout now needs TT_ROBOTICS_HOME."""
    u, _ = user
    old = _legacy_home(u)
    monkeypatch.setattr(config, "INSTALLED", False)
    monkeypatch.delenv("TT_ROBOTICS_HOME", raising=False)
    res = runner.invoke(app, ["home", "migrate"], env={"COLUMNS": "300"})
    assert res.exit_code == 2 and "This is a source checkout: its home is the repository" in res.stderr
    assert "TT_ROBOTICS_HOME=~/.tt-robotics tt-robotics home migrate" in res.stderr
    assert old.is_dir() and not (u / ".tt-robotics").exists()
    monkeypatch.setenv("TT_ROBOTICS_HOME", str(u / ".tt-robotics"))
    assert runner.invoke(app, ["home", "migrate"]).exit_code == 0 and (u / ".tt-robotics" / "data" / "skills" / "sk_old").is_dir()


def test_nothing_to_migrate_without_an_old_home(user):
    res = runner.invoke(app, ["home", "migrate"])
    assert res.exit_code == 0 and "Nothing to migrate: there is no ~/.tacit here." in res.stderr


# ------------------------------------------------------------------------------------- an app of another home
def test_status_names_the_app_of_another_home_and_how_to_replace_it(user):
    u, box = user
    box.app(8710, str(u / ".tacit"))
    from tt_robotics.cli.run import status_dict
    a = status_dict([])["app"]
    assert a == {"running": True, "url": "http://127.0.0.1:8710", "version": "2.0.0b2", "home": str(u / ".tacit"),
                 "this_home": False, "command": "tt-robotics ui --replace"}


def test_demo_status_names_the_app_of_another_home(user, monkeypatch):
    u, box = user
    box.app(8711, str(u / "demo-home"), version="2.1.0b1", pid=150580)
    monkeypatch.setattr(board, "read", lambda recipe, b, st: {"docker": True, "groups": []})
    res = runner.invoke(app, ["demo", "status"], env={"COLUMNS": "300"})
    assert res.exit_code == 0
    assert ("running at http://127.0.0.1:8711: TT-Robotics 2.1.0b1 from ~/demo-home, not this home's (~/.tt-robotics); "
            "`tt-robotics ui --replace` replaces it") in res.stdout


def test_ui_uses_the_app_of_another_home_and_starts_none(user):
    u, box = user
    box.app(8710, str(u / ".tacit"))
    res = runner.invoke(app, ["ui", "--json"], env={"COLUMNS": "300"})
    assert res.exit_code == 0
    assert json.loads(res.stdout) == {"ok": True, "url": "http://127.0.0.1:8710", "started": False, "pid": 4189498,
                                      "version": "2.0.0b2", "home": str(u / ".tacit"), "this_home": False}
    assert "not this home's" in res.stderr and "ui --replace" in res.stderr
    assert list(box.apps) == [8710] and box.killed == []


def test_ui_replace_stops_only_the_other_homes_app_then_starts_this_homes_on_the_recipe_port(user):
    u, box = user
    box.app(8710, str(u / ".tacit"))
    box.app(8711, str(u / "demo-home"), version="2.1.0b1", pid=150580, cmd="python -m tt_robotics.cli demo serve")
    res = runner.invoke(app, ["ui", "--replace", "--json"], env={"COLUMNS": "300"})
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)
    assert out["url"] == "http://127.0.0.1:8710" and out["started"] is True and out["this_home"] is True
    assert sorted(p for p, _ in box.killed) == [150580, 4189498]
    assert box.apps[8710]["home"] == str(u / ".tt-robotics") and list(box.apps) == [8710]
    assert "stopped the app at http://127.0.0.1:8710" in res.stderr and "(models untouched)" in res.stderr


def test_ui_replace_stops_nothing_but_a_tt_robotics_app_on_the_app_ports(user):
    """lead, D44: only a process that answers as a TT-Robotics app on 8710-8729 is stopped, the app process, never a
    model; another server on those ports (no `home` in its answer, or no answer) is left alone."""
    u, box = user
    box.app(8710, str(u / ".tacit"))
    box.apps[8712] = {"status": "ok", "pid": 9001}                      # some other web server on the range
    box.procs[9001] = {"cmd": "python -m http.server 8712", "home": ""}
    box.apps[8713] = {"ok": True}                                        # answers, names no home
    box.procs[9002] = {"cmd": "tt-model serve x", "home": str(u / ".tacit")}          # a model: never
    box.items.append(board.Container("tt-model-xvla-base-p150-default", True, [3]))
    res = runner.invoke(app, ["ui", "--replace", "--json"], env={"COLUMNS": "300"})
    assert res.exit_code == 0, res.stderr
    assert box.killed == [(4189498, signal.SIGTERM)]
    assert {8712, 8713} <= set(box.apps) and {9001, 9002} <= set(box.procs)
    assert json.loads(res.stdout)["url"] == "http://127.0.0.1:8710"


def test_ui_replace_leaves_a_process_that_is_not_tt_robotics(user):
    u, box = user
    box.app(8710, str(u / ".tacit"), cmd="/usr/bin/some-server")
    res = runner.invoke(app, ["ui", "--replace"], env={"COLUMNS": "300"})
    assert res.exit_code == 1 and "Cannot stop the app at http://127.0.0.1:8710" in res.stderr
    assert box.killed == [] and 8710 in box.apps


def test_home_shows_the_home_the_app_and_an_old_home(user):
    u, box = user
    (u / ".tacit").mkdir()
    box.app(8710, str(u / ".tacit"))
    res = runner.invoke(app, ["home"])
    assert res.exit_code == 0
    assert " home      ~/.tt-robotics" in res.stdout
    assert " app       http://127.0.0.1:8710 · 2.0.0b2 · home ~/.tacit" in res.stdout
    assert " old home  ~/.tacit: not read; `tt-robotics home migrate` moves it into ~/.tt-robotics" in res.stdout
