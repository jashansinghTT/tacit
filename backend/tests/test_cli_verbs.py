"""The pipeline verbs against the real app (models mocked): `skill`, `jobs`, `logs`, `cancel`, `audit`,
`lesson`, `open`, the app lookup order (DECISIONS 19), failure cards and clean `--json` stdout."""
from __future__ import annotations

import json

import pytest
from test_api import _video, api  # noqa: F401

from tacit import config, jobs
from tacit.cli import app, client
from typer.testing import CliRunner

runner = CliRunner()
WIDE = {"COLUMNS": "200"}


@pytest.fixture()
def cli(api, monkeypatch):  # noqa: F811
    """The CLI talking to the test app."""
    monkeypatch.setattr(client, "SESSION", api)
    return lambda *args, **kw: runner.invoke(app, list(args), env={**WIDE, **kw.pop("env", {})}, **kw)


def test_the_app_is_found_by_tacit_url_then_app_json_then_the_default(monkeypatch):
    monkeypatch.delenv("TACIT_URL", raising=False)
    (config.RUN_DIR / "app.json").unlink(missing_ok=True)
    assert client.app_url() == "http://127.0.0.1:8710"
    config.RUN_DIR.mkdir(parents=True, exist_ok=True)
    (config.RUN_DIR / "app.json").write_text(json.dumps({"url": "http://127.0.0.1:8799"}))
    assert client.app_url() == "http://127.0.0.1:8799"
    monkeypatch.setenv("TACIT_URL", "http://10.0.0.5:9000/")
    assert client.app_url() == "http://10.0.0.5:9000"
    (config.RUN_DIR / "app.json").unlink()


def test_an_app_that_is_not_running_is_a_card_with_the_way_to_start_it(monkeypatch):
    monkeypatch.setenv("TACIT_URL", "http://127.0.0.1:9")   # discard port: nothing answers
    res = runner.invoke(app, ["jobs", "--json"], env=WIDE)
    assert res.exit_code == 1
    assert json.loads(res.stdout)["error"]["cause"] == "Tacit is not running at http://127.0.0.1:9"
    assert "Start it: tacit up" in res.stderr
    res = runner.invoke(app, ["jobs"], env={**WIDE, "TACIT_FRONTEND": "tt"})
    assert "Start it: tt launch tacit" in res.stderr and "tt tacit …" in res.stderr


def test_skill_ingest_uploads_processes_and_follows_the_job(cli, tmp_path):
    clip = tmp_path / "check candle jars.mp4"
    _video(clip)
    res = cli("skill", "ingest", str(clip), "--title", "Check candle jars", "--json")
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)   # stdout holds only the JSON
    sid = out["skill_id"]
    assert out["ok"] and out["command"] == f"tt tacit skill process {sid}" and out["job"]["status"] == "done"
    assert out["skill"]["status"] == "ready" and out["skill"]["title"] == "Check candle jars"   # --title is kept
    assert "Uploading check candle jars.mp4 (" in res.stderr and f"Processing {sid}" in res.stderr
    assert "▸ Decode the video" in res.stderr and "✓ Ready" in res.stderr
    assert f"Skill {sid} is ready: " in res.stderr and f"Next: tacit task init {sid}" in res.stderr

    listed = cli("skill", "list", "--json")
    assert any(s["id"] == sid for s in json.loads(listed.stdout))
    shown = cli("skill", "show", sid)
    assert shown.exit_code == 0 and sid in shown.stdout and "3D check" in shown.stdout

    jl = cli("jobs", "--skill", sid)
    assert jl.exit_code == 0 and "JOB" in jl.stdout and f"tt tacit skill process {sid}" in jl.stdout
    jid = out["job_id"]
    logs = cli("logs", jid)
    assert logs.exit_code == 0 and "▸ Decode the video" in logs.stdout and logs.stderr == ""   # `> file` keeps it
    page = json.loads(cli("logs", jid, "--json", "--after", "2").stdout)
    assert page["lines"][0]["n"] == 3
    followed = cli("logs", jid, "--follow")
    assert followed.exit_code == 0 and f"Job {jid} done." in followed.stderr and "✓ Ready" in followed.stdout

    again = cli("cancel", jid, "--json")
    assert again.exit_code == 1 and json.loads(again.stdout)["error"]["cause"] == f"job {jid} is already done"


def test_ingest_refuses_a_missing_or_non_video_file_before_uploading(cli, tmp_path):
    res = cli("skill", "ingest", str(tmp_path / "nope.mp4"))
    assert res.exit_code == 1 and "No video at" in res.stderr and "Nothing was uploaded." in res.stderr
    (tmp_path / "notes.txt").write_text("x")
    res = cli("skill", "ingest", str(tmp_path / "notes.txt"))
    assert res.exit_code == 1 and "notes.txt is not a video Tacit reads" in res.stderr


def test_a_failed_job_ends_in_its_failure_card_and_exit_1(cli, monkeypatch):
    monkeypatch.setattr(jobs, "FAULT_KINDS", frozenset({"process"}))
    r = client.call("POST", "/api/skills", json={"source": "sample", "sample_id": "smp_unit"})
    res = cli("skill", "process", r["skill_id"], "--json")
    assert res.exit_code == 1
    err = json.loads(res.stdout)["error"]
    assert err["cause"] == "injected fault (TACIT_FAULT)" and err["consequence"].startswith("The job stopped at “Decode the video”")
    assert "✗ injected fault (TACIT_FAULT)" in res.stderr and "Run it again: tt tacit skill process" in res.stderr


