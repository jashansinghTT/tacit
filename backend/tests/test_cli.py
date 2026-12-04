# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The `tt-robotics` command line: version, `serve`, and where it keeps its files."""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
from pathlib import Path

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


def test_help_lists_serve():
    res = runner.invoke(app, ["--help"])
    assert res.exit_code == 0 and "serve" in res.stdout


def test_serve_refuses_a_port_in_use_and_names_the_next_step():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        port = s.getsockname()[1]
        res = runner.invoke(app, ["serve", "--port", str(port)])
    assert res.exit_code == 1
    assert f"Port {port}" in res.stderr and "tt-robotics serve --port" in res.stderr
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
