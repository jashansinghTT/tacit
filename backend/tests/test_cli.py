# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The `tt-robotics` command line: version, the layout (v3 D3), `demo serve`, `ui`, `logs`, and where it keeps its files."""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from tt_robotics import __version__
from tt_robotics.cli import app

runner = CliRunner()
REPO = Path(__file__).resolve().parents[2]


def _tt_robotics_env(**extra: str) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith("TT_ROBOTICS_")}
    env.update(extra)
    return env


def test_version_prints_the_version_and_the_checkout_commit():
    res = runner.invoke(app, ["--version"])
    assert res.exit_code == 0
    assert res.stdout.startswith(f"tt-robotics {__version__}")
    sha = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    if sha:
        assert f"({sha})" in res.stdout


def test_help_shows_the_panels_in_the_order_of_the_work_and_hides_the_old_verbs():
    res = runner.invoke(app, ["--help"], env={"COLUMNS": "200"})
    assert res.exit_code == 0
    out = res.stdout
    panels = [p for p in ("Run", "Train", "Integrate", "Simulate", "Adapt", "Reference app") if f"─ {p} " in out]
    assert panels[0] == "Run" and panels[-1] == "Reference app"
    assert [p for p in panels] == sorted(panels, key=out.index)
    rows = [line.split()[1] for line in out.splitlines() if line.startswith("│ ") and line[2] not in " -"]
    assert rows[:5] == ["list", "serve", "status", "stop", "logs"] and rows[-3:] == ["demo", "ui", "home"]
    assert not {"up", "down", "skill", "recipes", "jobs"} & set(rows)   # hidden aliases (v3 D3)


def test_under_tt_the_usage_line_names_tt_robotics():
    import subprocess as sp
    code = "import sys; sys.argv = ['tt-robotics', '--help']; from tt_robotics.cli import app; app()"
    out = sp.run([sys.executable, "-c", code], env=_tt_robotics_env(TT_ROBOTICS_FRONTEND="tt", COLUMNS="200"),
                 capture_output=True, text=True, timeout=60).stdout
    assert "Usage: tt robotics [OPTIONS] COMMAND" in out
    out = sp.run([sys.executable, "-c", code], env=_tt_robotics_env(COLUMNS="200"), capture_output=True, text=True, timeout=60).stdout
    assert "Usage: tt-robotics [OPTIONS] COMMAND" in out


def test_the_order_does_not_depend_on_registration_order():
    """A card's module may register a group before a command (Typer lists commands first); the order is core's."""
    import typer.main

    from tt_robotics.cli import ORDER, OrderedGroup
    sub = typer.Typer()
    probe = typer.Typer(cls=OrderedGroup)
    probe.add_typer(sub, name="sim", rich_help_panel="Simulate")
    probe.command("ui", rich_help_panel="Reference app")(lambda: None)
    probe.command("spec", rich_help_panel="Integrate")(lambda: None)
    probe.command("list", rich_help_panel="Run")(lambda: None)
    group = typer.main.get_command(probe)
    assert group.list_commands(None) == ["list", "spec", "sim", "ui"] and ORDER.index("sim") > ORDER.index("spec")


def test_demo_serve_refuses_a_port_in_use_and_names_the_next_step():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        port = s.getsockname()[1]
        res = runner.invoke(app, ["demo", "serve", "--port", str(port)])
    assert res.exit_code == 1
    assert f"Port {port}" in res.stderr and "tt-robotics demo serve --port" in res.stderr
    assert res.stdout == ""


def test_importing_the_config_creates_no_directories(tmp_path):
    home = tmp_path / "home"
    code = "import tt_robotics.config as c; print(c.HOME, c.DATA)"
    out = subprocess.run([sys.executable, "-c", code], env=_tt_robotics_env(TT_ROBOTICS_HOME=str(home)), capture_output=True, text=True, check=True)
    assert out.stdout.split() == [str(home), str(home / "data")]
    assert not home.exists()


def test_a_checkout_keeps_its_data_in_the_repo_and_tt_robotics_data_still_wins(tmp_path):
    code = "import tt_robotics.config as c; print(c.ROOT, c.HOME, c.DATA, c.WEB_DIST, c.RECIPES_DIR)"
    out = subprocess.run([sys.executable, "-c", code], env=_tt_robotics_env(), capture_output=True, text=True, check=True).stdout.split()
    assert out == [str(REPO), str(REPO), str(REPO / "data"), str(REPO / "web" / "dist"), str(REPO / "backend" / "tt_robotics" / "recipes")]
    out = subprocess.run([sys.executable, "-c", code], env=_tt_robotics_env(TT_ROBOTICS_DATA=str(tmp_path / "d")), capture_output=True, text=True,
                         check=True).stdout.split()
    assert out[1:3] == [str(REPO), str(tmp_path / "d")]