def test_detach_returns_at_once_with_the_follow_command(cli):
    r = client.call("POST", "/api/skills", json={"source": "sample", "sample_id": "smp_unit"})
    res = cli("skill", "process", r["skill_id"], "--detach")
    assert res.exit_code == 0 and "Follow it: tacit logs job_" in res.stderr
    jid = res.stderr.split("Job ", 1)[1].split(":", 1)[0]
    cli("cancel", jid)


def test_lessons_audits_and_open(cli):
    assert cli("lesson", "list", "--json").exit_code == 0
    r = client.call("POST", "/api/skills", json={"source": "sample", "sample_id": "smp_unit"})
    res = cli("audit", "show", r["skill_id"])
    assert res.exit_code == 0 and "No audits yet." in res.stdout
    res = cli("open")
    assert res.exit_code == 0 and res.stdout.strip() == client.app_url() and "Tacit 2.0.0b1" in res.stderr


def test_an_unknown_job_is_a_card_not_a_traceback(cli):
    res = cli("logs", "job_nope0000")
    assert res.exit_code == 1 and "no job job_nope0000" in res.stderr and "Traceback" not in res.stderr


# ------------------------------------------------------------------------------------------- run
@pytest.fixture()
def pipeline(monkeypatch):
    """A fake app for `tacit run`: records each job it starts, in order."""
    from tacit.cli import verbs
    started, check = [], {"ok": True, "splits": {}}

    def fake_start(path, ui, *, detach=False, quiet=False, **kw):
        started.append((path, kw.get("json")))
        if path.endswith("/task/check"):
            return {"job_id": "job_c"}, {"status": "done", "result": check}
        if path.endswith("/datasets"):
            return {"job_id": "job_d", "dataset_id": "ds_8k2m"}, {"status": "done"}
        if path.endswith("/train"):
            return {"job_id": "job_t", "run_id": "tr_9x"}, {"status": "done"}
        if path.endswith("/evals"):
            return {"job_id": "job_e", "eval_id": "ev_1"}, {"status": "done"}
        return {"job_id": "job_p"}, {"status": "done"}

    def fake_call(method, path, **kw):
        if path.startswith("/api/skills/"):
            return {"id": path.rsplit("/", 1)[1], "status": "ready", "title": "Sort parts", "steps": [{}] * 6,
                    "verification": {"status": "verified", "score": 0.92}}
        if path == "/api/v2/robot/evals/ev_1":
            return {"id": "ev_1", "target": "tr_9x", "baseline": "scripted",
                    "splits": [{"name": "test_id", "n": 100, "k": 97, "rate": 0.97, "ci": [0.915, 0.990], "baseline": None,
                                "paired": None, "failures": {}}]}
        raise AssertionError(f"unexpected call {method} {path}")

    monkeypatch.setattr(verbs, "start", fake_start)
    monkeypatch.setattr(verbs, "call", fake_call)
    monkeypatch.setattr(verbs, "_upload", lambda video, ui, **kw: "sk_fromvid")
    return {"started": started, "check": check}


def test_run_takes_a_ready_skill_through_every_robot_stage_with_its_commands(pipeline):
    res = runner.invoke(app, ["run", "sk_ab12", "--preset", "quick", "--json"], env=WIDE)
    assert res.exit_code == 0, res.stderr
    assert [p for p, _ in pipeline["started"]] == ["/api/v2/robot/sk_ab12/task/check", "/api/v2/robot/sk_ab12/datasets",
                                                    "/api/v2/robot/datasets/ds_8k2m/train", "/api/v2/robot/evals"]
    assert pipeline["started"][3][1] == {"skill_id": "sk_ab12", "target": "tr_9x", "preset": "quick", "baseline": "scripted"}
    out = json.loads(res.stdout)
    assert out["ok"] and (out["dataset_id"], out["run_id"], out["eval_id"]) == ("ds_8k2m", "tr_9x", "ev_1")
    for line in ("[2/5] Check the task", "tt tacit task check sk_ab12", "tt tacit dataset build sk_ab12 --preset quick",
                 "tt tacit train ds_8k2m --preset quick", "tt tacit eval tr_9x --skill sk_ab12 --preset quick --baseline scripted",
                 "Next: tacit export ds_8k2m --format lerobot · tacit deploy tr_9x"):
        assert line in res.stderr, line
    assert "Next: tacit task init" not in res.stderr   # run goes on to the task itself


def test_run_makes_the_skill_from_a_video_first(pipeline, tmp_path):
    clip = tmp_path / "clip.mp4"
    clip.write_bytes(b"x")
    res = runner.invoke(app, ["run", str(clip), "--preset", "quick"], env=WIDE)
    assert res.exit_code == 0, res.stderr
    assert pipeline["started"][0][0] == "/api/skills/sk_fromvid/process" and "[1/5] Skill from the video" in res.stderr
    assert "test-id  100  97 (97%)  91.5-99.0" in res.stdout   # the evaluation table (robot's format)


def test_run_stops_before_the_dataset_when_the_scripted_expert_fails(pipeline):
    pipeline["check"].update(ok=False, reason="train success 31% < 50%")
    res = runner.invoke(app, ["run", "sk_ab12", "--json"], env=WIDE)
    assert res.exit_code == 1
    err = json.loads(res.stdout)["error"]
    assert err["cause"] == "The scripted expert cannot do this task" and err["detail"] == "train success 31% < 50%"
    assert [p for p, _ in pipeline["started"]] == ["/api/v2/robot/sk_ab12/task/check"]
