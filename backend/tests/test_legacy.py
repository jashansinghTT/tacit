# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""What still answers to the old name, Tacit (`tt_robotics/_legacy.py`): the TACIT_* variables, the `tacit` command,
the old state directory and database, the old `started_by_tacit` flag and the old user header.

When `_legacy.py` is deleted, delete this file with it."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI, Header
from fastapi.testclient import TestClient

from tt_robotics import _legacy


@pytest.fixture(autouse=True)
def _fresh_notice(monkeypatch):
    monkeypatch.setattr(_legacy, "_told", False)
    monkeypatch.setattr(_legacy, "_adopted", [])
    monkeypatch.delenv("TT_ROBOTICS_NO_LEGACY_NOTICE", raising=False)


def _run(args: list[str], env: dict, code: str | None = None) -> subprocess.CompletedProcess:
    """A fresh interpreter: the old names are read when the package is imported."""
    base = {k: v for k, v in os.environ.items() if not k.startswith(("TACIT_", "TT_ROBOTICS_"))}
    argv = [sys.executable, "-c", code] if code else [sys.executable, *args]
    return subprocess.run(argv, env={**base, **env}, capture_output=True, text=True, timeout=120)


# ----------------------------------------------------------------------------------------------- environment
def test_an_old_variable_is_read_as_the_new_one_and_says_so_once(capsys, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["tt-robotics", "up"])
    env = {"TACIT_HOME": "/old/home", "TACIT_PORT": "8712"}
    assert _legacy.adopt_env(env) == ["TACIT_HOME", "TACIT_PORT"]
    assert env["TT_ROBOTICS_HOME"] == "/old/home" and env["TT_ROBOTICS_PORT"] == "8712"
    err = capsys.readouterr().err
    assert err.count("\n") == 1 and "TACIT_HOME, TACIT_PORT are deprecated" in err and "TT_ROBOTICS_HOME" in err
    assert _legacy.adopt_env({"TACIT_URL": "x"}) == ["TACIT_URL"]
    assert capsys.readouterr().err == ""          # once per process


def test_the_new_variable_wins_over_the_old_one_and_nothing_is_said(capsys, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["tt-robotics", "up"])
    env = {"TACIT_HOME": "/old", "TT_ROBOTICS_HOME": "/new"}
    assert _legacy.adopt_env(env) == []
    assert env["TT_ROBOTICS_HOME"] == "/new" and capsys.readouterr().err == ""


@pytest.mark.parametrize("flag", ["--json", "--version"])
def test_machine_readable_output_gets_no_notice(capsys, monkeypatch, flag):
    monkeypatch.setattr(sys, "argv", ["tt-robotics", "status", flag])
    _legacy.adopt_env({"TACIT_HOME": "/old"})
    assert capsys.readouterr().err == ""


def test_a_process_started_with_old_variables_runs_and_a_child_stays_quiet(tmp_path):
    code = ("import os, tt_robotics.config as c, subprocess, sys; print(c.HOME, os.environ['TT_ROBOTICS_HOME']); "
            "r = subprocess.run([sys.executable, '-c', 'import tt_robotics'], capture_output=True, text=True); print(repr(r.stderr))")
    p = _run([], {"TACIT_HOME": str(tmp_path), "TACIT_DATA": str(tmp_path / "d")}, code)
    assert p.returncode == 0, p.stderr
    assert p.stdout.splitlines()[0] == f"{tmp_path} {tmp_path}" and p.stdout.splitlines()[1] == "''"
    assert p.stderr.count("\n") == 1 and "TACIT_DATA, TACIT_HOME are deprecated" in p.stderr


# ----------------------------------------------------------------------------------------- the `tacit` command
def test_the_tacit_command_warns_in_one_line_and_does_the_same(tmp_path):
    code = "import sys; sys.argv = ['tacit', 'recipes']; from tt_robotics._legacy import tacit_main; tacit_main()"
    p = _run([], {"TACIT_HOME": str(tmp_path)}, code)
    assert p.returncode == 0 and "default (default)" in p.stdout
    assert p.stderr.strip().count("\n") == 0 and "`tacit` is deprecated, run `tt-robotics`" in p.stderr
    assert "TT_ROBOTICS_* for TACIT_HOME" in p.stderr           # the variable is named in the same line


def test_the_tacit_command_keeps_json_and_version_clean_for_tt_cli(tmp_path):
    for flag, check in (("--json", lambda out: isinstance(json.loads(out), list)), ("--version", lambda out: out.startswith("tt-robotics "))):
        argv = "['tacit', 'recipes', '--json']" if flag == "--json" else "['tacit', '--version']"
        code = f"import sys; sys.argv = {argv}; from tt_robotics._legacy import tacit_main; tacit_main()"
        p = _run([], {"TACIT_HOME": str(tmp_path), "TACIT_FRONTEND": "tt"}, code)
        assert p.returncode == 0 and p.stderr == "" and check(p.stdout), (flag, p.stdout, p.stderr)


