# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Done 4: the robot pipeline runs from the CLI and from the UI step panels with the same commands: task check,
dataset, train, eval (test-id and test-ood, Wilson intervals, paired against scripted), export (LeRobot v3
validated, MCAP read back), deploy (parity and a soak). GR00T's baseline is reported honestly.

QA_PRESET=quick (default) runs the same stages small, for every merge; QA_PRESET=realistic runs the
Done-means numbers (dataset `realistic`, 20k steps x 3 seeds, 100 episodes per split, 30 min soak).
The stages share ids through `S`; a stage whose input failed is skipped with the reason.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shlex
import time
import zipfile

import pytest

import qa

pytestmark = [pytest.mark.done(4), pytest.mark.slow]

REAL = qa.PRESET == "realistic"
EPISODES = int(os.environ.get("QA_EVAL_EPISODES", 100 if REAL else 20))
GR00T_EPISODES = int(os.environ.get("QA_GR00T_EPISODES", 50 if REAL else 10))
SOAK = os.environ.get("QA_SOAK", "30m" if REAL else "1m")
TRAIN_ARGS = ["--steps", "20000", "--seeds", "3"] if REAL else ["--preset", "quick"]
LONG = float(os.environ.get("QA_ROBOT_TIMEOUT", 5400 if REAL else 1800))

S: dict[str, object] = {}


def _need(key: str):
    if key not in S:
        pytest.skip(f"needs the earlier stage that makes {key}")
    return S[key]


def _v2(api, method: str, path: str, what: str, **kw):
    r = api.request(method, "/api/v2/robot" + path, **kw)
    return qa.ok_json(r, what)


def _steps(api, sid: str) -> dict[str, dict]:
    body = qa.ok_json(api.get(f"/api/skills/{sid}/pipeline"), "GET /api/skills/{id}/pipeline (CONTRACT 2)")
    steps = body if isinstance(body, list) else body.get("steps", [])
    return {s["key"]: s for s in steps}


def _cli_stage(cli: qa.Cli, rec: qa.Recorder, name: str, args: list[str], timeout: float = LONG):
    """Run one stage through the CLI with --json; returns (result, job snapshot or None)."""
    p = cli.run([*args, "--json"], timeout=timeout, require_tt=qa.STRICT)
    rec.save(f"{name}.txt", p)
    if p.returncode == 2 and ("No such command" in p.stderr or "invalid choice" in p.stderr):
        qa.not_landed(f"`{cli.via} {' '.join(args[:2])}` (robot CLI verbs, CONTRACT 4)")
    if p.returncode == 7:  # unsupported, with the next step: a later robot milestone
        qa.not_landed(f"`{shlex.join(args)}`: {p.stderr.strip().splitlines()[-1] if p.stderr.strip() else 'exit 7'}")
    assert "Traceback" not in p.stderr, f"`{shlex.join(args)}` dumps a traceback instead of a failure card:\n{p.stderr[-1500:]}"
    return qa.json_stdout(p, f"{cli.via} {shlex.join(args)} --json")


def _job_of(api, result) -> dict | None:
    jid = qa.find_id(result, "job")
    return api.get(f"/api/jobs/{jid}").json() if jid else None


def _check_job_cli(job: dict | None, ran: list[str], rec: qa.Recorder) -> None:
    """The job remembers the command that does what it did: what the CLI ran, written the tt way."""
    if job is None:
        rec.flag("the CLI result names no job id, so its job.cli could not be compared")
        return
    assert "cli" in job and "argv" in job, f"job {job.get('id')} carries cli and argv (CONTRACT 2)"
    assert job["argv"][:2] == ["tt", "tacit"] and shlex.split(job["cli"]) == job["argv"], job["cli"]
    assert job["argv"][2:4] == ran[:2], f"job.cli {job['cli']!r} is the command that ran ({shlex.join(ran)})"