def test_an_installed_package_keeps_its_state_in_dot_tt_robotics_and_reads_assets_from_the_package(tmp_path):
    """Copy the package outside any checkout (as a wheel install lays it out) and resolve its paths."""
    import shutil
    site = tmp_path / "site"
    shutil.copytree(REPO / "backend" / "tt_robotics", site / "tt_robotics", ignore=shutil.ignore_patterns("__pycache__", "recipes"))
    (site / "tt_robotics" / "_web").mkdir()
    (site / "tt_robotics" / "_web" / "index.html").write_text("<html></html>")
    shutil.copytree(REPO / "backend" / "tt_robotics" / "recipes", site / "tt_robotics" / "_recipes")
    code = "import tt_robotics.config as c; print(c.INSTALLED, c.HOME, c.DATA, c.WEB_DIST, c.RECIPES_DIR)"
    env = _tt_robotics_env(PYTHONPATH=str(site), HOME=str(tmp_path / "user"))
    out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True, cwd=tmp_path).stdout.split()
    user = tmp_path / "user"
    assert out == ["True", str(user / ".tt-robotics"), str(user / ".tt-robotics" / "data"), str(site / "tt_robotics" / "_web"), str(site / "tt_robotics" / "_recipes")]
    assert not (user / ".tt-robotics").exists()


def test_serve_records_where_the_app_listens_and_removes_it_on_shutdown(tmp_path, monkeypatch):
    from tt_robotics.cli import serve
    monkeypatch.setattr(serve, "app_file", lambda: tmp_path / "run" / "app.json")
    info = serve.write_app_file("127.0.0.1", 18999)
    on_disk = json.loads((tmp_path / "run" / "app.json").read_text())
    assert on_disk == info and info["pid"] == os.getpid() and info["url"] == "http://127.0.0.1:18999"
    serve.remove_app_file()
    assert not (tmp_path / "run" / "app.json").exists()


def test_serve_leaves_another_apps_record_alone(tmp_path, monkeypatch):
    from tt_robotics.cli import serve
    p = tmp_path / "app.json"
    p.write_text(json.dumps({"pid": os.getpid() + 1}))
    monkeypatch.setattr(serve, "app_file", lambda: p)
    serve.remove_app_file()
    assert p.exists()


def test_ui_prints_the_address_of_a_running_app_without_starting_another(monkeypatch):
    from tt_robotics import stack
    from tt_robotics import config
    monkeypatch.setattr(stack, "app_status", lambda box, *a: {"running": True, "pid": 41, "url": "http://127.0.0.1:8710",
                                                              "healthy": True, "elsewhere": []})
    monkeypatch.setattr(stack, "start_app", lambda *a, **k: pytest.fail("started a second app"))
    res = runner.invoke(app, ["ui", "--json"])
    assert res.exit_code == 0 and json.loads(res.stdout) == {"ok": True, "url": "http://127.0.0.1:8710", "started": False, "pid": 41,
                                                             "home": str(config.HOME), "this_home": True}


def test_ui_starts_the_app_when_it_is_not_running_and_records_it_for_demo_down(monkeypatch):
    from tt_robotics import stack
    started = []
    monkeypatch.setattr(stack, "app_status", lambda box, *a: {"running": False, "pid": None, "url": None, "healthy": False,
                                                              "elsewhere": []})

    def start_app(box, host, port, default_port, wait=90.0):
        started.append((host, port, default_port))
        return {"pid": 4242, "port": 8711, "url": "http://127.0.0.1:8711"}
    monkeypatch.setattr(stack, "start_app", start_app)
    res = runner.invoke(app, ["ui"])
    assert res.exit_code == 0 and res.stdout.strip() == "http://127.0.0.1:8711"
    assert started == [("127.0.0.1", None, 8710)]
    assert stack.read_state()["app"] == {"started_by_tt_robotics": True, "by": "ui", "pid": 4242, "port": 8711,
                                         "url": "http://127.0.0.1:8711"}
    assert "ssh -L 8711:127.0.0.1:8711" in res.stderr
    stack.state_path().unlink()


def test_demo_down_leaves_the_app_ui_started_and_ui_stop_stops_it(monkeypatch):
    """Nate's QB2 test, finding 20: `demo down` also stopped the web app that `tt robotics ui` started. It stops what
    `demo up` started; `ui --stop` (or `demo down --keep-models`, "only the app") stops the app."""
    from tt_robotics import config, stack
    from tt_robotics.cli.ui import Ui

    class Box:
        stopped: list[int] = []

        def alive(self, pid):
            return pid == 4242 and not self.stopped

        def containers(self):
            return []

    box = Box()
    stack.write_state({"recipe": "default", "groups": {}, "app": {"started_by_tt_robotics": True, "by": "ui", "pid": 4242,
                                                                  "port": 8711, "url": "http://127.0.0.1:8711"}})
    (config.RUN_DIR / "app.json").write_text(json.dumps({"pid": 4242, "url": "http://127.0.0.1:8711"}))
    monkeypatch.setattr(stack, "stop_app", lambda b, wait=10.0: Box.stopped.append(4242) or "stopped")
    out = stack.down(None, Ui(), box=box)
    assert out["app"] == "left running" and Box.stopped == []
    out = stack.down(None, Ui(), box=box, keep_models=True)
    assert out["app"] == "stopped" and Box.stopped == [4242]
    Box.stopped.clear()
    stack.write_state({"recipe": "default", "groups": {}, "app": {"started_by_tt_robotics": True, "by": "ui", "pid": 4242}})
    monkeypatch.setattr("tt_robotics.board.Box", lambda: box)
    res = runner.invoke(app, ["ui", "--stop", "--json"])
    assert res.exit_code == 0 and json.loads(res.stdout) == {"ok": True, "app": "stopped"} and Box.stopped == [4242]
    assert stack.read_state()["app"] == {}
    stack.state_path().unlink()
    (config.RUN_DIR / "app.json").unlink()