def test_the_tacit_command_keeps_the_reference_app_s_status_for_old_tt_cli_builds(tmp_path):
    """`status` is every robotics model's status now (v3 D4); an old tt-cli that runs `tacit status --json` reads the
    reference app's, as before."""
    code = "import sys; sys.argv = ['tacit', 'status', '--json']; from tt_robotics._legacy import tacit_main; tacit_main()"
    p = _run([], {"TACIT_HOME": str(tmp_path)}, code)
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    assert {"recipe", "app", "groups", "ready"} <= set(out) and all("started_by_tacit" in g for g in out["groups"])


# ------------------------------------------------------------------------------- the old top-level verbs (v3 D3)
def _invoke(*args):
    from typer.testing import CliRunner

    from tt_robotics.cli import app
    return CliRunner().invoke(app, list(args), env={"COLUMNS": "200"})


def test_an_old_top_level_verb_still_runs_and_says_its_new_name_once():
    old, new = _invoke("recipes"), _invoke("demo", "recipes")
    assert old.exit_code == 0 and old.stdout == new.stdout
    assert old.stderr == "tt-robotics: `recipes` is now `tt-robotics demo recipes`; the old name works until the next release\n"
    assert new.stderr == ""


def test_an_old_verb_with_json_prints_only_the_json(monkeypatch):
    res = _invoke("recipes", "--json")
    assert res.exit_code == 0 and isinstance(json.loads(res.stdout), list) and res.stderr == ""


def test_old_groups_are_aliases_too_and_names_the_robotics_group_took_are_not():
    import typer.main

    from tt_robotics.cli import app
    group = typer.main.get_command(app)
    for name in _legacy.OLD_VERBS:
        assert group.commands[name].hidden, name
    assert set(_legacy.TAKEN).isdisjoint(n for n, c in group.commands.items() if c.hidden)
    assert "is now" in _invoke("skill", "--help").stderr


def test_under_tt_the_notice_names_the_tt_robotics_command(monkeypatch):
    monkeypatch.setenv("TT_ROBOTICS_FRONTEND", "tt")
    res = _invoke("recipes")
    assert res.stderr.startswith("tt robotics: `recipes` is now `tt robotics demo recipes`")


# ----------------------------------------------------------------------------------------------- old state
def test_an_old_state_directory_is_never_the_home(tmp_path, monkeypatch, capsys):
    """v3 D38 (round 2): one home, never a guess. Until 2.1.0b1 an old ~/.tacit was read in place while no
    ~/.tt-robotics existed, so the home depended on what happened to be on disk. Now `home migrate` moves it in."""
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.setattr(sys, "argv", ["tt-robotics", "serve"])
    assert _legacy.default_home() == tmp_path / ".tt-robotics" and _legacy._old_home is None
    (tmp_path / ".tacit").mkdir()
    assert _legacy.default_home() == tmp_path / ".tt-robotics" and _legacy._old_home == tmp_path / ".tacit"
    assert capsys.readouterr().err == ""          # choosing the home says nothing: it runs for every command
    _legacy.home_notice()                         # a command that reads the state says it
    assert "is here and is not read; `tt-robotics home migrate` moves it" in capsys.readouterr().err


def test_the_old_home_is_named_only_by_commands_that_read_state(tmp_path, monkeypatch):
    """lead, 19:14 UTC: every command printed it, --help and list too. Now only demo …, status, stop, logs; once."""
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))  # the once-a-day mark: never the real one
    monkeypatch.setattr(_legacy, "_old_home", tmp_path / ".tacit")        # what default_home() records for ~/.tacit
    (tmp_path / ".tacit").mkdir()
    for args, says in ((["--help"], False), (["--version"], False), (["list", "--help"], False), (["demo", "--help"], False),
                       (["demo", "recipes"], True), (["demo", "recipes", "--json"], False)):
        monkeypatch.setattr(_legacy, "_told", False)
        monkeypatch.setattr(sys, "argv", ["tt-robotics", *args])          # as a real run has them (--json: silent)
        res = _invoke(*args)
        assert ("an old state directory" in res.stderr) is says, (args, res.stderr)
        assert res.stderr.count("an old state directory") <= 1


def test_the_old_database_is_kept_until_a_new_one_exists(tmp_path):
    assert _legacy.db_name(tmp_path) == "tt_robotics.db"
    (tmp_path / "tacit.db").write_bytes(b"")
    assert _legacy.db_name(tmp_path) == "tacit.db"
    (tmp_path / "tt_robotics.db").write_bytes(b"")
    assert _legacy.db_name(tmp_path) == "tt_robotics.db"


