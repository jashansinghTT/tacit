# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""DECISIONS 29: `POST /api/skills/{id}/run` is one `run` job over the skill's remaining steps, each its own
child job; `tt-robotics run` starts it and follows its one log; the skill step carries `run_all`.

The robot steps are quick fake jobs here (the real ones run MuJoCo and training); the skill step is the real
process route, called in process like the step's own button calls it."""
from __future__ import annotations

import asyncio
import json
import time

import pytest
from test_api import _video, api  # noqa: F401
from typer.testing import CliRunner

from tt_robotics import commands, jobs, runall
from tt_robotics.cli import app as cli_app
from tt_robotics.cli import client

WIDE = {"COLUMNS": "200"}


@pytest.fixture()
def robot(monkeypatch):
    """The robot steps as fake child jobs: records each start; `plan` makes one fail, hang or check badly."""
    real_post = runall._post
    plan = {"calls": [], "fail": None, "hang": None, "check_ok": True, "eval_id": "ev_fake1"}

    async def fake_post(path, body):
        if not path.startswith("/api/v2/robot/"):
            return await real_post(path, body)
        plan["calls"].append((path, body))
        parts = path.split("/")
        if path.endswith("/task/check"):
            key, sid, res, cli = "task", parts[4], {}, commands.render("task check", parts[4])
            result = {"ok": plan["check_ok"], "reason": "train success 31% < 50%"}
        elif path.endswith("/datasets"):
            key, sid, res = "dataset", parts[4], {"dataset_id": "ds_fake1"}
            cli, result = commands.render("dataset build", sid, preset=body["preset"]), {}
        elif path.endswith("/train"):
            key, sid, res = "train", None, {"run_id": "tr_fake1"}
            cli, result = commands.render("train", parts[5], preset=body["preset"]), {}
        else:
            key, sid, res = "eval", body["skill_id"], {"eval_id": plan["eval_id"]}
            cli, result = commands.render("eval", body["target"], skill=sid, preset=body["preset"], baseline="scripted"), {}
        job = jobs.create({"task": "task_check", "train": "train_v2"}.get(key, key), sid, [{"name": "work", "label": f"Fake {key}"}], cli=cli)

        async def go(j):
            j.start_stage("work")
            j.log(f"{key}: halfway")
            while plan["hang"] == key:
                await asyncio.sleep(0.05)
            if plan["fail"] == key:
                raise RuntimeError(f"{key} broke on purpose")
            return result

        jobs.run(job, go)
        return 200, {"job_id": job.id, **res}

    monkeypatch.setattr(runall, "_post", fake_post)
    monkeypatch.setattr(runall, "POLL_S", 0.05)
    return plan


def _sample(api):  # noqa: F811
    return api.post("/api/skills", json={"source": "sample", "sample_id": "smp_unit"}).json()["skill_id"]


def _wait(api, job_id, until=lambda j: j["status"] in jobs.TERMINAL, timeout=120):  # noqa: F811
    t0 = time.time()
    while time.time() - t0 < timeout:
        j = api.get(f"/api/jobs/{job_id}").json()
        if until(j):
            return j
        time.sleep(0.1)
    raise AssertionError(f"job {job_id} timed out: {j['status']} at {j['stage']}")


def _log(api, job_id):  # noqa: F811
    return [ln["text"] for ln in api.get(f"/api/jobs/{job_id}/log").json()["lines"]]


def test_a_run_takes_an_unprocessed_skill_through_every_step_as_child_jobs_in_one_log(api, robot):  # noqa: F811
    sid = _sample(api)
    r = api.post(f"/api/skills/{sid}/run", json={"preset": "quick"}).json()
    assert r["command"] == f"tt robotics demo run {sid} --preset quick"
    job = _wait(api, r["job_id"])
    assert job["status"] == "done", job["error"]
    assert job["kind"] == "run" and job["cli"] == r["command"]
    assert [s["name"] for s in job["stages"]] == ["skill", "task", "dataset", "train", "eval"]
    assert all(s["status"] == "done" and s["job_id"] for s in job["stages"])
    by = {s["name"]: s for s in job["stages"]}
    assert by["skill"]["cli"] == f"tt robotics demo skill process {sid}"
    assert by["train"]["cli"] == "tt robotics demo train ds_fake1 --preset quick"   # known once the dataset exists
    skill_job = api.get(f"/api/jobs/{by['skill']['job_id']}").json()
    assert skill_job["kind"] == "process" and skill_job["status"] == "done"   # the real process route, its own job
    assert api.get(f"/api/skills/{sid}").json()["status"] == "ready"
    assert [p for p, _ in robot["calls"]] == [f"/api/v2/robot/{sid}/task/check", f"/api/v2/robot/{sid}/datasets",
                                              "/api/v2/robot/datasets/ds_fake1/train", "/api/v2/robot/evals"]
    assert robot["calls"][3][1] == {"skill_id": sid, "target": "tr_fake1", "preset": "quick", "baseline": "scripted"}
    res = job["result"]
    assert (res["dataset_id"], res["run_id"], res["eval_id"]) == ("ds_fake1", "tr_fake1", "ev_fake1")
    assert res["jobs"] == {k: by[k]["job_id"] for k in ("skill", "task", "dataset", "train", "eval")}
    log = _log(api, r["job_id"])
    assert f"  job {by['train']['job_id']}: tt robotics demo train ds_fake1 --preset quick" in log
    assert "  train: halfway" in log and any(ln.startswith("  ▸ Decode the video") for ln in log)   # children's lines, indented
    assert log[-2:] == ["Next: tt robotics demo export ds_fake1 --format lerobot · tt robotics demo deploy tr_fake1", "Done"]