def test_an_app_started_without_the_web_build_says_so(monkeypatch, tmp_path):
    """qa F12: the app answered GET / with "web not built yet" and nothing had said so when it started."""
    from tt_robotics import config, stack
    monkeypatch.setattr(stack, "app_status", lambda box, *a: {"running": False, "pid": None, "url": None, "healthy": False,
                                                              "elsewhere": []})
    monkeypatch.setattr(stack, "start_app", lambda *a, **k: {"pid": 4242, "port": 8711, "url": "http://127.0.0.1:8711"})
    monkeypatch.setattr(config, "WEB_DIST", tmp_path / "no-dist")
    res = runner.invoke(app, ["ui"], env={"COLUMNS": "300"})
    assert res.exit_code == 0 and "This install has no web build" in res.stderr and "web not built yet" in res.stderr
    (tmp_path / "no-dist").mkdir()
    (tmp_path / "no-dist" / "index.html").write_text("<!doctype html>")
    stack.state_path().unlink()
    res = runner.invoke(app, ["ui"], env={"COLUMNS": "300"})
    assert res.exit_code == 0 and "no web build" not in res.stderr
    stack.state_path().unlink()


def test_help_paragraphs_are_not_broken_where_the_docstring_was_wrapped():
    """qa F6: Typer kept the docstrings' hard line breaks after the first paragraph, so at 80 columns `list`, `serve`
    and others broke sentences in the middle. Every command's paragraphs are single lines now; lists and indented
    examples are kept as written."""
    import typer as _typer
    from tt_robotics.cli import _reflow
    assert _reflow("Head.\n\nA sentence that\nwraps here.\n\n- one\n- two\n\nExample:\n  tt robotics x") == (
        "Head.\n\nA sentence that wraps here.\n\n- one\n- two\n\nExample:\n  tt robotics x")
    broken = []

    def walk(c, prefix):
        for name in (c.list_commands(None) if hasattr(c, "list_commands") else []):
            sub = c.get_command(None, name)
            if sub is None:
                continue
            for para in (sub.help or "").partition("\f")[0].split("\n\n")[1:]:
                lines = para.split("\n")
                if len(lines) > 1 and not any(ln.startswith((" ", "- ", "* ", "$ ")) for ln in lines):
                    broken.append(" ".join(prefix + [name]))
            walk(sub, prefix + [name])
    walk(_typer.main.get_command(app), [])
    assert broken == []
    res = runner.invoke(app, ["serve", "--help"], env={"COLUMNS": "80"})
    assert "and draws the ready card; then come the next steps" in " ".join(res.stdout.split())
    assert "then\n come" not in res.stdout


def test_a_long_note_wraps_between_words_with_its_later_lines_hung_under_the_text():
    """e2e-new-4: notes printed as one line wider than the terminal were broken by it mid-word. `fill` breaks them
    between words like a card's text: within the width, later lines hung under the text, a bundle id never split at
    its hyphens, a word longer than a line (a path) kept whole rather than cut, and a command it is asked to keep
    moved to the next line whole."""
    from tt_robotics.cli.ui import fill
    note = ("changh95/GR00T-N1.6-3B-p150 stalls while loading and never reports ready on this box (p300x2) so far. "
            "A policy that does: tt robotics serve changh95/xvla-base-p150")
    for width in (110, 80, 40):
        lines = fill(note, width, "  · ").splitlines()
        assert lines[0].startswith("  · ") and all(ln.startswith("    ") and ln[4] != " " for ln in lines[1:])
        assert all(len(ln) <= width for ln in lines) and " ".join(ln.strip() for ln in lines) == f"· {note}"
    assert fill(note, 40, "! ", rest="  ").splitlines()[1].startswith("  ") and "changh95/GR00T-N1.6-3B-p150" in fill(note, 20)
    long_path = "/home/someone/.tt-robotics/data/policy/predict-127.0.0.1-20000.json"
    assert fill(f"payload {long_path} kept", 30).splitlines() == ["payload", long_path, "kept"]
    assert fill("short", 80, "   ") == "   short"
    cmd = "tt robotics serve changh95/xvla-base-p150"
    for width in (100, 80, 50, 30):
        lines = fill(note, width, "! ", rest="  ", keep=(cmd,)).splitlines()
        assert any(ln.strip() == cmd or ln.endswith(f" {cmd}") for ln in lines), width
        assert " ".join(ln.strip() for ln in lines) == f"! {note}" and "\0" not in "".join(lines)
