# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt-robotics up | down | status` as docs/LIFECYCLE.md describes them: a chosen port, the pid and port records, a
clean shutdown, and JSON on stdout with progress on stderr. A fake box stands in for the chips; one test runs the real
app as a child process."""
from __future__ import annotations

import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request

from fakebox import FakeBox
from rich.console import Console
from typer.testing import CliRunner

from tt_robotics import board, config, stack
from tt_robotics.cli import app
from tt_robotics.cli.ui import Ui

TT = "/opt/tt/bin/tt-model"
GROUPS = ("vision", "speech", "llm", "gr00t")


def quiet_ui() -> Ui:
    return Ui(Console(file=open("/dev/null", "w"), width=200))


def serving_box() -> FakeBox:
    """Every model group already runs (reused), so `up` only has the app left to start."""
    box = FakeBox()
    for g in GROUPS:
        box.running(g)
    return box


def up(box: FakeBox, **kw):
    return stack.up(box.recipe, quiet_ui(), box=box, tt_model=TT, poll=0, wait=0.2, setup=lambda ui: None,
                    build_vision=lambda g, ui: None, **kw)


def read_app_json() -> dict:
    return json.loads((config.RUN_DIR / "app.json").read_text())


# ------------------------------------------------------------------------------------------------ the port
def test_up_on_a_chosen_port_records_the_pid_and_the_port_and_status_agrees():
    box = serving_box()
    out = up(box, port=18720)
    assert out["url"] == "http://127.0.0.1:18720" and out["already_running"] is False
    rec = read_app_json()
    assert rec["port"] == 18720 and rec["url"] == "http://127.0.0.1:18720" and rec["pid"] in box.procs
    assert stack.read_state()["app"] == {"started_by_tt_robotics": True, "pid": rec["pid"], "port": 18720, "url": "http://127.0.0.1:18720"}
    status = stack.status(box.recipe, box)
    assert status["app"] == {"running": True, "pid": rec["pid"], "url": "http://127.0.0.1:18720", "healthy": True,
                             "version": "2.1.0b1", "home": str(config.HOME), "elsewhere": []}
    assert status["ready"] is True


def test_a_second_up_keeps_the_running_app_and_its_port():
    box = serving_box()
    first = up(box, port=18721)
    second = up(box)
    assert second["already_running"] is True and second["url"] == first["url"] == "http://127.0.0.1:18721"
    assert len(box.procs) == 1


def test_up_json_is_one_object_on_stdout_and_the_progress_goes_to_stderr(monkeypatch):
    from tt_robotics import steps
    box = serving_box()
    monkeypatch.setattr(board, "Box", lambda: box)
    monkeypatch.setattr(steps, "setup_state", lambda: {"done": True, "summary": ""})
    res = CliRunner().invoke(app, ["demo", "up", "--port", "18722", "--json"], env={"COLUMNS": "200"})
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)                     # the whole of stdout is this one object
    assert set(out) == {"ok", "already_running", "url", "started", "reused"}
    assert out["ok"] is True and out["url"] == "http://127.0.0.1:18722" and out["started"] == [] and sorted(out["reused"]) == sorted(GROUPS)
    assert "The reference app is running: http://127.0.0.1:18722" in res.stderr and "not a product" in res.stderr
    assert "HaMeR/MANO and VGGT: non-commercial" in res.stderr


# ---------------------------------------------------------------------------------------------- the status
def test_status_json_has_the_documented_keys_and_follows_up_and_down(monkeypatch):
    from tt_robotics import steps
    box = serving_box()
    monkeypatch.setattr(board, "Box", lambda: box)
    monkeypatch.setattr(steps, "setup_state", lambda: {"done": True, "summary": ""})
    runner = CliRunner()

    def status() -> dict:
        res = runner.invoke(app, ["demo", "status", "--json"])
        assert res.exit_code == 0 and res.stderr == ""      # also when nothing runs
        return json.loads(res.stdout)

    before = status()
    assert set(before) == {"version", "home", "recipe", "ready", "degraded", "docker", "app", "groups"}
    assert before["ready"] is False and before["app"] == {"running": False, "pid": None, "url": None, "healthy": False, "version": None, "home": None, "elsewhere": []}

    assert runner.invoke(app, ["demo", "up", "--port", "18723", "--json"]).exit_code == 0
    running = status()
    assert running["ready"] is True and running["app"]["url"] == "http://127.0.0.1:18723" and running["app"]["healthy"] is True
    assert [g["name"] for g in running["groups"]] == list(GROUPS)
    assert {"name", "title", "bundle", "state", "chips", "container", "optional", "started_by_tt_robotics", "members"} <= set(running["groups"][0])

    res = runner.invoke(app, ["demo", "down", "--json"])
    assert res.exit_code == 0
    down = json.loads(res.stdout)
    assert set(down) == {"ok", "app", "stopped", "left_running", "gone"} and down["app"] == "stopped"
    assert sorted(down["left_running"]) == sorted(GROUPS)     # the groups were already running: down leaves them
    after = status()
    assert after["ready"] is False and after["app"] == {"running": False, "pid": None, "url": None, "healthy": False, "version": None, "home": None, "elsewhere": []}
    assert not (config.RUN_DIR / "app.json").exists()


# ------------------------------------------------------------------------------------- the clean shutdown
def test_down_removes_a_stale_app_record_without_signalling_anything():
    box = serving_box()
    stack.write_state({"recipe": "default", "groups": {}, "app": {"started_by_tt_robotics": True, "pid": 424242}})
    config.RUN_DIR.mkdir(parents=True, exist_ok=True)
    (config.RUN_DIR / "app.json").write_text(json.dumps({"pid": 424242, "url": "http://127.0.0.1:8710"}))
    out = stack.down(box.recipe, quiet_ui(), box=box, tt_model=TT)
    assert out["app"] == "not running (stale app.json removed)" and not (config.RUN_DIR / "app.json").exists()


class StubbornBox(FakeBox):
    """An app that ignores SIGTERM."""

    def __init__(self):
        super().__init__()
        self.signals: list[int] = []

    def kill(self, pid, sig=signal.SIGTERM):
        if sig != 0:
            self.signals.append(sig)
        if sig == signal.SIGTERM:
            return True
        return super().kill(pid, sig)


def test_down_asks_first_and_kills_only_an_app_that_ignores_the_request():
    box = StubbornBox()
    pid = box.app_up(18724)
    config.RUN_DIR.mkdir(parents=True, exist_ok=True)
    (config.RUN_DIR / "app.json").write_text(json.dumps({"pid": pid, "url": "http://127.0.0.1:18724"}))
    assert stack.stop_app(box, wait=0.3) == "stopped"
    assert box.signals == [signal.SIGTERM, signal.SIGKILL] and pid not in box.procs

    polite = FakeBox()
    pid = polite.app_up(18725)
    (config.RUN_DIR / "app.json").write_text(json.dumps({"pid": pid, "url": "http://127.0.0.1:18725"}))
    assert stack.stop_app(polite, wait=0.3) == "stopped" and pid not in polite.procs


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_a_real_app_records_its_pid_and_port_and_removes_them_on_sigterm(tmp_path):
    """The app itself, started the way `up` starts it, on a port of the caller's choosing (no models, no chips)."""
    port = _free_port()
    env = {k: v for k, v in os.environ.items() if not k.startswith(("TT_ROBOTICS_", "TACIT_"))}
    env.update(TT_ROBOTICS_HOME=str(tmp_path), TT_ROBOTICS_SEED="0", TT_ROBOTICS_LOG="WARNING")
    log = (tmp_path / "app.out").open("w")
    proc = subprocess.Popen([sys.executable, "-m", "tt_robotics.cli", "demo", "serve", "--port", str(port)], env=env, stdout=log, stderr=log)
    record = tmp_path / "run" / "app.json"
    try:
        deadline = time.monotonic() + 90
        health = None
        while time.monotonic() < deadline and health is None and proc.poll() is None:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=2) as r:
                    health = json.loads(r.read())
            except OSError:
                time.sleep(0.5)
        assert health and health["ok"] is True, (tmp_path / "app.out").read_text()[-600:]
        rec = json.loads(record.read_text())
        assert rec["pid"] == proc.pid == health["pid"] and rec["port"] == port and rec["url"] == f"http://127.0.0.1:{port}"
        assert rec["home"] == str(tmp_path) == health["home"]

        proc.send_signal(signal.SIGTERM)
        proc.wait(timeout=20)                                    # a clean exit, inside the 5 s graceful window plus start-up of the signal
        assert not record.exists()
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=1)
            raise AssertionError("the port still answers")
        except OSError:
            pass
    finally:
        if proc.poll() is None:
            proc.kill()
        log.close()