# ------------------------------------------------------------------------------------ task
def test_task_check_from_cli_matches_the_step_command(api, cli, ingested, rec):
    """The exact-default parity check: run the pipeline step's own argv and compare the job's command to it."""
    sid = ingested.skill_id
    S["sid"] = sid
    p = cli.run(["task", "init", sid, "--json"], timeout=300)
    rec.save("task_init.txt", p)
    if p.returncode == 2 and "No such command" in p.stderr:
        qa.not_landed("`tt-robotics task init` (robot CLI verbs)")
    task = _v2(api, "GET", f"/{sid}/task", "GET /api/v2/robot/{skill}/task (CONTRACT 3)")
    rec.save("task.json", task)
    step = _steps(api, sid)["task"]
    rec.save("task_step.json", step)
    argv = cli.argv_for(step["argv"], require_tt=qa.STRICT)
    q = qa.run([*argv, "--json"], timeout=900)
    rec.save("task_check.txt", q)
    result = qa.json_stdout(q, step["command"] + " --json")
    job = _job_of(api, result)
    if job is not None:
        assert job["cli"] == step["command"], f"command shown {step['command']!r} != command run {job['cli']!r}"
    splits = (result.get("splits") or (job or {}).get("result", {}).get("splits")) if isinstance(result, dict) else None
    assert splits, f"task check reports per-split expert success: {result}"
    for name in ("train", "val", "test_id"):
        qa.check_rate(splits[name], f"task check {name}")
    if "test_ood" in splits:
        qa.check_rate(splits["test_ood"], "task check test_ood")
    else:
        rec.note("no test_ood split yet (held-out variation is robot M2); checked by test_eval_held_out_split")
    assert splits["train"]["k"] / splits["train"]["n"] >= 0.5, "the expert solves the training split (else exit 1)"


def test_ui_path_and_cli_path_record_the_same_command(api, cli, rec):
    """Run `task check` the UI way (POST step.run.path with step.run.params) and compare with the CLI's job."""
    sid = _need("sid")
    step = _steps(api, sid)["task"]
    assert step["run"], f"the task step can be run from the UI: {step}"
    r = api.post(step["run"]["path"], json=step["run"].get("params") or {})
    body = qa.ok_json(r, step["run"]["path"])
    job = qa.wait_job(api, body["job_id"], 900)
    rec.save("ui_job.json", job)
    assert job["status"] == "done", job.get("error")
    assert job["cli"] == step["command"], f"UI-run job records {job['cli']!r}, the panel shows {step['command']!r}"
    again = _steps(api, sid)["task"]
    assert again["job_id"] == job["id"] and again["status"] == "done", f"the step now points at this job: {again}"


# ------------------------------------------------------------------------------------ dataset
def test_dataset_build(api, cli, rec):
    sid = _need("sid")
    args = ["dataset", "build", sid, "--preset", "realistic" if REAL else "quick"]
    with rec.time("dataset build", 1800 if REAL else 600):
        result = _cli_stage(cli, rec, "dataset_build", args)
    _check_job_cli(_job_of(api, result), args, rec)
    ds = qa.find_id(result, "ds")
    assert ds, f"dataset build names its dataset: {result}"
    m = _v2(api, "GET", f"/datasets/{ds}", "GET /api/v2/robot/datasets/{id}")
    rec.save("dataset.json", m)
    if REAL:
        assert m["episodes"] == 1000, f"the realistic preset builds 1,000 episodes: {m['episodes']}"
    assert 0 < m["kept"] <= m["episodes"], m
    qa.check_rate(m["generator"], "generator success")
    assert m["frames"] > 0 and m["size_bytes"] > 0 and m["robot_hours"] > 0, m
    assert any("lerobot" in f.lower() for f in m["formats"]), f"a LeRobot dataset: {m['formats']}"
    assert m["lerobot_validated"] is True, "the LeRobot layout validates"
    S["ds"] = ds