def test_state_written_by_an_old_version_says_which_groups_it_started():
    old = {"groups": {"speech": {"container": "c", "started_by_tacit": True}, "llm": {"started_by_tacit": False}},
           "app": {"started_by_tacit": True, "pid": 7}}
    new = _legacy.normalize_state(old)
    assert new["groups"]["speech"]["started_by_tt_robotics"] is True and new["groups"]["llm"]["started_by_tt_robotics"] is False
    assert new["app"]["started_by_tt_robotics"] is True
    assert _legacy.normalize_state({}) == {}


def test_a_state_file_from_an_old_version_is_what_down_reads(tmp_path, monkeypatch):
    from tt_robotics import config, stack
    monkeypatch.setattr(config, "RUN_DIR", tmp_path)
    (tmp_path / "state.json").write_text(json.dumps({"recipe": "default", "groups": {"gr00t": {"started_by_tacit": True}}, "app": {}}))
    assert stack.read_state()["groups"]["gr00t"]["started_by_tt_robotics"] is True


def test_status_json_carries_both_spellings_for_tt_cli():
    status = {"groups": [{"name": "vision", "started_by_tt_robotics": False}, {"name": "llm", "started_by_tt_robotics": True}],
              "app": {"running": True, "started_by_tt_robotics": True}}
    out = _legacy.with_status_aliases(status)
    assert [g["started_by_tacit"] for g in out["groups"]] == [False, True] and out["app"]["started_by_tacit"] is True
    assert _legacy.with_status_aliases({"groups": [], "app": None}) == {"groups": [], "app": None}


def test_a_process_an_old_version_started_still_counts_as_ours():
    from tt_robotics import stack
    for cmd in ("python -m tt_robotics.cli serve --port 8710", "/x/bin/tt-robotics serve", "python -m tacit.cli serve --port 8710"):
        assert stack._is_ours(cmd), cmd
    assert not stack._is_ours("python -m http.server 8710")


# --------------------------------------------------------------------------------------------- the old header
def test_the_old_user_header_is_read_as_the_new_one():
    app = FastAPI()
    app.add_middleware(_legacy.LegacyUserHeader)

    @app.get("/who")
    def who(x_tt_robotics_user: str | None = Header(default=None)):
        return {"user": x_tt_robotics_user}

    c = TestClient(app)
    assert c.get("/who").json() == {"user": None}
    assert c.get("/who", headers={"X-Tacit-User": "u_atlas"}).json() == {"user": "u_atlas"}
    assert c.get("/who", headers={"X-TT-Robotics-User": "u_sam"}).json() == {"user": "u_sam"}
    assert c.get("/who", headers={"X-Tacit-User": "u_old", "X-TT-Robotics-User": "u_new"}).json() == {"user": "u_new"}


def test_the_real_app_reads_the_old_header_too():
    from tt_robotics.app import app
    with TestClient(app) as c:
        old = c.get("/api/exchange/library", headers={"X-Tacit-User": "u_atlas"})
        new = c.get("/api/exchange/library", headers={"X-TT-Robotics-User": "u_atlas"})
        assert old.status_code == new.status_code == 200 and old.json() == new.json()


def test_the_old_home_notice_is_said_once_a_day_and_names_the_command_as_typed(tmp_path, monkeypatch, capsys):
    """qa F6: on a box that keeps ~/.tacit every state-reading command said it, and `tt-robotics:` under `tt robotics`."""
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.setattr(_legacy, "_old_home", tmp_path / ".tacit")
    (tmp_path / ".tacit").mkdir()
    monkeypatch.setattr(sys, "argv", ["tt-robotics", "demo", "status"])
    monkeypatch.setenv("TT_ROBOTICS_FRONTEND", "tt")
    monkeypatch.setattr(_legacy, "_told", False)
    _legacy.home_notice()
    said = capsys.readouterr().err
    assert said.startswith("tt robotics: an old state directory ") and ".tacit is here and is not read" in said
    assert "once a day" in said
    assert "`tt robotics home migrate`" in said
    monkeypatch.setattr(_legacy, "_told", False)                         # the next command, the same day: quiet
    _legacy.home_notice()
    assert capsys.readouterr().err == ""
    mark = tmp_path / ".cache" / "tt-robotics" / "old-home-notice"
    old = mark.stat().st_mtime - _legacy.HOME_NOTICE_EVERY_S - 1
    os.utime(mark, (old, old))                                           # a day later: said again
    monkeypatch.setattr(_legacy, "_told", False)
    _legacy.home_notice()
    assert "an old state directory" in capsys.readouterr().err
