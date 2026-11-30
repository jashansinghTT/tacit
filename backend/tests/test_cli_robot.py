"""The robot verbs of the `tacit` command line, against the app in-process."""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from tacit.cli import app as cli
from tacit.storage import new_id, save_skill

pytest.importorskip("tacit_sim")

PROGRAM = [{"op": "pick", "object": "bracket"}, {"op": "place", "target": "left bin"}]
runner = CliRunner()


class _Shared:
    """The module's TestClient behind the CLI's `with _client() as c:`."""

    def __init__(self, client):
        self.client = client

    def __enter__(self):
        return self.client

    def __exit__(self, *exc):
        return False


@pytest.fixture(scope="module")
def client():
    from tacit.app import app
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def wired(client, monkeypatch):
    from tacit.cli import robot
    monkeypatch.setattr(robot, "_client", lambda: _Shared(client))
    return client


def _skill() -> str:
    sid = new_id("sk")
    save_skill({"id": sid, "title": "Sort one part", "status": "ready", "steps": [], "robot": {"program": PROGRAM},
                "created_at": "2026-11-30T00:00:00Z"}, create=True)
    return sid


def run(*argv):
    return runner.invoke(cli, [str(a) for a in argv])


def test_help_lists_the_robot_verbs():
    out = run("--help").stdout
    for verb in ("task", "dataset", "train", "eval", "export", "deploy", "sim"):
        assert verb in out, verb


def test_the_whole_robot_pipeline_from_the_cli(wired, tmp_path):
    sid = _skill()
    r = run("task", "init", sid, "--json")
    assert r.exit_code == 0, r.output
    assert json.loads(r.stdout)["program"] == PROGRAM
    r = run("task", "check", sid, "--episodes", 2)
    assert r.exit_code == 0, r.output
    assert "train" in r.stdout and "95% CI" in r.stdout and "OK" in r.stdout
    assert "Scripted expert per split" in r.stderr                  # the job's log, followed on stderr
    r = run("dataset", "build", sid, "--episodes", 4, "--workers", 2, "--json")
    assert r.exit_code == 0, r.output
    ds = json.loads(r.stdout)                                       # --json: stdout is only the result
    assert ds["lerobot_validated"] and ds["episodes"] == 4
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
    assert "Job      job_" in r.stdout and "logs job_" in r.stdout


def test_unsupported_exits_7_with_the_next_step(wired):
    sid = _skill()
    r = run("dataset", "build", sid, "--source", "human")
    assert r.exit_code == 7 and "Next:" in r.stderr
    r = run("sim", "serve")
    assert r.exit_code == 7


def test_errors_exit_1(wired):
    r = run("dataset", "inspect", "ds_nothere00")
    assert r.exit_code == 1 and "no dataset" in r.stderr


def test_no_app_says_how_to_start_it(monkeypatch, tmp_path):
    monkeypatch.setenv("TACIT_URL", "http://127.0.0.1:9")
    monkeypatch.setattr("tacit.config.RUN_DIR", tmp_path)          # no run/app.json
    r = run("dataset", "inspect", "ds_any")
    assert r.exit_code == 1 and "not answering" in r.stderr and "tacit up" in r.stderr


def test_deploy_status_when_nothing_is_deployed(wired, monkeypatch, tmp_path):
    monkeypatch.setattr("tacit.robot.deploy.state_path", lambda: tmp_path / "deploy.json")
    r = run("deploy", "--status")
    assert r.exit_code == 0 and "Nothing is deployed" in r.stdout
    r = run("deploy")
    assert r.exit_code == 2 and "Name the run" in r.stderr
    r = run("deploy", "tr_0000", "--soak", "soon")
    assert r.exit_code == 2 and "duration" in r.stderr