# ------------------------------------------------------------------------------------ train
def test_train(api, cli, rec):
    ds = _need("ds")
    args = ["train", ds, *TRAIN_ARGS]
    with rec.time("train", 3600 if REAL else 900):
        result = _cli_stage(cli, rec, "train", args)
    _check_job_cli(_job_of(api, result), args, rec)
    tr = qa.find_id(result, "tr")
    assert tr, f"train names its run: {result}"
    run = _v2(api, "GET", f"/runs/{tr}", "GET /api/v2/robot/runs/{id}")
    rec.save("run.json", run)
    assert run["status"] == "done", run
    assert run["dataset_id"] == ds and run["device"] in ("cpu", "CPU"), run
    seeds = run["seeds"] if isinstance(run["seeds"], int) else len(run["seeds"])
    if REAL:
        assert seeds == 3, f"3 seeds: {run['seeds']}"
    qa.check_rate(run["best"]["sim_val"], "best checkpoint simulated validation")
    metrics = _v2(api, "GET", f"/runs/{tr}/metrics", "GET /api/v2/robot/runs/{id}/metrics")
    rows = metrics["rows"]
    rec.save("metrics.json", rows[-50:])
    last = {}
    for row in rows:
        last[row["seed"]] = max(last.get(row["seed"], 0), row["step"])
    assert len(last) == seeds, f"metrics for every seed: {sorted(last)}"
    if REAL:
        assert all(v == 20000 for v in last.values()), f"20k steps per seed: {last}"
    assert any(r.get("val_loss") is not None for r in rows), "episode-level validation loss is reported"
    S["tr"] = tr


# ------------------------------------------------------------------------------------ eval
def test_eval_policy_with_intervals_paired_against_scripted(api, cli, rec):
    tr, sid = _need("tr"), _need("sid")
    args = ["eval", tr, "--skill", sid, "--split", "test-id", "--episodes", str(EPISODES), "--baseline", "scripted"]
    with rec.time("eval", 1800 if REAL else 600):
        result = _cli_stage(cli, rec, "eval", args)
    _check_job_cli(_job_of(api, result), args, rec)
    ev = qa.find_id(result, "ev")
    assert ev, f"eval names its evaluation: {result}"
    e = _v2(api, "GET", f"/evals/{ev}", "GET /api/v2/robot/evals/{id}")
    rec.save("eval.json", e)
    splits = {s["name"].replace("-", "_"): s for s in e["splits"]}
    assert set(splits) == {"test_id"}, f"the split asked for: {list(splits)}"
    for name, s in splits.items():
        qa.check_rate(s, f"eval {name}", n=EPISODES)
        assert s["baseline"] is not None, f"{name}: the scripted baseline ran on the same episodes"
        qa.check_rate(s["baseline"], f"scripted {name}", n=EPISODES)
        paired = s["paired"]
        assert paired and {"diff", "ci", "mcnemar_p"} <= set(paired), f"{name}: paired comparison: {paired}"
        assert 0.0 <= paired["mcnemar_p"] <= 1.0, paired
        assert isinstance(s["failures"], dict), f"{name}: failure taxonomy: {s.get('failures')}"
        fails = sum(s["failures"].values())
        assert fails == s["n"] - s["k"], f"{name}: every failure has a reason ({fails} vs {s['n'] - s['k']})"
    lo = splits["test_id"]["ci"][0]
    rec.note(f"test-id {splits['test_id']['k']}/{splits['test_id']['n']}, lower bound {lo}: "
             f"robot-ready means lower bound >= 80% (DECISIONS 7)")
    S["ev"] = ev


def test_eval_held_out_split(api, cli, rec):
    """Done 4 asks for test-ood too: objects and layouts outside the training ranges (robot M2)."""
    tr, sid = _need("tr"), _need("sid")
    args = ["eval", tr, "--skill", sid, "--split", "test-ood", "--episodes", str(EPISODES), "--baseline", "scripted"]
    p = cli.run([*args, "--json"], timeout=LONG, require_tt=qa.STRICT)
    rec.save("eval_ood.txt", p)
    if p.returncode != 0 and "held-out" in p.stderr:
        qa.not_landed(f"the test-ood split (robot M2): {p.stderr.strip().splitlines()[-1]}")
    result = qa.json_stdout(p, shlex.join(args))
    e = _v2(api, "GET", f"/evals/{qa.find_id(result, 'ev')}", "GET /api/v2/robot/evals/{id}")
    rec.save("eval_ood.json", e)
    ood = next(x for x in e["splits"] if x["name"].replace("-", "_") == "test_ood")
    qa.check_rate(ood, "eval test_ood", n=EPISODES)
    qa.check_rate(ood["baseline"], "scripted test_ood", n=EPISODES)
    assert ood["paired"] and 0.0 <= ood["paired"]["mcnemar_p"] <= 1.0, ood


