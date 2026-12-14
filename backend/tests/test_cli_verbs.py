# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The pipeline verbs against the real app (models mocked): `skill`, `jobs`, `logs`, `cancel`, `audit`,
`lesson`, `open`, the app lookup order (DECISIONS 19), failure cards and clean `--json` stdout."""
from __future__ import annotations

import json

import pytest
from test_api import _video, api  # noqa: F401

from tt_robotics import config, jobs
from tt_robotics.cli import app, client
from typer.testing import CliRunner

runner = CliRunner()
WIDE = {"COLUMNS": "200"}


@pytest.fixture()
def cli(api, monkeypatch):  # noqa: F811
    """The CLI talking to the test app."""
    monkeypatch.setattr(client, "SESSION", api)
    return lambda *args, **kw: runner.invoke(app, list(args), env={**WIDE, **kw.pop("env", {})}, **kw)


def test_the_app_is_found_by_tt_robotics_url_then_app_json_then_the_default(monkeypatch):
    monkeypatch.delenv("TT_ROBOTICS_URL", raising=False)
    (config.RUN_DIR / "app.json").unlink(missing_ok=True)
    assert client.app_url() == "http://127.0.0.1:8710"
    config.RUN_DIR.mkdir(parents=True, exist_ok=True)
    (config.RUN_DIR / "app.json").write_text(json.dumps({"url": "http://127.0.0.1:8799"}))
    assert client.app_url() == "http://127.0.0.1:8799"
    monkeypatch.setenv("TT_ROBOTICS_URL", "http://10.0.0.5:9000/")
    assert client.app_url() == "http://10.0.0.5:9000"
    (config.RUN_DIR / "app.json").unlink()


def test_an_app_that_is_not_running_is_a_card_with_the_way_to_start_it(monkeypatch):
    monkeypatch.setenv("TT_ROBOTICS_URL", "http://127.0.0.1:9")   # discard port: nothing answers
    res = runner.invoke(app, ["demo", "jobs", "--json"], env=WIDE)
    assert res.exit_code == 1
    assert json.loads(res.stdout)["error"]["cause"] == "TT-Robotics is not running at http://127.0.0.1:9"
    assert "Start it: tt-robotics demo up" in res.stderr
    res = runner.invoke(app, ["demo", "jobs"], env={**WIDE, "TT_ROBOTICS_FRONTEND": "tt"})
    assert "Start it: tt robotics demo up" in res.stderr and "tt robotics …" in res.stderr


def test_skill_ingest_uploads_processes_and_follows_the_job(cli, tmp_path):
    clip = tmp_path / "check candle jars.mp4"
    _video(clip)
    res = cli("demo", "skill", "ingest", str(clip), "--title", "Check candle jars", "--json")
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)   # stdout holds only the JSON
    sid = out["skill_id"]
    assert out["ok"] and out["command"] == f"tt robotics demo skill process {sid}" and out["job"]["status"] == "done"
    assert out["skill"]["status"] == "ready" and out["skill"]["title"] == "Check candle jars"   # --title is kept
    assert "Uploading check candle jars.mp4 (" in res.stderr and f"Processing {sid}" in res.stderr
    assert "▸ Decode the video" in res.stderr and "✓ Ready" in res.stderr
    assert f"Skill {sid} is ready: " in res.stderr and f"Next: tt-robotics demo run {sid} --preset quick" in res.stderr

    listed = cli("demo", "skill", "list", "--json")
    assert any(s["id"] == sid for s in json.loads(listed.stdout))
    shown = cli("demo", "skill", "show", sid)
    assert shown.exit_code == 0 and sid in shown.stdout and "3D check" in shown.stdout

    jl = cli("demo", "jobs", "--skill", sid)
    assert jl.exit_code == 0 and "JOB" in jl.stdout and f"tt robotics demo skill process {sid}" in jl.stdout
    jid = out["job_id"]
    logs = cli("logs", jid)
    assert logs.exit_code == 0 and "▸ Decode the video" in logs.stdout and logs.stderr == ""   # `> file` keeps it
    page = json.loads(cli("logs", jid, "--json", "--after", "2").stdout)
    assert page["lines"][0]["n"] == 3
    followed = cli("logs", jid, "--follow")
    assert followed.exit_code == 0 and f"Job {jid} done." in followed.stderr and "✓ Ready" in followed.stdout

    again = cli("demo", "cancel", jid, "--json")
    assert again.exit_code == 1 and json.loads(again.stdout)["error"]["cause"] == f"job {jid} is already done"


def test_demo_ingest_is_the_short_form_of_skill_ingest(cli, tmp_path):
    """v3 D41: `demo ingest VIDEO` does what `demo skill ingest VIDEO` does, and its Next line names `demo run`."""
    clip = tmp_path / "vase.mp4"
    _video(clip)
    res = cli("demo", "ingest", str(clip), "--title", "Arrange stems", "--expert", "Ana Silva", "--consent", "--json",
              env={"TT_ROBOTICS_FRONTEND": "tt"})
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)
    sid = out["skill_id"]
    assert out["ok"] and out["command"] == f"tt robotics demo skill process {sid}" and out["job"]["status"] == "done"
    sk = out["skill"]
    assert sk["status"] == "ready" and sk["title"] == "Arrange stems" and (sk["consent"] or {}).get("motion_data")
    assert f"Next: tt robotics demo run {sid} --preset quick" in res.stderr and "task init" not in res.stderr
    assert cli("demo", "ingest", str(tmp_path / "nope.mp4")).exit_code == 1   # the same checks as the long form


def test_no_skills_yet_names_the_short_form(cli, monkeypatch):
    monkeypatch.setattr("tt_robotics.cli.verbs.call", lambda *a, **k: [])
    res = cli("demo", "skill", "list", env={"TT_ROBOTICS_FRONTEND": "tt"})
    assert res.exit_code == 0 and res.stdout == "No skills yet. Make one: tt robotics demo ingest VIDEO\n"


def test_ingest_refuses_a_missing_or_non_video_file_before_uploading(cli, tmp_path):
    res = cli("demo", "skill", "ingest", str(tmp_path / "nope.mp4"))
    assert res.exit_code == 1 and "No video at" in res.stderr and "Nothing was uploaded." in res.stderr
    (tmp_path / "notes.txt").write_text("x")
    res = cli("demo", "skill", "ingest", str(tmp_path / "notes.txt"))
    assert res.exit_code == 1 and "notes.txt is not a video TT-Robotics reads" in res.stderr


def test_a_failed_job_ends_in_its_failure_card_and_exit_1(cli, monkeypatch):
    monkeypatch.setattr(jobs, "FAULT_KINDS", frozenset({"process"}))
    r = client.call("POST", "/api/skills", json={"source": "sample", "sample_id": "smp_unit"})
    res = cli("demo", "skill", "process", r["skill_id"], "--json")
    assert res.exit_code == 1
    err = json.loads(res.stdout)["error"]
    assert err["cause"] == "injected fault (TT_ROBOTICS_FAULT)" and err["consequence"].startswith("The job stopped at “Decode the video”")
    assert "✗ injected fault (TT_ROBOTICS_FAULT)" in res.stderr and "Run it again: tt robotics demo skill process" in res.stderr


def test_detach_returns_at_once_with_the_follow_command(cli):
    r = client.call("POST", "/api/skills", json={"source": "sample", "sample_id": "smp_unit"})
    res = cli("demo", "skill", "process", r["skill_id"], "--detach")
    assert res.exit_code == 0 and "Follow it: tt-robotics logs job_" in res.stderr
    jid = res.stderr.split("Job ", 1)[1].split(":", 1)[0]
    cli("demo", "cancel", jid)


def test_lessons_audits_and_open(cli):
    assert cli("demo", "lesson", "list", "--json").exit_code == 0
    r = client.call("POST", "/api/skills", json={"source": "sample", "sample_id": "smp_unit"})
    res = cli("demo", "audit", "show", r["skill_id"])
    assert res.exit_code == 0 and "No audits yet." in res.stdout
    res = cli("demo", "open")
    assert res.exit_code == 0 and res.stdout.strip() == client.app_url() and "TT-Robotics 2.1.0b1" in res.stderr


def test_an_unknown_job_is_a_card_not_a_traceback(cli):
    res = cli("logs", "job_nope0000")
    assert res.exit_code == 1 and "no job job_nope0000" in res.stderr and "Traceback" not in res.stderr


def test_any_api_error_with_a_next_step_shows_it(monkeypatch):
    """robot: `skill_not_ready` and `consent_required` carry `detail.next_step`; only `unsupported` showed it."""
    import httpx

    from tt_robotics.cli.ui import Failure

    class Session:
        def request(self, method, path, **kw):
            return httpx.Response(409, json={"error": {"code": "skill_not_ready", "message": "skill sk_1 is not processed yet",
                                                       "detail": {"next_step": "tt robotics demo skill process sk_1"}}})

    monkeypatch.setattr(client, "SESSION", Session())
    with pytest.raises(Failure) as e:
        client.call("POST", "/api/v2/robot/sk_1/task/check")
    assert e.value.cause == "skill sk_1 is not processed yet" and e.value.actions == ["tt robotics demo skill process sk_1"]
    assert e.value.code == 1


@pytest.mark.parametrize("steps, says", [(1, "· 1 step ·"), (2, "· 2 steps ·"), (0, "· 0 steps ·")])
def test_a_ready_skill_counts_its_steps_in_the_singular_for_one(monkeypatch, capsys, steps, says):
    """onboard's nit (19:48Z): a one-step skill said "1 steps"."""
    from rich.console import Console

    from tt_robotics.cli import verbs
    from tt_robotics.cli.ui import Ui
    monkeypatch.setattr(verbs, "call", lambda method, path, **kw: {"status": "ready", "title": "Vase", "steps": [{}] * steps,
                                                                   "verification": {"status": "pass"}})
    verbs._skill_ready("sk_1", Ui(Console(stderr=True, width=200)), hint=False)
    assert says in capsys.readouterr().err