def test_a_ready_skill_skips_its_step_and_from_starts_later(api, robot, monkeypatch):  # noqa: F811
    from tt_robotics.storage import load_skill, save_skill
    sid = _sample(api)
    sk = load_skill(sid)
    sk["status"] = "ready"
    save_skill(sk)
    job = _wait(api, api.post(f"/api/skills/{sid}/run", json={}).json()["job_id"])
    assert job["cli"] == f"tt robotics demo run {sid} --preset realistic" and job["status"] == "done"
    assert [s["status"] for s in job["stages"]] == ["skipped", "done", "done", "done", "done"]
    robot["calls"].clear()
    monkeypatch.setattr("tt_robotics.steps.robot_state", lambda s: {"eval": {"cli": {"verb": "eval", "args": ["tr_old1"]}}})
    r = api.post(f"/api/skills/{sid}/run", json={"preset": "quick", "from": "eval"}).json()
    assert r["command"] == f"tt robotics demo run {sid} --preset quick --from eval"
    job = _wait(api, r["job_id"])
    assert [s["status"] for s in job["stages"]] == ["skipped"] * 4 + ["done"]
    assert robot["calls"] == [("/api/v2/robot/evals", {"skill_id": sid, "target": "tr_old1", "preset": "quick", "baseline": "scripted"})]


def test_a_failed_step_stops_the_run_with_a_card_that_resumes_from_it(api, robot):  # noqa: F811
    sid = _sample(api)
    robot["fail"] = "train"
    job = _wait(api, api.post(f"/api/skills/{sid}/run", json={"preset": "quick", "from": "dataset"}).json()["job_id"])
    assert job["status"] == "failed"
    assert [s["status"] for s in job["stages"]] == ["skipped", "skipped", "done", "failed", "pending"]
    train_job = job["stages"][3]["job_id"]
    e = job["error"]
    assert e["cause"] == "Train a policy failed: train broke on purpose"
    assert e["consequence"] == "The run stopped at “Train a policy”; Evaluate against the scripted expert did not run."
    assert e["evidence"].startswith("log line ") and "StepFailed: Train a policy failed" in e["evidence"]
    cmds = [a.get("command") for a in e["actions"]]
    assert cmds[:2] == [f"tt robotics logs {train_job}", f"tt robotics demo run {sid} --preset quick --from train"]
    assert cmds[-2:] == [f"tt robotics demo run {sid} --preset quick --from dataset", f"tt robotics logs {job['id']}"]
    assert api.get(f"/api/jobs/{train_job}").json()["status"] == "failed"


def test_a_task_the_scripted_expert_cannot_do_stops_before_the_dataset(api, robot):  # noqa: F811
    sid = _sample(api)
    robot["check_ok"] = False
    job = _wait(api, api.post(f"/api/skills/{sid}/run", json={"from": "task"}).json()["job_id"])
    assert job["status"] == "failed" and job["stages"][1]["status"] == "failed"
    assert job["error"]["cause"] == "The scripted expert cannot do this task" and job["error"]["detail"] == "train success 31% < 50%"
    assert [p for p, _ in robot["calls"]] == [f"/api/v2/robot/{sid}/task/check"]


def test_cancelling_the_run_cancels_the_step_it_is_on(api, robot):  # noqa: F811
    sid = _sample(api)
    robot["hang"] = "dataset"
    jid = api.post(f"/api/skills/{sid}/run", json={"from": "dataset"}).json()["job_id"]
    job = _wait(api, jid, until=lambda j: j["stages"][2].get("job_id"))
    child = job["stages"][2]["job_id"]
    busy = api.post(f"/api/skills/{sid}/run", json={})
    assert busy.status_code == 409 and busy.json()["error"]["detail"]["job_id"] == jid
    api.post(f"/api/jobs/{jid}/cancel")
    assert _wait(api, jid)["status"] == "cancelled"
    assert _wait(api, child)["status"] == "cancelled"


def test_bad_requests_are_refused_before_anything_runs(api):  # noqa: F811
    sid = _sample(api)
    assert api.post("/api/skills/sk_nope00/run", json={}).status_code == 404
    r = api.post(f"/api/skills/{sid}/run", json={"preset": "huge"})
    assert r.status_code == 400 and "preset must be one of quick, realistic" in r.json()["error"]["message"]
    assert api.post(f"/api/skills/{sid}/run", json={"from": "export"}).status_code == 400
    r = api.post(f"/api/skills/{sid}/run", json={"from": "train"})   # no dataset yet
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_ready"
    assert r.json()["error"]["detail"]["next_step"] == f"tt robotics demo run {sid} --preset realistic --from dataset"
    assert not jobs.active_for(sid, "run")