def test_gr00t_baseline_is_reported_honestly(api, cli, rec):
    """GR00T on chip 3 (read-only use of the running model): either intervals over the episodes it really ran,
    or a classified failure card. Never a number without its n."""
    sid = _need("sid")
    args = ["eval", "gr00t", "--skill", sid, "--split", "test-id", "--episodes", str(GR00T_EPISODES)]
    p = cli.run([*args, "--json"], timeout=LONG, require_tt=qa.STRICT)
    rec.save("gr00t_eval.txt", p)
    if p.returncode == 7:
        assert re.search(r"next|→", p.stderr, re.I), "exit 7 says the next step"
        rec.note(f"GR00T eval unsupported here (exit 7): {p.stderr.strip()[-300:]}")
        return
    if p.returncode != 0:
        rec.note(f"GR00T eval failed: {p.stderr.strip()[-300:]}")
        assert p.returncode == 1 and "Traceback" not in p.stderr, "a failure card, not a traceback"
        try:
            jid = qa.find_id(json.loads(p.stdout), "job")
        except json.JSONDecodeError:
            jid = None
        if jid:
            qa.check_error_card(api.get(f"/api/jobs/{jid}").json().get("error"))
        return
    result = qa.json_stdout(p, "eval gr00t --json")
    ev = qa.find_id(result, "ev")
    e = _v2(api, "GET", f"/evals/{ev}", "GET /api/v2/robot/evals/{id}")
    rec.save("gr00t_eval.json", e)
    for s in e["splits"]:
        qa.check_rate(s, f"gr00t {s['name']}", n=GR00T_EPISODES)
    rec.note("GR00T " + ", ".join(f"{s['name']} {s['k']}/{s['n']}" for s in e["splits"]))


# ------------------------------------------------------------------------------------ consent and export
def _gate_merged() -> bool:
    """Whether the code under test (this checkout, main merged in) calls the consent gate on exports (DECISIONS 30;
    robot built it as 144c439, it reached main as 520a0cb). QA_CONSENT_GATE=1 says so for another branch's app."""
    if os.environ.get("QA_CONSENT_GATE") == "1":
        return True
    api_py = qa.REPO / "backend" / "tt_robotics" / "robot" / "api.py"
    return api_py.exists() and "require_consent(" in api_py.read_text()


def _set_consent(api, sid: str, motion: bool, video: bool | None = None) -> None:
    change = {"motion_data": motion, "by": "QA"}
    if video is not None:
        change["video"] = video
    api.patch(f"/api/skills/{sid}", json={"consent": change}).raise_for_status()


def _refused(api, body: dict, what: str, rec: qa.Recorder, name: str) -> None:
    r = api.post("/api/v2/robot/exports", json=body)
    qa.need(r, "POST /api/v2/robot/exports")
    rec.save(f"{name}.json", {"request": body, "status": r.status_code, "body": r.json()})
    if r.status_code == 501:
        rec.note(f"{what}: unsupported yet ({r.json()['error']['message']}), so not gated yet")
        return
    if r.status_code < 300 and not _gate_merged():
        qa.not_landed(f"the consent gate on exports (DECISIONS 30): {what} exported without consent; "
                      "waiting on robot's merge of the gate")
    assert r.status_code == 409 and r.json()["error"]["code"] == "consent_required", f"{what}: {r.status_code} {r.text}"


