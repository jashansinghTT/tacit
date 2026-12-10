# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The robot verbs of the `tt-robotics` command line, against the app in-process."""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from tt_robotics.cli import app as cli
from tt_robotics.people import consent
from tt_robotics.storage import new_id, save_skill

pytest.importorskip("tt_robotics_sim")

PROGRAM = [{"op": "pick", "object": "bracket"}, {"op": "place", "target": "left bin"}]
runner = CliRunner()


@pytest.fixture(scope="module")
def client():
    from tt_robotics.app import app
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def wired(client, monkeypatch):
    from tt_robotics.cli import client as cli_client
    monkeypatch.setattr(cli_client, "SESSION", client)
    return client


def _skill() -> str:
    sid = new_id("sk")
    save_skill({"id": sid, "title": "Sort one part", "status": "ready", "steps": [], "robot": {"program": PROGRAM},
                "consent": consent(True, by="the expert"),
                "created_at": "2026-11-30T00:00:00Z"}, create=True)
    return sid


def run(*argv):
    """A robot verb of the reference app: `tt-robotics demo <argv>` (v3 D3)."""
    return runner.invoke(cli, ["demo", *[str(a) for a in argv]])


def test_demo_help_lists_the_robot_verbs():
    out = run("--help").stdout
    for verb in ("task", "dataset", "train", "eval", "export", "deploy", "sim"):
        assert verb in out, verb


def test_the_whole_robot_pipeline_from_the_cli(wired, tmp_path):
    sid = _skill()
    r = run("task", "init", sid, "--json")
    assert r.exit_code == 0, r.output
    assert json.loads(r.stdout)["program"] == PROGRAM
    from tt_robotics_sim import task as T          # DECISIONS 36: four episodes must not depend on luck
    assert wired.put(f"/api/v2/robot/{sid}/task", json=T.v1_spec(PROGRAM, sid)).status_code == 200
    r = run("task", "check", sid, "--episodes", 2)
    assert r.exit_code == 0, r.output
    assert "train" in r.stdout and "95% CI" in r.stdout and "OK" in r.stdout
    assert "Scripted expert per split" in r.stderr                  # the job's log, followed on stderr
    r = run("dataset", "build", sid, "--episodes", 8, "--workers", 2, "--json")   # DART keeps about 5 (DECISIONS 36)
    assert r.exit_code == 0, r.output
    ds = json.loads(r.stdout)                                       # --json: stdout is only the result
    assert ds["lerobot_validated"] and ds["episodes"] == 8
    r = run("train", ds["id"], "--steps", 20, "--seeds", 1, "--batch", 64, "--val-every", 10, "--sim-val-every", 10,
            "--sim-val-episodes", 1)
    assert r.exit_code == 0, r.output
    assert "Best     seed 0 @ step" in r.stdout and "Next:" in r.stdout
    run_id = r.stdout.split("Run      ")[1].split(" ")[0]
    r = run("eval", run_id, "--skill", sid, "--split", "test-id", "--episodes", 2, "--workers", 2, "--baseline", "scripted")
    assert r.exit_code == 0, r.output
    assert "test-id" in r.stdout and "McNemar p" in r.stdout and "simulation only" in r.stdout
    r = run("export", ds["id"], "--format", "lerobot-v21", "--out", tmp_path / "v21")
    assert r.exit_code == 0, r.output
    assert "valid" in r.stdout and (tmp_path / "v21" / "meta" / "episodes_stats.jsonl").exists()


def test_detach_returns_the_job(wired):
    sid = _skill()
    r = run("dataset", "build", sid, "--episodes", 2, "--workers", 1, "--detach")
    assert r.exit_code == 0, r.output
    assert "Job job_" in r.stderr and "logs job_" in r.stderr


def test_unsupported_exits_7_with_the_next_step(wired):
    sid = _skill()
    r = run("dataset", "build", sid, "--cameras", "exterior")
    assert r.exit_code == 7 and "Not supported" in r.stderr and "no cameras" in r.stderr   # with the next step


def test_a_dataset_from_the_experts_motion_needs_their_twin(wired):
    sid = _skill()                                   # processed, but no twin.json
    r = run("dataset", "build", sid, "--source", "human")
    assert r.exit_code == 1 and "no 3D twin" in r.stderr and f"tt robotics demo skill process {sid}" in r.stderr


def test_errors_exit_1(wired):
    r = run("dataset", "inspect", "ds_nothere00")
    assert r.exit_code == 1 and "no dataset" in r.stderr


def test_no_app_says_how_to_start_it(monkeypatch, tmp_path):
    monkeypatch.setenv("TT_ROBOTICS_URL", "http://127.0.0.1:9")
    monkeypatch.setattr("tt_robotics.config.RUN_DIR", tmp_path)          # no run/app.json
    r = run("dataset", "inspect", "ds_any")
    assert r.exit_code == 1 and "not running" in r.stderr and "tt-robotics demo up" in r.stderr


def test_deploy_status_when_nothing_is_deployed(wired, monkeypatch, tmp_path):
    monkeypatch.setattr("tt_robotics.robot.deploy.state_path", lambda: tmp_path / "deploy.json")
    r = run("deploy", "--status")
    assert r.exit_code == 0 and "Nothing is deployed" in r.stdout
    r = run("deploy")
    assert r.exit_code == 2 and "Name the run" in r.stderr
    r = run("deploy", "tr_0000", "--soak", "soon")
    assert r.exit_code == 2 and "duration" in r.stderr


def test_an_unprocessed_skill_says_what_to_run_first(wired):
    sid = new_id("sk")
    save_skill({"id": sid, "title": "Not processed", "status": "draft", "steps": [], "robot": {},
                "created_at": "2026-11-30T00:00:00Z"}, create=True)
    r = run("task", "check", sid)
    assert r.exit_code == 1 and "skill process" in r.stderr


def test_sim_check_against_a_running_bridge(tmp_path):
    pytest.importorskip("zmq")
    import threading

    from tt_robotics_sim import task as T
    from tt_robotics_sim.bridge.server import BridgeServer

    srv = BridgeServer(T.v1_spec(PROGRAM), "tcp://127.0.0.1:0")
    th = threading.Thread(target=srv.serve_forever, kwargs={"poll_ms": 50}, daemon=True)
    th.start()
    try:
        r = run("sim", "check", "--endpoint", srv.endpoint, "--steps", 5)
        assert r.exit_code == 0, r.output
        assert "obs float32[25]" in r.stdout and "OK" in r.stdout
        r = run("sim", "check", "--endpoint", srv.endpoint, "--steps", 3, "--json")
        assert json.loads(r.stdout)["steps"] == 3
    finally:
        srv.close()
        th.join(timeout=5)
    r = run("sim", "check", "--endpoint", "tcp://127.0.0.1:9", "--timeout", 0.3)
    assert r.exit_code == 1 and "no reply" in r.stderr


def test_sim_verbs_without_pyzmq_exit_7(monkeypatch):
    import importlib.util
    real = importlib.util.find_spec
    monkeypatch.setattr("importlib.util.find_spec", lambda name, *a: None if name == "zmq" else real(name, *a))
    r = run("sim", "check", "--endpoint", "tcp://127.0.0.1:9")
    assert r.exit_code == 7 and "pyzmq" in r.stderr