def test_the_skill_step_carries_run_all_from_the_first_step_not_done(api):  # noqa: F811
    sid = _sample(api)
    step = api.get(f"/api/skills/{sid}/pipeline").json()[0]
    assert step["run_all"] == {"command": f"tt robotics demo run {sid} --preset realistic",
                               "argv": ["tt", "robotics", "demo", "run", sid, "--preset", "realistic"],
                               "run": {"method": "POST", "path": f"/api/skills/{sid}/run", "params": {"preset": "realistic", "from": None}}}
    steps = [{"key": k, "status": s} for k, s in [("skill", "done"), ("task", "done"), ("dataset", "done"), ("train", "failed"),
                                                   ("eval", "idle")]]
    ra = runall.run_all("sk_ab12", steps)
    assert ra["command"] == "tt robotics demo run sk_ab12 --preset realistic --from train" and ra["run"]["params"]["from"] == "train"
    assert runall.run_all("sk_ab12", [{"key": k, "status": "done"} for k in runall.KEYS])["run"]["params"]["from"] is None


# ---------------------------------------------------------------------------------------------- the CLI
@pytest.fixture()
def cli(api, monkeypatch):  # noqa: F811
    monkeypatch.setattr(client, "SESSION", api)
    return lambda *args: CliRunner().invoke(cli_app, list(args), env=WIDE)


def test_tt_robotics_run_starts_the_run_job_and_follows_its_one_log(cli, robot):
    robot["eval_id"] = None   # no real evaluation record to show
    sid = client.call("POST", "/api/skills", json={"source": "sample", "sample_id": "smp_unit"})["skill_id"]
    res = cli("run", sid, "--preset", "quick", "--from", "dataset", "--json")
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)
    assert out["ok"] and (out["dataset_id"], out["run_id"]) == ("ds_fake1", "tr_fake1")
    assert out["command"] == f"tt robotics demo run {sid} --preset quick --from dataset"
    assert f"Run {out['job_id']}: tt robotics demo run {sid} --preset quick --from dataset" in res.stderr
    assert "  dataset: halfway" in res.stderr and "tt robotics demo train ds_fake1 --preset quick" in res.stderr
    assert res.stderr.count("Next: ") == 1 and "Next: tt robotics demo export ds_fake1 --format lerobot · tt robotics demo deploy tr_fake1" in res.stderr
    assert client.call("GET", f"/api/jobs/{out['job_id']}")["kind"] == "run"


def test_demo_run_skill_is_the_whole_pipeline_a_ready_skill_points_to(cli, robot):
    """v3 D41: the Next line after a skill is ready names `demo run SKILL --preset quick`; it runs every step."""
    robot["eval_id"] = None
    sid = client.call("POST", "/api/skills", json={"source": "sample", "sample_id": "smp_unit"})["skill_id"]
    res = cli("demo", "run", sid, "--preset", "quick", "--json")
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)
    assert out["command"] == f"tt robotics demo run {sid} --preset quick" and out["run_id"] == "tr_fake1"
    assert sorted(out["jobs"]) == ["dataset", "eval", "skill", "task", "train"]


def test_tt_robotics_run_makes_the_skill_from_a_video_first(cli, robot, tmp_path):
    clip = tmp_path / "clip.mp4"
    _video(clip, seconds=1.0)
    robot["eval_id"] = None
    res = cli("run", str(clip), "--preset", "quick", "--detach", "--json")
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)
    assert out["command"] == f"tt robotics demo run {out['skill_id']} --preset quick" and "Follow it: tt-robotics logs" in res.stderr
    job = client.call("GET", f"/api/jobs/{out['job_id']}")
    assert job["stages"][0]["status"] in ("pending", "running", "done")   # the video's skill is the first step
    client.call("POST", f"/api/jobs/{out['job_id']}/cancel")


def test_tt_robotics_run_while_a_run_is_going_says_how_to_follow_it(cli, robot):
    robot["hang"] = "dataset"
    sid = client.call("POST", "/api/skills", json={"source": "sample", "sample_id": "smp_unit"})["skill_id"]
    jid = client.call("POST", f"/api/skills/{sid}/run", json={"from": "dataset"})["job_id"]
    res = cli("run", sid)
    assert res.exit_code == 1 and f"a run is already going for {sid}: {jid}" in res.stderr
    assert f"tt-robotics logs {jid} --follow" in res.stderr
    client.call("POST", f"/api/jobs/{jid}/cancel")


def test_a_failed_run_is_the_run_jobs_card_on_the_terminal(cli, robot):
    robot["check_ok"] = False
    sid = client.call("POST", "/api/skills", json={"source": "sample", "sample_id": "smp_unit"})["skill_id"]
    res = cli("run", sid, "--from", "task", "--json")
    assert res.exit_code == 1
    err = json.loads(res.stdout)["error"]
    assert err["cause"] == "The scripted expert cannot do this task" and err["detail"] == "train success 31% < 50%"
    assert "Traceback" not in res.stderr