def test_export_refuses_without_consent(api, cli, rec):
    """DECISIONS 30 / CONTRACT 2b: every export of a skill's data (the skill, its datasets of any source, its
    policies) needs consent.motion_data, from the API and the CLI; video needs consent.video too. Work that
    stays on the box (task check, training, evaluation) needs none."""
    sid, ds = _need("sid"), _need("ds")
    tr = S.get("tr")
    before = api.get(f"/api/skills/{sid}").json().get("consent") or {}
    if "motion_data" not in before:
        qa.not_landed("skill consent {motion_data, video, by, at} (CONTRACT 2b)")
    _set_consent(api, sid, motion=False)
    try:
        assert api.get(f"/api/skills/{sid}").json()["consent"]["motion_data"] is False, "the PATCH took"
        _refused(api, {"source": ds, "format": "lerobot"}, "a scripted dataset", rec, "dataset")
        if tr:
            _refused(api, {"source": tr, "format": "onnx"}, "a trained policy", rec, "policy")
        _refused(api, {"source": sid, "format": "lerobot"}, "the skill", rec, "skill")
        p = cli.run(["export", ds, "--format", "lerobot"], timeout=120)
        rec.save("refused_cli.txt", p)
        assert p.returncode == 1, f"the CLI refuses too (exit {p.returncode})"
        assert "consent" in (p.stdout + p.stderr).lower() and "Traceback" not in p.stderr, "and says why, as a card"
        # staying on the box needs no consent
        r = api.post(f"/api/v2/robot/{sid}/task/check", json={"episodes": 4})
        assert r.status_code < 300, f"a task check needs no consent: {r.status_code} {r.text}"
        qa.wait_job(api, r.json()["job_id"], 300)
        # video needs its own consent, on top of motion data
        _set_consent(api, sid, motion=True, video=False)
        _refused(api, {"source": ds, "format": "lerobot", "include_video": True}, "a dataset with video", rec, "video")
    finally:
        _set_consent(api, sid, motion=bool(before.get("motion_data")), video=bool(before.get("video")))


def test_consent_withdrawn_while_queued_stops_the_export(api, rec):
    """The gate is checked again when the export job starts (DECISIONS 30): an export queued behind another
    robot job, whose consent is withdrawn before it starts, fails with consent_required and exports nothing."""
    sid, ds = _need("sid"), _need("ds")
    if not _gate_merged():
        qa.not_landed("the job-start consent re-check (DECISIONS 30), waiting on robot's merge of the gate")
    before = api.get(f"/api/skills/{sid}").json()["consent"]
    blocker = qa.ok_json(api.post(f"/api/v2/robot/datasets/{ds}/train", json={"steps": 500000, "seeds": 1}),
                         "POST /api/v2/robot/datasets/{id}/train")["job_id"]
    try:
        body = qa.ok_json(api.post("/api/v2/robot/exports", json={"source": ds, "format": "npz"}), "POST /exports")
        snap = api.get(f"/api/jobs/{body['job_id']}").json()
        assert snap["status"] == "queued", f"the export waits behind the training job: {snap['status']}"
        _set_consent(api, sid, motion=False)
        api.post(f"/api/jobs/{blocker}/cancel")
        job = qa.wait_job(api, body["job_id"], 300)
        rec.save("export_job.json", job)
        assert job["status"] == "failed", f"the export did not run after consent was withdrawn: {job['status']}"
        qa.check_error_card(job["error"])
        assert "consent" in (job["error"]["cause"] + job["error"]["detail"]).lower(), job["error"]
        e = api.get(f"/api/v2/robot/exports/{body['export_id']}").json()
        assert not e.get("files"), f"nothing was exported: {e.get('files')}"
    finally:
        if api.get(f"/api/jobs/{blocker}").json()["status"] not in qa.TERMINAL:
            api.post(f"/api/jobs/{blocker}/cancel")
        _set_consent(api, sid, motion=bool(before.get("motion_data")), video=bool(before.get("video")))


