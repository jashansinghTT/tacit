# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`sim --checkpoint` (DEVSTACK-680.5): which checkpoint a reference names, and a playback through the player's event
protocol (a fake player here; the real one runs in the tool's environment)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import typer
from tt_robotics.cli import simulate as sim_cli
from tt_robotics.cli.ui import Failure
from tt_robotics.robotics import sim
from tt_robotics.robotics.train import tool
from typer.testing import CliRunner

FIXTURES = Path(__file__).parent / "fixtures"
WIDE = {"COLUMNS": "300"}


def _app() -> typer.Typer:
    app = typer.Typer()

    @app.callback()
    def _main() -> None:
        pass

    sim_cli.register(app)
    return app


@pytest.fixture()
def home(tmp_path, monkeypatch):
    """A scratch home with an "installed" tool whose interpreter is this Python, a finished cart-pole run, and the fake player."""
    from tt_robotics import config

    monkeypatch.setattr(config, "HOME", tmp_path / "home")
    monkeypatch.setattr(config, "DATA", tmp_path / "home" / "data")
    root = tool.tool_dir()
    (root / "venv" / "bin").mkdir(parents=True)
    py = root / "venv" / "bin" / "python"
    py.write_text(f'#!/bin/sh\n[ "$1" = "-I" ] && shift\nexec "{sys.executable}" "$@"\n')
    py.chmod(0o755)
    comps = {c: {"pins": tool._pins_key(c)} for c in tool.COMPONENTS}
    (root / "install.json").write_text(json.dumps({"commit": tool.COMMIT, "components": comps}))
    run = config.DATA / "train" / "tr_20261210-181611-cartpole"
    run.mkdir(parents=True)
    for i in (0, 50, 99):
        (run / f"model_{i}.pt").write_text("x")
    (run / "run.json").write_text(json.dumps({"id": run.name, "task": "cartpole", "state": "done", "where": "the CPU",
                                              "checkpoint": str(run / "model_99.pt")}))
    monkeypatch.setattr(sim, "PLAYER", FIXTURES / "fake_player.py")
    return run


def test_a_checkpoint_is_named_by_run_id_run_directory_or_file(home, tmp_path):
    assert sim.resolve_checkpoint(home.name)[:2] == (home / "model_99.pt", "cartpole")
    assert sim.resolve_checkpoint(str(home))[:2] == (home / "model_99.pt", "cartpole")
    assert sim.resolve_checkpoint(str(home / "model_50.pt"))[:2] == (home / "model_50.pt", "cartpole")
    loose = tmp_path / "model_7.pt"
    loose.write_text("x")
    assert sim.resolve_checkpoint(str(loose), "pendulum")[:2] == (loose, "pendulum")


@pytest.mark.parametrize("ref, task, words", [
    ("tr_nope", None, "No checkpoint 'tr_nope'"),
    ("LOOSE", None, "Which task is"),
    ("RUN", "pendulum", "was trained on cartpole, not pendulum"),
    ("EMPTY", None, "No checkpoint in"),
])
def test_a_checkpoint_that_cannot_be_played_is_refused(home, tmp_path, ref, task, words):
    loose = tmp_path / "model_1.pt"
    loose.write_text("x")
    (tmp_path / "empty").mkdir()
    ref = {"LOOSE": str(loose), "RUN": str(home), "EMPTY": str(tmp_path / "empty")}.get(ref, ref)
    with pytest.raises(Failure) as e:
        sim.resolve_checkpoint(ref, task)
    assert e.value.code == 2 and words in e.value.cause


def test_sim_checkpoint_plays_measures_and_films(home):
    r = CliRunner().invoke(_app(), ["sim", "--checkpoint", home.name, "--episodes", "8", "--json"], env=WIDE)
    assert r.exit_code == 0, r.stderr
    res = json.loads(r.stdout)
    assert (res["kind"], res["task"], res["state"], res["run"], res["episodes"]) == ("checkpoint", "cartpole", "done", home.name, 8)
    assert res["checkpoint"] == str(home / "model_99.pt") and "CPU" in res["where"]
    assert res["check"] == {"rule": "the pole stays up for the whole 500-step episode", "passed": 8, "of": 8}
    assert "check" not in res["metrics"] and Path(res["video"]).exists() and Path(res["video"]).name == "cartpole.mp4"
    assert res["video_url"] == f"/api/robotics/sim/{res['id']}/video"
    assert json.loads((Path(res["dir"]) / "result.json").read_text()) == res
    assert "task check: 8/8" in r.stderr and "cartpole.mp4" in r.stderr
    assert "fake player: loading" in (Path(res["dir"]) / "sim.log").read_text()


def test_a_failed_playback_is_a_card_and_a_failed_result(home, monkeypatch):
    monkeypatch.setenv("FAKE_PLAYER_FAIL", "1")
    r = CliRunner().invoke(_app(), ["sim", "--checkpoint", home.name, "--no-video", "--json"], env=WIDE)
    assert r.exit_code == 1
    assert json.loads(r.stdout)["ok"] is False
    assert "Playing cartpole failed" in r.stderr and "size mismatch for actor" in r.stderr


def test_sim_takes_one_thing_at_a_time(home):
    r = CliRunner().invoke(_app(), ["sim", "http://127.0.0.1:1", "--checkpoint", "tr_x"], env=WIDE)
    assert r.exit_code == 2 and "Simulate one thing at a time" in r.stderr


def test_post_sim_checks_the_checkpoint_then_runs_the_command(home, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from tt_robotics import jobs
    from tt_robotics.robotics.sim import api

    app = FastAPI()
    app.include_router(api.router)
    c = TestClient(app)
    started = []
    monkeypatch.setattr(jobs, "run_command", lambda argv, kind: started.append((argv, kind)) or {"id": "job_2"}, raising=False)
    r = c.post("/api/robotics/sim", json={"checkpoint": home.name, "episodes": 8})
    assert r.status_code == 200 and r.json() == {"job": {"id": "job_2"}}
    assert started == [(["tt", "robotics", "sim", "--checkpoint", home.name, "--episodes", "8", "--json"], "sim")]
    assert c.post("/api/robotics/sim", json={"checkpoint": "tr_nope"}).status_code == 400
    assert len(started) == 1


@pytest.fixture()
def bridge():
    """Something listening where the environment server would (the fake player answers for it)."""
    import socket

    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(4)
    yield f"tcp://127.0.0.1:{srv.getsockname()[1]}"
    srv.close()


def test_sim_env_checks_an_environment_over_the_bridge(home, monkeypatch, bridge):
    r = CliRunner().invoke(_app(), ["sim", "--env", bridge, "--steps", "20", "--json"], env=WIDE)
    assert r.exit_code == 0, r.stderr
    res = json.loads(r.stdout)
    assert (res["kind"], res["endpoint"], res["state"]) == ("bridge", bridge, "done")
    assert res["metrics"]["steps"] == 20 and res["metrics"]["num_envs"] == 2048
    assert "answers" in r.stderr and "2048 environments, 12 actions" in r.stderr and "ready for `train --env`" in r.stderr
    monkeypatch.setenv("FAKE_BRIDGE_BAD", "1")
    r = CliRunner().invoke(_app(), ["sim", "--env", bridge], env=WIDE)
    assert r.exit_code == 1 and "did not pass" in r.stderr and "not finite" in r.stderr
    r = CliRunner().invoke(_app(), ["sim", "--env", "gpu-host:5555"], env=WIDE)
    assert r.exit_code == 2 and "Not a bridge address" in r.stderr


def test_sim_env_with_nothing_listening_says_so_at_once(home, monkeypatch, bridge):
    """Nate's QB2 test, finding 20: with nothing listening, `sim --env` waited 30 s and then showed traceback lines in
    its card. A refused connection is said before the tool installs or the player starts."""
    import time
    closed = bridge.rsplit(":", 1)[0] + ":1"                               # nothing listens on port 1
    monkeypatch.setattr(tool, "ensure", lambda *a, **k: pytest.fail("installed the tool for an address nothing serves"))
    t0 = time.monotonic()
    r = CliRunner().invoke(_app(), ["sim", "--env", closed, "--json"], env=WIDE)
    err = json.loads(r.stdout)["error"]
    assert r.exit_code == 1 and time.monotonic() - t0 < 5
    assert err["cause"] == f"No environment answers at {closed}" and err["detail"] == "Nothing listens on 127.0.0.1:1."
    assert "Traceback" not in r.output and not list(sim.sims_dir().glob("sim_*-bridge"))   # no player ran


def test_a_card_shows_the_log_s_last_words_not_a_traceback():
    lines = ["loading", "Traceback (most recent call last):", '  File "player.py", line 165, in main',
             "    env = RemoteVecEnv(spec['endpoint'])", "TimeoutError: no reply to 'info' within 30 s"]
    assert sim.evidence(lines, "no reply to 'info' within 30 s") == "loading"
    assert sim.evidence(lines, "the player exited with 1") == "loading\nTimeoutError: no reply to 'info' within 30 s"


def test_get_video_serves_a_playbacks_mp4_and_nothing_else(home, tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from tt_robotics.robotics.sim import api

    r = CliRunner().invoke(_app(), ["sim", "--checkpoint", home.name, "--json"], env=WIDE)
    res = json.loads(r.stdout)
    app = FastAPI()
    app.include_router(api.router)
    c = TestClient(app)
    got = c.get(res["video_url"])
    assert got.status_code == 200 and got.headers["content-type"] == "video/mp4" and got.content == Path(res["video"]).read_bytes()
    outside = tmp_path / "secret.mp4"
    outside.write_bytes(b"x")
    d = sim.sims_dir() / "sim_20261210-000000-cartpole"
    d.mkdir(parents=True)
    (d / "result.json").write_text(json.dumps({"video": str(outside)}))
    assert c.get("/api/robotics/sim/sim_20261210-000000-cartpole/video").status_code == 404    # not in the result's directory
    (d / "result.json").write_text(json.dumps({"video": None}))
    assert c.get("/api/robotics/sim/sim_20261210-000000-cartpole/video").status_code == 404
    assert c.get("/api/robotics/sim/nope/video").status_code == 404


# ------------------------------------------------------------------------------- a served policy in the loop (685)
@pytest.fixture()
def stub_policy():
    """A policy server on the contract (no cameras, the scene's obs, TCP moves that stay put); `state` tweaks it."""
    import http.server
    import threading

    state = {"groups": {"obs": 25}, "predict_status": 200}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, doc):
            body = json.dumps(doc).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/health":
                self._send(200, {"status": "ok", "model": "stub", "device": "cpu"})
            elif self.path == "/info":
                self._send(200, {"model": "Stub policy", "name": "stub", "inputs": {
                    "cameras": [], "frames_per_camera": 1, "fps": 30, "state_groups": state["groups"],
                    "action_groups": {"tcp_delta": 3, "yaw_delta": 1, "gripper": 1}, "action_horizon": 10}})
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if state["predict_status"] != 200:
                return self._send(state["predict_status"], {"error": "boom"})
            self._send(200, {"actions": {"tcp_delta": [[0.0, 0.0, 0.0]] * 10, "yaw_delta": [0.0] * 10, "gripper": [0.0] * 10},
                             "action_horizon": 10, "timing_ms": {"total": 1.0, "device": 0.5}})

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}", state
    srv.shutdown()


def test_sim_model_runs_a_served_policy_as_a_smoke_test(home, stub_policy):
    url, _ = stub_policy
    r = CliRunner().invoke(_app(), ["sim", url, "--seconds", "1", "--json"], env=WIDE)
    assert r.exit_code == 0, r.stderr
    res = json.loads(r.stdout)
    assert (res["kind"], res["state"], res["policy"], res["device"], res["endpoint"]) == ("policy", "done", "Stub policy", "cpu", url)
    ep = res["runs"][0]
    assert res["metrics"]["episodes"] == len(res["runs"]) and all(isinstance(v, (int, float)) for v in res["metrics"].values())
    assert (ep["steps"], ep["of"], ep["holds"], ep["error"]) == (30, 30, 0, None) and ep["answered"] >= 5
    assert res["smoke_test"] is True and res["check"] is None and ep["success"] is None and "no task check" in res["notes"][0]
    assert Path(res["video"]).exists() and res["video_url"] == f"/api/robotics/sim/{res['id']}/video"
    assert res["program"][0]["op"] == "pick"                                     # the default scene: one pick and place
    assert "a smoke test: no task check" in r.stderr and "1/1" not in r.stderr


def test_with_a_task_check_the_loop_says_whether_the_task_was_done(home, stub_policy):
    url, _ = stub_policy
    r = CliRunner().invoke(_app(), ["sim", url, "--seconds", "1", "--task-check", "--no-video", "--json"], env=WIDE)
    assert r.exit_code == 0, r.stderr
    res = json.loads(r.stdout)
    assert res["smoke_test"] is False and res["notes"] == [] and res["video"] is None
    assert res["check"] == {"rule": "the program's tasks are done: every object in its target at the end", "passed": 0, "of": 1}
    assert "task check: 0/1 objects in their targets — not done" in r.stderr     # an arm that stays put does nothing


def test_a_policy_the_scene_cannot_feed_is_refused_with_exit_7(home, stub_policy):
    url, state = stub_policy
    state["groups"] = {"proprio": 20}
    r = CliRunner().invoke(_app(), ["sim", url, "--json"], env=WIDE)
    assert r.exit_code == 7 and "needs what the simulated scene cannot give" in r.stderr and "'proprio'" in r.stderr


def test_a_server_that_stops_answering_fails_the_loop_with_a_card(home, stub_policy):
    url, state = stub_policy
    state["predict_status"] = 500
    r = CliRunner().invoke(_app(), ["sim", url, "--seconds", "2", "--sync", "--no-video", "--json"], env=WIDE)
    assert r.exit_code == 1 and "The loop with Stub policy failed" in r.stderr and "5 queries in a row failed" in r.stderr
    assert json.loads(r.stdout)["ok"] is False


def test_sim_without_a_policy_running_says_so(home, monkeypatch):
    from tt_robotics.robotics.policy import client as pc

    def none(model):
        raise pc.NoPolicy("no robotics policy is running")

    monkeypatch.setattr(pc, "target", none)
    r = CliRunner().invoke(_app(), ["sim"], env=WIDE)
    assert r.exit_code == 1 and "No robotics policy is running" in r.stderr


def test_post_sim_runs_the_loop_for_a_served_policy(home, stub_policy, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from tt_robotics import jobs
    from tt_robotics.robotics.policy import client as pc
    from tt_robotics.robotics.sim import api

    url, _ = stub_policy
    app = FastAPI()
    app.include_router(api.router)
    c = TestClient(app)
    started = []
    monkeypatch.setattr(jobs, "run_command", lambda argv, kind: started.append((argv, kind)) or {"id": "job_3"}, raising=False)
    r = c.post("/api/robotics/sim", json={"model": url, "task_check": True, "episodes": 2})
    assert r.status_code == 200 and started == [(["tt", "robotics", "sim", url, "--episodes", "2", "--task-check", "--json"], "sim")]
    assert c.post("/api/robotics/sim", json={"model": url, "checkpoint": "tr_x"}).status_code == 400

    def none(model):
        raise pc.NoPolicy("no robotics policy is running")

    monkeypatch.setattr(pc, "target", none)
    assert c.post("/api/robotics/sim", json={}).json()["error"]["code"] == "no_policy" and len(started) == 1