def _download(api, export_id: str) -> bytes:
    r = api.get(f"/api/v2/robot/artifacts/{export_id}/download")
    qa.need(r, "GET /api/v2/robot/artifacts/{id}/download")
    assert r.status_code == 200, r.text[:300]
    return r.content


def _check_files_against_download(files: list[dict], blob: bytes) -> int:
    """Every listed file's sha256 matches the downloaded bytes (a zip, or the one file)."""
    if zipfile.is_zipfile(io.BytesIO(blob)):
        z = zipfile.ZipFile(io.BytesIO(blob))
        names = z.namelist()
        checked = 0
        for f in files:
            path = f["path"].lstrip("/")
            hit = [n for n in names if n == path] or [n for n in names if n.endswith("/" + path)]
            if hit:
                data = z.read(hit[0])
                assert len(data) == f["bytes"] and hashlib.sha256(data).hexdigest() == f["sha256"], f["path"]
                checked += 1
        return checked
    assert len(files) == 1 and hashlib.sha256(blob).hexdigest() == files[0]["sha256"], files
    return 1


def test_export_lerobot_v3_validated(api, cli, rec):
    ds = _need("ds")
    args = ["export", ds, "--format", "lerobot"]
    result = _cli_stage(cli, rec, "export_lerobot", args, timeout=1800)
    _check_job_cli(_job_of(api, result), args, rec)
    ex = qa.find_id(result, "ex")
    e = _v2(api, "GET", f"/exports/{ex}", "GET /api/v2/robot/exports/{id}")
    rec.save("export_lerobot.json", e)
    assert e["format"] == "lerobot" and e["validation"]["ok"] is True, e["validation"]
    assert any(f["path"].endswith("info.json") for f in e["files"]), "LeRobot meta/info.json is in the export"
    checked = _check_files_against_download(e["files"], _download(api, ex))
    rec.note(f"{checked} of {len(e['files'])} listed files checked against the download by sha256")
    assert checked > 0
    S["ex_lerobot"] = ex


def test_export_mcap_reads_back(api, cli, rec, tmp_path):
    from mcap.reader import make_reader

    ds = _need("ds")
    args = ["export", ds, "--format", "mcap"]
    result = _cli_stage(cli, rec, "export_mcap", args, timeout=1800)
    ex = qa.find_id(result, "ex")
    e = _v2(api, "GET", f"/exports/{ex}", "GET /api/v2/robot/exports/{id}")
    rec.save("export_mcap.json", e)
    assert e["validation"]["ok"] is True and e.get("topics"), e
    blob = _download(api, ex)
    if zipfile.is_zipfile(io.BytesIO(blob)):
        z = zipfile.ZipFile(io.BytesIO(blob))
        name = next(n for n in z.namelist() if n.endswith(".mcap"))
        blob = z.read(name)
    path = tmp_path / "x.mcap"
    path.write_bytes(blob)
    counts: dict[str, int] = {}
    last_t: dict[str, int] = {}
    with path.open("rb") as f:
        for schema, channel, msg in make_reader(f).iter_messages():
            counts[channel.topic] = counts.get(channel.topic, 0) + 1
            assert msg.log_time >= last_t.get(channel.topic, 0), f"{channel.topic}: timestamps go forward"
            last_t[channel.topic] = msg.log_time
            assert schema is None or schema.encoding in ("ros2msg", "ros2idl", "jsonschema", "protobuf"), schema.encoding
    rec.save("mcap_counts.json", counts)
    listed = {t["topic"] if isinstance(t, dict) else t for t in e["topics"]}
    assert listed <= set(counts), f"every listed topic has messages: listed {listed}, read {sorted(counts)}"
    assert all(v > 0 for v in counts.values())


# ------------------------------------------------------------------------------------ deploy
def test_deploy_parity_then_soak(api, cli, rec):
    tr = _need("tr")
    _cli_stage(cli, rec, "deploy", ["deploy", tr], timeout=600)
    d = qa.ok_json(api.get("/api/v2/robot/deploy"), "GET /api/v2/robot/deploy")
    rec.save("deploy.json", d)
    try:
        assert d["run_id"] == tr and d["healthy"] is True, d
        parity = d["parity"]
        assert parity is True or (isinstance(parity, dict) and parity.get("ok") is True), f"parity: {parity}"
        lat = d["latency_ms"]
        assert 0 < lat["p50"] <= lat["p99"], lat
        api.delete("/api/v2/robot/deploy")  # a fresh server for the soak (redeploying in place: next test)
        with rec.time(f"soak {SOAK}", None):
            soak = _cli_stage(cli, rec, "soak", ["deploy", tr, "--soak", SOAK], timeout=LONG + 2400)
        rec.save("soak.json", soak)
        res = soak.get("soak") or ((_job_of(api, soak) or {}).get("result") or {}).get("soak") or soak
        assert res.get("errors") == 0 and res.get("timeouts", 0) == 0, f"the soak ran with 0 errors and timeouts: {res}"
        if "success" in res:
            qa.check_rate(res["success"], "soak closed-loop success")
        rec.note(f"soak {res.get('seconds')} s: {res.get('episodes')} episodes, {res.get('errors')} errors, "
                 f"p99 {(res.get('latency_ms') or {}).get('p99')} ms")
    finally:
        api.delete("/api/v2/robot/deploy")



def test_redeploying_the_same_run_restarts_cleanly(api, cli, rec):
    """`tt tacit deploy <run>` twice in a row replaces TT-Robotics' own server; it must not call its own port taken."""
    tr = _need("tr")
    try:
        _cli_stage(cli, rec, "deploy_1", ["deploy", tr], timeout=600)
        _cli_stage(cli, rec, "deploy_2", ["deploy", tr], timeout=600)
        d = qa.ok_json(api.get("/api/v2/robot/deploy"), "GET /api/v2/robot/deploy")
        assert d["healthy"] is True and d["run_id"] == tr, d
    finally:
        api.delete("/api/v2/robot/deploy")

# ------------------------------------------------------------------------------------ one job, two viewers
@pytest.mark.done(5)
def test_live_log_reaches_websocket_and_cli(api, cli, rec):
    """A job's log streams live to the UI's WebSocket and to `tt tacit logs <job> --follow`, line for line."""
    import asyncio
    import subprocess
    import threading

    import websockets

    sid = _need("sid")
    body = qa.ok_json(api.post(f"/api/v2/robot/{sid}/task/check", json={"episodes": 20}),
                      "POST /api/v2/robot/{skill}/task/check")
    jid = body["job_id"]
    ws_msgs: list[dict] = []

    async def watch():
        async with websockets.connect(f"{qa.WS_BASE}/ws/jobs/{jid}", open_timeout=10, max_size=2**24) as ws:
            while True:
                m = json.loads(await asyncio.wait_for(ws.recv(), timeout=900))
                ws_msgs.append(m)
                if m.get("type") in (None, "snapshot") and m.get("status") in qa.TERMINAL:
                    return

    t = threading.Thread(target=lambda: asyncio.run(watch()), daemon=True)
    t.start()
    follow = subprocess.Popen([*cli.prefix(require_tt=qa.STRICT), "logs", jid, "--follow"], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, env=qa.cli_env())
    job = qa.wait_job(api, jid, 900)
    t.join(timeout=60)
    out, err = follow.communicate(timeout=120)
    rec.save("follow.txt", f"exit {follow.returncode}\n--- stdout\n{out}\n--- stderr\n{err}")
    rec.save("ws.json", ws_msgs)
    assert job["status"] == "done", job.get("error")
    assert follow.returncode == 0, f"logs --follow ends with the job, exit 0 (got {follow.returncode}): {err[-400:]}"

    lines = qa.job_log(api, jid)
    rec.save("log.json", lines)
    assert lines, "the job wrote log lines"
    for ln in lines:
        qa.check_log_line(ln)
    ns = [ln["n"] for ln in lines]
    assert ns == sorted(ns) and len(set(ns)) == len(ns), "line numbers increase"

    by_n = {ln["n"]: ln["text"] for ln in lines}
    ws_lines = [m for m in ws_msgs if m.get("type") == "log"]
    assert ws_lines, "the WebSocket pushed log lines"
    for m in ws_lines:
        assert by_n.get(m["n"]) == m["text"], f"WS line {m['n']} differs from the stored log"
    first_terminal = next(i for i, m in enumerate(ws_msgs) if m.get("status") in qa.TERMINAL)
    assert any(m.get("type") == "log" for m in ws_msgs[:first_terminal]), "log lines arrived while the job ran (live)"

    if not out.strip() and err.strip():
        rec.flag("`logs --follow` writes the log to stderr: `tt-robotics logs <job> > job.log` saves nothing")
    out = out + err
    pos = 0
    for ln in lines:
        hit = out.find(ln["text"], pos)
        assert hit >= 0, f"`logs --follow` printed line {ln['n']} ({ln['text'][:80]!r}) in order"
        pos = hit + len(ln["text"])
    tail = job.get("log_tail") or []
    assert [x["text"] for x in tail] == [ln["text"] for ln in lines[-50:]], "the snapshot's log_tail is the last 50 lines"


@pytest.mark.done(5)
def test_cancel_from_cli_keeps_the_log(api, cli, rec):
    ds = _need("ds")
    body = qa.ok_json(api.post(f"/api/v2/robot/datasets/{ds}/train", json={"steps": 500000, "seeds": 1}),
                      "POST /api/v2/robot/datasets/{id}/train")
    jid = body["job_id"]
    try:
        deadline = time.monotonic() + 300
        while api.get(f"/api/jobs/{jid}").json()["status"] == "queued" and time.monotonic() < deadline:
            time.sleep(1)
        time.sleep(3)
        p = cli.run(["cancel", jid], timeout=120)
        rec.save("cancel.txt", p)
        assert p.returncode == 0, f"cancel exit {p.returncode}: {p.stderr[-400:]}"
        seen = set()
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            st = api.get(f"/api/jobs/{jid}").json()["status"]
            seen.add(st)
            if st == "cancelled":
                break
            time.sleep(0.5)
        rec.note(f"states seen after cancel: {sorted(seen)}")
        assert "cancelled" in seen, f"the job reached cancelled within 60 s: {seen}"
        assert qa.job_log(api, jid), "the log is kept after a cancel"
    finally:
        if api.get(f"/api/jobs/{jid}").json().get("status") not in qa.TERMINAL:
            api.post(f"/api/jobs/{jid}/cancel")  # never leave a 500k-step job holding the CPU queue


def test_run_drives_every_stage_with_one_command(api, cli, rec):
    """`tt tacit run <skill> --preset P`: task check, dataset, train and eval in one command, each stage a
    tt-cli row with its result, intervals on every rate, and the next commands to run."""
    sid = _need("sid")
    args = ["run", sid, "--preset", "realistic" if REAL else "quick"]
    with rec.time("tt tacit run", 3600 if REAL else 900):
        result = _cli_stage(cli, rec, "run", args, timeout=LONG + 1800)
    for k in ("task_check", "dataset_id", "run_id", "eval_id"):
        assert result.get(k), f"run reports {k}: {sorted(result)}"
    for name, rate in result["task_check"]["splits"].items():
        qa.check_rate(rate, f"run task check {name}")
    e = _v2(api, "GET", f"/evals/{result['eval_id']}", "GET /api/v2/robot/evals/{id}")
    for s in e["splits"]:
        qa.check_rate(s, f"run eval {s['name']}")
        assert s["baseline"] and s["paired"], f"run eval {s['name']} is paired against scripted"
    m = _v2(api, "GET", f"/datasets/{result['dataset_id']}", "GET /api/v2/robot/datasets/{id}")
    assert m["lerobot_validated"] is True
    rec.note(f"run: dataset {result['dataset_id']}, run {result['run_id']}, eval "
             + ", ".join(f"{s['name']} {s['k']}/{s['n']} {s['ci']}" for s in e["splits"]))
