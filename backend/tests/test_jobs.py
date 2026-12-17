# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Jobs, logs, commands and pipeline steps (CONTRACT 2 and 2c): what the UI's step panels and the CLI share."""
from __future__ import annotations

import asyncio
import json
import logging
import sys
import time
import types
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_api import api  # noqa: F401  (the app with every model endpoint mocked)

from tt_robotics import commands, config, failures, jobs
from tt_robotics.config import Endpoint
from tt_robotics.models.base import ModelUnavailable


@pytest.fixture(autouse=True, scope="module")
def _db():
    from tt_robotics.db import init_db
    init_db()   # the app does this at startup; these tests also run jobs without it


# --------------------------------------------------------------------------------------- commands
def test_render_builds_the_reference_app_command_and_its_argv():
    out = commands.render("train", "ds_8k2m", steps=20000, seeds=3)
    assert out == {"command": "tt robotics demo train ds_8k2m --steps 20000 --seeds 3",
                   "argv": ["tt", "robotics", "demo", "train", "ds_8k2m", "--steps", "20000", "--seeds", "3"]}


def test_render_flags_lists_none_and_kebab_case():
    out = commands.render("eval", "tr_1a", skill="sk_9", split=["test-id", "test-ood"], episodes=100, record_video=True,
                          baseline=None, dagger=False)
    assert out["argv"] == ["tt", "robotics", "demo", "eval", "tr_1a", "--skill", "sk_9", "--split", "test-id,test-ood",
                           "--episodes", "100", "--record-video"]


def test_render_quotes_what_the_shell_would_split():
    out = commands.render("skill ingest", "my clip.mp4", title="Check candle jars", expert="Maria Chen", consent=True)
    assert out["command"] == "tt robotics demo ingest 'my clip.mp4' --title 'Check candle jars' --expert 'Maria Chen' --consent"
    assert out["argv"][3:5] == ["ingest", "my clip.mp4"]   # `skill ingest` is written in its short form (v3 D41)


def test_render_robotics_for_the_group_s_own_verbs_and_a_job_s_log():
    out = commands.render_robotics("serve", "changh95/GR00T-N1.6-3B-p150", yes=True)
    assert out == {"command": "tt robotics serve changh95/GR00T-N1.6-3B-p150 --yes",
                   "argv": ["tt", "robotics", "serve", "changh95/GR00T-N1.6-3B-p150", "--yes"]}
    assert commands.logs("job_ab12")["command"] == "tt robotics logs job_ab12 --follow"   # every job's log, not under demo
    assert commands.cancel("job_ab12")["command"] == "tt robotics demo cancel job_ab12"


def test_render_tt_for_box_commands():
    out = commands.render_tt("serve", "jashansinghTT/gpt-oss-20b-blackhole-fast", device_id=2, port=21020, profile="p150", detach=True)
    assert out["command"] == "tt serve jashansinghTT/gpt-oss-20b-blackhole-fast --device-id 2 --port 21020 --profile p150 --detach"
    assert commands.render_tt("model", "ps")["argv"] == ["tt", "model", "ps"]


# ------------------------------------------------------------------------------------- job model
async def _finish(job: jobs.Job, timeout: float = 10.0) -> None:
    t0 = time.monotonic()
    while not job.done and time.monotonic() - t0 < timeout:
        await asyncio.sleep(0.01)
    assert job.done, job.status


async def test_a_job_logs_its_stages_and_progress_as_numbered_lines():
    async def work(job):
        job.start_stage("decode", detail="transcode")
        job.stage_progress(0.5, "half way", done=1, total=2, unit="frames")
        job.finish_stage("decode", detail="10.0 s")
        job.log("a note", "warn")
        return {"ok": True}

    job = jobs.run(jobs.create("process", None, ["decode"], cli=commands.skill_process("sk_ab12")), work)
    q = job.subscribe()
    await _finish(job)
    lines = job.lines
    assert [ln["n"] for ln in lines] == list(range(1, len(lines) + 1))
    texts = [ln["text"] for ln in lines]
    assert texts[0] == "▸ Decode the video: transcode"
    assert any(t.startswith("✓ Decode the video") and t.endswith(": 10.0 s") for t in texts)
    assert {"text": "a note", "level": "warn"}.items() <= next(ln for ln in lines if ln["text"] == "a note").items()
    snap = job.to_dict()
    assert snap["status"] == "done" and snap["cli"] == "tt robotics demo skill process sk_ab12"
    assert snap["argv"] == ["tt", "robotics", "demo", "skill", "process", "sk_ab12"]
    assert snap["log_tail"] == lines[-50:] and snap["started_at"] and snap["finished_at"]
    events = []
    while not q.empty():
        events.append(q.get_nowait())
    types_seen = [e.get("type") for e in events]
    assert {"log", "step", "progress", None} <= set(types_seen)
    assert {"type": "step", "key": "decode", "state": "start", "label": "Decode the video", "detail": "transcode"} in events
    assert {"type": "progress", "key": "decode", "done": 1, "total": 2, "unit": "frames"} in events
    assert any(e.get("type") == "step" and e["state"] == "done" for e in events)


async def test_records_logged_inside_a_job_and_its_threads_land_in_its_log():
    logging.getLogger("tt_robotics").setLevel(logging.INFO)

    def in_thread():
        logging.getLogger("tt_robotics.process").warning("chip 0 is slow")

    async def work(job):
        logging.getLogger("tt_robotics.process").info("perceiving 382 frames")
        await asyncio.to_thread(in_thread)
        await asyncio.sleep(0.05)   # the thread's line arrives through the loop

    outsider = logging.getLogger("tt_robotics.process")
    job = jobs.run(jobs.create("process", None, []), work)
    outsider.info("not inside any job")
    await _finish(job)
    texts = {ln["text"]: ln["level"] for ln in job.lines}
    assert texts["perceiving 382 frames"] == "info" and texts["chip 0 is slow"] == "warn"
    assert "not inside any job" not in texts


async def test_a_failed_job_carries_a_failure_card():
    ep = Endpoint("VGGT-1B", "vggt", "3D", 0, "http://127.0.0.1:21003", "/health", "tt-robotics-vision")

    async def work(job):
        job.start_stage("verify", models=["VGGT-1B@0"])
        raise ModelUnavailable(ep, "connection refused")

    job = jobs.run(jobs.create("verify", "sk_ab12", ["verify", "twin"], cli=commands.skill_verify("sk_ab12")), work)
    q = job.subscribe()
    await _finish(job)
    e = job.error
    assert job.status == "failed" and job.stages[0]["status"] == "failed"
    assert e["cause"] == "VGGT-1B on chip 0 is not answering" and e["detail"] == "connection refused"
    cited = next(ln for ln in job.lines if ln["n"] == e["log_line"])   # the evidence is the job's own log line
    assert e["evidence"] == f"log line {cited['n']}: {cited['text']}" and cited["level"] == "error"
    assert cited["text"] == "ModelUnavailable: VGGT-1B (chip 0) is unavailable: connection refused"
    assert e["consequence"] == "The job stopped at “3D check”; the 1 stage after it did not run."
    assert e["log_path"].endswith(f"jobs/{job.id}.jsonl")
    kinds = [a["kind"] for a in e["actions"]]
    assert kinds[-2:] == ["retry", "log"] and e["actions"][-2]["command"] == "tt robotics demo skill verify sk_ab12"
    assert any(a.get("command") == "tt robotics status" for a in e["actions"])
    assert job.lines[-1] == {**job.lines[-1], "level": "error", "text": "✗ VGGT-1B on chip 0 is not answering"}
    events = []
    while not q.empty():
        events.append(q.get_nowait())
    assert any(ev.get("type") == "error" and ev["cause"] == e["cause"] for ev in events)
    assert any(ev.get("type") == "step" and ev["state"] == "fail" for ev in events)


async def test_an_unknown_error_still_gets_a_card_with_its_evidence():
    async def work(job):
        job.start_stage("write")
        raise ValueError("bad structure from the writer")

    job = jobs.run(jobs.create("process", None, ["write"]), work)
    await _finish(job)
    assert job.error["cause"] == "bad structure from the writer"
    assert job.error["evidence"] == f"log line {job.error['log_line']}: ValueError: bad structure from the writer"
    assert job.error["actions"][-1]["kind"] == "log"
    tb = Path(job.error["traceback_path"]).read_text()     # the traceback is kept beside the log, not in it
    assert "test_jobs.py" in tb and "ValueError: bad structure from the writer" in tb
    assert not any("Traceback" in ln["text"] or 'File "' in ln["text"] for ln in job.lines)


async def test_text_with_several_lines_becomes_several_log_lines():
    async def work(job):
        job.log("first\nsecond\n\nfourth", "warn")

    job = jobs.run(jobs.create("process", None, []), work)
    await _finish(job)
    assert [(ln["text"], ln["level"]) for ln in job.lines[:4]] == [("first", "warn"), ("second", "warn"), ("", "warn"), ("fourth", "warn")]


async def test_missing_mediapipe_models_point_at_setup():
    async def work(job):
        raise FileNotFoundError(2, "No such file", "/x/models/hand_landmarker.task")

    job = jobs.run(jobs.create("process", None, []), work)
    await _finish(job)
    assert job.error["cause"] == "The MediaPipe hand and pose models are missing"
    assert job.error["actions"][0]["command"] == "tt robotics demo setup"


async def test_cancel_stops_a_running_job_and_marks_its_stage():
    started = asyncio.Event()

    async def work(job):
        job.start_stage("train")
        started.set()
        await asyncio.sleep(30)

    job = jobs.run(jobs.create("train_v2", None, ["train", "report"]), work)
    await asyncio.wait_for(started.wait(), 5)
    snap = jobs.cancel(job.id)
    assert snap["status"] == "cancelling" and job.cancel_event.is_set()
    await _finish(job)
    assert job.status == "cancelled" and job.stages[0]["status"] == "cancelled" and job.stages[1]["status"] == "pending"
    assert [ln["text"] for ln in job.lines][-2:] == ["Cancelling…", "Cancelled"]
    assert jobs.cancel(job.id) is None   # already over


async def test_cancel_reaches_work_in_a_thread_through_check_cancelled():
    def loop_in_thread(job):
        for _ in range(500):
            job.check_cancelled()
            time.sleep(0.01)
        return "ran to the end"

    async def work(job):
        job.start_stage("dataset")
        return {"r": await asyncio.to_thread(loop_in_thread, job)}

    job = jobs.run(jobs.create("dataset", None, ["dataset"]), work)
    await asyncio.sleep(0.1)
    jobs.cancel(job.id)
    await _finish(job)
    assert job.status == "cancelled" and job.result == {}


async def test_a_lane_runs_one_job_at_a_time_and_a_queued_job_can_be_cancelled():
    gate = asyncio.Event()

    async def first(job):
        await gate.wait()

    async def second(job):
        return {"ran": True}

    a = jobs.run(jobs.create("dataset", None, []), first, lane="robot")
    b = jobs.run(jobs.create("train_v2", None, []), second, lane="robot")
    c = jobs.run(jobs.create("eval", None, []), second, lane="robot")
    await asyncio.sleep(0.05)
    assert (a.status, b.status, c.status) == ("running", "queued", "queued")
    assert b.lines[-1]["text"] == "Waiting: another robot job is running"
    jobs.cancel(c.id)
    gate.set()
    await _finish(b)
    await _finish(c)
    assert (a.status, b.status, c.status) == ("done", "done", "cancelled") and b.result == {"ran": True}


async def test_cancelling_a_job_that_never_started_cancels_it_at_once():
    async def work(job):
        return {}

    job = jobs.run(jobs.create("export", None, []), work)
    snap = jobs.cancel(job.id)   # before the loop ran its first step
    assert snap["status"] == "cancelled"
    await asyncio.sleep(0.05)
    assert job.status == "cancelled"


async def test_log_lines_are_read_back_after_the_app_forgets_the_job():
    async def work(job):
        for i in range(5):
            job.log(f"line {i}")

    job = jobs.run(jobs.create("process", None, []), work)
    await _finish(job)
    lines, nxt = jobs.read_log(job.id, after=2)
    assert [ln["n"] for ln in lines] == [3, 4, 5, 6] and nxt == 6   # 5 lines + "Done"
    jobs.JOBS.pop(job.id)
    lines2, nxt2 = jobs.read_log(job.id, after=2)
    assert lines2 == lines and nxt2 == 6
    assert jobs.read_log(job.id, after=6) == ([], 6)
    assert jobs.read_log("job_nope00", 0) is None


# --------------------------------------------------------------------------------------------- API
def _start(client: TestClient, kind: str, skill_id: str | None, fn, **kw) -> str:
    async def go():
        return jobs.run(jobs.create(kind, skill_id, kw.pop("stages", []), cli=kw.pop("cli", None)), fn, **kw).id
    return client.portal.call(go)


def _wait_status(client, job_id, statuses, timeout=10):
    t0 = time.time()
    while time.time() - t0 < timeout:
        j = client.get(f"/api/jobs/{job_id}").json()
        if j["status"] in statuses:
            return j
        time.sleep(0.02)
    raise AssertionError(f"{job_id} never reached {statuses}")


def test_jobs_are_listed_newest_first_and_filtered(api):  # noqa: F811
    async def quick(job):
        return {}

    a = _start(api, "dataset", "sk_list01", quick)
    b = _start(api, "eval", "sk_list01", quick)
    c = _start(api, "eval", "sk_list02", quick)
    for j in (a, b, c):
        _wait_status(api, j, ("done",))
    ids = [j["id"] for j in api.get("/api/jobs", params={"limit": 3}).json()]
    assert ids == [c, b, a]
    assert [j["id"] for j in api.get("/api/jobs", params={"skill_id": "sk_list01"}).json()][:2] == [b, a]
    assert [j["id"] for j in api.get("/api/jobs", params={"kind": "eval", "skill_id": "sk_list02"}).json()] == [c]
    assert {j["status"] for j in api.get("/api/jobs", params={"status": "done,failed"}).json()} <= {"done", "failed"}
    item = api.get("/api/jobs", params={"limit": 1}).json()[0]
    assert "log_tail" not in item and {"cli", "argv", "stages", "error", "created_at"} <= item.keys()


def test_log_endpoint_pages_with_after_and_next(api):  # noqa: F811
    async def chatty(job):
        for i in range(7):
            job.log(f"step {i}")

    jid = _start(api, "process", None, chatty)
    _wait_status(api, jid, ("done",))
    r = api.get(f"/api/jobs/{jid}/log", params={"after": 0, "limit": 3}).json()
    assert [ln["text"] for ln in r["lines"]] == ["step 0", "step 1", "step 2"] and r["next"] == 3
    r = api.get(f"/api/jobs/{jid}/log", params={"after": r["next"]}).json()
    assert [ln["text"] for ln in r["lines"]] == ["step 3", "step 4", "step 5", "step 6", "Done"] and r["next"] == 8
    assert set(r["lines"][0]) == {"n", "t", "level", "text"}
    assert api.get("/api/jobs/job_nope00/log").status_code == 404


def test_cancel_endpoint(api):  # noqa: F811
    async def slow(job):
        job.start_stage("train")
        await asyncio.sleep(30)

    jid = _start(api, "train_v2", None, slow, stages=["train"], cli=commands.render("train", "ds_1"))
    _wait_status(api, jid, ("running",))
    r = api.post(f"/api/jobs/{jid}/cancel")
    assert r.status_code == 200 and r.json()["status"] == "cancelling"
    j = _wait_status(api, jid, ("cancelled",))
    assert j["stages"][0]["status"] == "cancelled" and j["finished_at"]
    r = api.post(f"/api/jobs/{jid}/cancel")
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_running"
    assert api.post("/api/jobs/job_nope00/cancel").status_code == 404
    assert any(j["id"] == jid for j in api.get("/api/jobs", params={"status": "cancelled"}).json())


def test_the_job_socket_sends_snapshots_and_typed_events_then_closes(api):  # noqa: F811
    async def work(job):
        await asyncio.sleep(0.2)
        job.start_stage("decode")
        job.log("hello")
        job.finish_stage("decode")

    jid = _start(api, "process", None, work, stages=["decode"])
    msgs = []
    with api.websocket_connect(f"/ws/jobs/{jid}") as ws:
        while True:
            m = ws.receive_json()
            msgs.append(m)
            if "type" not in m and m["status"] in ("done", "failed", "cancelled"):
                break
    assert "type" not in msgs[0] and msgs[0]["id"] == jid
    assert {"type": "log", "text": "hello"}.items() <= next(m for m in msgs if m.get("text") == "hello").items()
    assert any(m.get("type") == "step" and m["key"] == "decode" and m["state"] == "done" for m in msgs)
    assert msgs[-1]["status"] == "done"


def test_a_processing_job_says_its_command_and_which_stage_runs_alone(api):  # noqa: F811
    sid = api.post("/api/skills", json={"source": "sample", "sample_id": "smp_unit"}).json()["skill_id"]
    r = api.post(f"/api/skills/{sid}/process").json()
    assert r["command"] == f"tt robotics demo skill process {sid}"
    j = api.get(f"/api/jobs/{r['job_id']}").json()
    assert j["cli"] == f"tt robotics demo skill process {sid}" and j["argv"][:5] == ["tt", "robotics", "demo", "skill", "process"]
    by = {s["name"]: s for s in j["stages"]}
    assert by["verify"]["cli"] == f"tt robotics demo skill verify {sid}" and by["decode"]["cli"] is None
    assert by["perceive"]["label"] == "Hands, gaze and parts"
    j = _wait_status(api, r["job_id"], ("done", "failed"), timeout=120)
    assert j["status"] == "done", j["error"]
    lines = api.get(f"/api/jobs/{r['job_id']}/log").json()["lines"]
    assert lines[0]["text"].startswith("▸ Decode the video") and lines[-1]["text"] == "Done"


@pytest.fixture()
def board_of(monkeypatch):
    """Containers for the board (no docker in these tests): every group's own container by default."""
    from tt_robotics import board, recipes, steps
    groups = {g["name"]: g for g in recipes.load()["groups"]}
    holders = {n: (g["container"], g["chip_list"]) for n, g in groups.items()}
    monkeypatch.setattr(board.Box, "containers", lambda self: [board.Container(c, True, chips) for c, chips in holders.values()])
    status = {f"http://127.0.0.1:{g['status_port']}/": (200, {"members": {m["name"]: {"ready": True} for m in g["members"]}})
              for g in groups.values() if g.get("status_port")}   # as the co-hosts' status ports answer
    real_get = board.Box.get
    monkeypatch.setattr(board.Box, "get", lambda self, url, timeout=2.0: status.get(url) or real_get(self, url, timeout))
    monkeypatch.setattr(steps, "_board_cache", {"at": 0.0, "data": None})
    return holders


def test_the_box_pipeline_has_setup_then_one_serve_step_per_group(api, board_of):  # noqa: F811
    steps = api.get("/api/pipeline").json()
    assert [s["key"] for s in steps] == ["setup", "serve", "serve", "serve", "serve"]
    assert steps[0]["command"] == "tt robotics demo setup" and steps[0]["runs_on"] == "cpu"
    by = {s.get("group"): s for s in steps[1:]}
    assert by["llm"]["command"] == "tt serve jashansinghTT/gpt-oss-20b-blackhole-fast --device-id 2 --port 21020 --profile p150 --detach"
    from tt_robotics.config import endpoints
    g_chip, v_chip = endpoints()["gr00t"].chip, endpoints()["hamer"].chip   # from the recipe's layout
    assert by["gr00t"]["command"] == f"tt serve changh95/GR00T-N1.7-3B-p150 --device-id {g_chip} --port 21030 --detach"
    assert by["vision"]["command"].startswith("tt serve /")
    assert f"build/cohost-vision/tt_kernel_manifest.json --device-id {v_chip} --port 21000" in by["vision"]["command"]
    assert by["speech"]["runs_on"] == "chip:1" and by["speech"]["logs_command"] == "tt model logs jashansinghTT/cohost-speech-blackhole --follow"
    assert by["speech"]["cancel_command"] == "tt model stop jashansinghTT/cohost-speech-blackhole"
    for s in steps:   # every model answers in this fixture
        assert set(s) >= {"key", "title", "description", "command", "argv", "runs_on", "status", "job_id", "summary", "run",
                          "logs_command", "cancel_command"}
        assert s["argv"][0] == "tt"
    assert [(s["status"], s["state"], s["summary"]) for s in steps[1:]] == [
        ("done", "ready", "4 of 4 answering"), ("done", "ready", "3 of 3 answering"), ("done", "ready", "1 of 1 answering"),
        ("done", "ready", "1 of 1 answering · optional")]
    assert by["gr00t"]["optional"] is True and by["llm"]["optional"] is False


@pytest.fixture()
def demo_up():
    """`demo up` ran in this home: run/state.json names the recipe, so every group of it was asked for."""
    from tt_robotics import stack
    stack.write_state({"recipe": "default", "groups": {}, "app": {}})
    yield
    stack.state_path().unlink(missing_ok=True)


def test_serve_steps_show_a_booting_group_as_running_and_a_blocked_one_as_failed(api, board_of, demo_up, monkeypatch):  # noqa: F811
    from tt_robotics import board
    board_of["llm"] = ("tt-inference-server-qwen", [2])          # someone else holds chip 2
    real_get = board.Box.get
    monkeypatch.setattr(board.Box, "get", lambda self, url, timeout=2.0: (0, None) if ":21030/" in url or url.endswith(":21020/v1/models")
                        else real_get(self, url, timeout))
    by = {s.get("group"): s for s in api.get("/api/pipeline").json()[1:]}
    assert (by["gr00t"]["status"], by["gr00t"]["summary"]) == ("running", "Booting · 0 of 1 answering · optional")
    assert (by["llm"]["status"], by["llm"]["summary"]) == ("failed", "Blocked: tt-inference-server-qwen (tt-inference-server-qwen) holds chip 2")
    assert by["llm"]["requested"] is True


@pytest.fixture()
def only_xvla(monkeypatch):
    """The box of tacit#9: X-VLA served alone with `tt robotics serve` on chip 0 (the vision group's chip), nothing
    else runs and no reference model answers."""
    from tt_robotics import board, steps
    xvla = board.Container("tt-model-xvla-base-p150-default", True, [0], {"org.tenstorrent.tt-model": "changh95/xvla-base-p150"})
    monkeypatch.setattr(board.Box, "containers", lambda self: [xvla])
    monkeypatch.setattr(board.Box, "get", lambda self, url, timeout=2.0: (0, None))
    monkeypatch.setattr(board.Box, "port_open", lambda self, host, port: False)
    monkeypatch.setattr(steps, "_board_cache", {"at": 0.0, "data": None})


def test_serve_steps_of_a_reference_app_nobody_started_are_not_started_not_down(api, only_xvla):  # noqa: F811
    """tacit#9: without `demo up` the reference app's groups were never asked for. Their steps are idle, "Not started"
    (and name what runs on a group's chip), not failed or down, and say `requested: false` so the UI shows no alarm."""
    by = {s.get("group"): s for s in api.get("/api/pipeline").json()[1:]}
    assert {g: (s["status"], s["state"], s["requested"], s["summary"]) for g, s in by.items()} == {
        "vision": ("idle", "blocked", False, "Not started · chip 0 runs changh95/xvla-base-p150"),
        "speech": ("idle", "absent", False, "Not started"),
        "llm": ("idle", "absent", False, "Not started"),
        "gr00t": ("idle", "absent", False, "Not started · optional")}
    assert by["vision"]["held_by"] == "changh95/xvla-base-p150" and by["speech"]["held_by"] is None


def test_serve_steps_are_down_again_once_demo_up_asked_for_them(api, only_xvla, demo_up):  # noqa: F811
    by = {s.get("group"): s for s in api.get("/api/pipeline").json()[1:]}
    assert {g: (s["status"], s["requested"], s["summary"]) for g, s in by.items()} == {
        "vision": ("failed", True, "Blocked: tt-model-xvla-base-p150-default (changh95/xvla-base-p150) holds chip 0"),
        "speech": ("idle", True, "Not serving"),
        "llm": ("idle", True, "Not serving"),
        "gr00t": ("idle", True, "Not serving · optional")}


def test_a_group_serve_stack_started_is_asked_for_and_the_rest_is_not(api, only_xvla):  # noqa: F811
    """`tt robotics serve --stack reference` records what it started (run/stacks/reference.json): those groups were asked
    for, so one that stopped is down; the others of the recipe are still not started."""
    record = config.RUN_DIR / "stacks" / "reference.json"
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(json.dumps({"started": {"speech": {"container": "tt-model-cohost-speech-blackhole-p150.speech"}}}))
    try:
        by = {s.get("group"): s for s in api.get("/api/pipeline").json()[1:]}
    finally:
        record.unlink()
    assert {g: s["requested"] for g, s in by.items()} == {"vision": False, "speech": True, "llm": False, "gr00t": False}
    assert (by["speech"]["status"], by["speech"]["summary"]) == ("idle", "Not serving")
    assert (by["llm"]["status"], by["llm"]["summary"]) == ("idle", "Not started")


def test_a_skill_pipeline_lists_seven_steps_with_the_robot_stub(api, monkeypatch):  # noqa: F811
    import importlib.util
    real = importlib.util.find_spec
    monkeypatch.setattr("importlib.util.find_spec", lambda name, *a: None if name == "tt_robotics.robot.api" else real(name, *a))
    sid = api.post("/api/skills", json={"source": "sample", "sample_id": "smp_unit"}).json()["skill_id"]
    steps = api.get(f"/api/skills/{sid}/pipeline").json()
    assert [s["key"] for s in steps] == ["skill", "task", "dataset", "train", "eval", "export", "deploy"]
    assert steps[5]["description"] == "Write the dataset or the policy for other tools: LeRobot, ROS 2 MCAP or ONNX."   # what works here (DECISIONS 37)
    sk = steps[0]
    assert sk["command"] == f"tt robotics demo skill process {sid}" and sk["status"] == "idle"
    assert sk["run"] == {"method": "POST", "path": f"/api/skills/{sid}/process", "params": {}}
    assert steps[1]["command"] == f"tt robotics demo task check {sid}"
    assert steps[2]["command"] == f"tt robotics demo dataset build {sid} --preset realistic"
    assert steps[3]["command"] is None and steps[3]["run"] is None and steps[3]["status"] == "idle"
    assert api.get("/api/skills/sk_nope00/pipeline").status_code == 404


def test_a_skill_pipeline_uses_the_robot_cards_state_when_it_exists(api, monkeypatch):  # noqa: F811
    sid = api.post("/api/skills", json={"source": "sample", "sample_id": "smp_unit"}).json()["skill_id"]
    fake = types.ModuleType("tt_robotics.robot.api")

    def pipeline_state(skill_id):
        base = {k: {"status": "idle", "job_id": None, "summary": "", "runs_on": "cpu", "cli": None, "run": None}
                for k in ("task", "dataset", "train", "eval", "export", "deploy")}
        base["train"] = {"status": "running", "job_id": "job_tr0001", "summary": "seed 2 of 3", "runs_on": "cpu",
                         "cli": {"verb": "train", "args": ["ds_8k2m"], "opts": {"steps": 20000, "seeds": 3}},
                         "run": {"method": "POST", "path": "/api/v2/robot/datasets/ds_8k2m/train", "params": {"steps": 20000, "seeds": 3}}}
        return base

    fake.pipeline_state = pipeline_state
    monkeypatch.setitem(sys.modules, "tt_robotics.robot.api", fake)
    monkeypatch.setattr("importlib.util.find_spec", lambda name, *a: object() if name == "tt_robotics.robot.api" else None)
    train = api.get(f"/api/skills/{sid}/pipeline").json()[3]
    assert train["command"] == "tt robotics demo train ds_8k2m --steps 20000 --seeds 3"
    assert train["status"] == "running" and train["summary"] == "seed 2 of 3" and train["title"] == "Train a policy"
    assert train["logs_command"] == "tt robotics logs job_tr0001 --follow" and train["cancel_command"] == "tt robotics demo cancel job_tr0001"
    assert train["run"]["path"] == "/api/v2/robot/datasets/ds_8k2m/train"


def test_restart_turns_running_jobs_into_interrupted_failure_cards(api):  # noqa: F811
    from tt_robotics.app import recover_interrupted_jobs
    from tt_robotics.db import JobRow, session

    async def slow(job):
        job.start_stage("train")
        await asyncio.sleep(30)

    jid = _start(api, "train_v2", None, slow, stages=["train", "export"], cli=commands.render("train", "ds_1"))
    _wait_status(api, jid, ("running",))
    with session() as s:   # the snapshot a crash would leave behind
        row = s.get(JobRow, jid)
        row.status = "running"
        s.add(row)
        s.commit()
    jobs.JOBS.pop(jid)
    recover_interrupted_jobs()
    j = api.get(f"/api/jobs/{jid}").json()
    assert j["status"] == "failed" and j["error"]["cause"] == "The app stopped while this job ran"
    assert j["error"]["actions"][0] == {"label": "Run it again", "kind": "retry", "command": "tt robotics demo train ds_1"}
    # qa: the log says why it stopped, and the card what did not finish
    last = api.get(f"/api/jobs/{jid}/log").json()["lines"][-1]
    assert (last["text"], last["level"]) == ("Interrupted: the app stopped while this job ran; run its command again", "error")
    assert j["error"]["log_line"] == last["n"] and j["error"]["evidence"] == f"log line {last['n']}: {last['text']}"
    assert j["error"]["consequence"] == "“Train” did not finish; Export did not run."
    assert [s["status"] for s in j["stages"]] == ["failed", "pending"] and j["log_tail"][-1] == last


def test_failure_cards_can_be_extended_by_other_modules():
    class RobotBroke(RuntimeError):
        pass

    failures.register(RobotBroke, lambda e, job: {"cause": "The policy diverged", "actions": []})
    card = failures.classify(RobotBroke("nan loss"))
    assert card["cause"] == "The policy diverged" and card["evidence"].startswith("RobotBroke: nan loss")


def test_cancelling_processing_puts_the_skill_back_to_draft(api):  # noqa: F811
    sid = api.post("/api/skills", json={"source": "sample", "sample_id": "smp_unit"}).json()["skill_id"]
    jid = api.post(f"/api/skills/{sid}/process").json()["job_id"]
    _wait_status(api, jid, ("running",))
    t0 = time.time()
    while api.get(f"/api/skills/{sid}").json()["status"] != "processing" and time.time() - t0 < 10:
        time.sleep(0.01)
    api.post(f"/api/jobs/{jid}/cancel")
    j = _wait_status(api, jid, ("cancelled", "done"))
    if j["status"] == "done":
        pytest.skip("the job finished before the cancel reached it")
    assert api.get(f"/api/skills/{sid}").json()["status"] == "draft"
    step = api.get(f"/api/skills/{sid}/pipeline").json()[0]
    assert step["status"] == "cancelled" and step["summary"].startswith("Cancelled") and step["job_id"] == jid


# ------------------------------------------------------------------------------- TT_ROBOTICS_FAULT switch
def test_the_fault_switch_is_read_from_the_environment_and_off_by_default(monkeypatch):
    monkeypatch.delenv("TT_ROBOTICS_FAULT", raising=False)
    assert jobs.read_fault_env() == frozenset()
    monkeypatch.setenv("TT_ROBOTICS_FAULT", "process, train_v2,")
    assert jobs.read_fault_env() == {"process", "train_v2"}
    monkeypatch.delenv("TT_ROBOTICS_FAULT")
    jobs.read_fault_env()


async def test_a_faulted_kind_fails_at_its_first_stage_with_a_classified_card(monkeypatch):
    monkeypatch.setattr(jobs, "FAULT_KINDS", frozenset({"dataset"}))
    ran = []

    async def work(job):
        job.start_stage("generate")
        ran.append("after the first stage")

    job = jobs.run(jobs.create("dataset", "sk_ab12", ["generate", "write"], cli=commands.render("dataset build", "sk_ab12")), work)
    other = jobs.run(jobs.create("eval", None, ["evaluate"]), lambda j: _first_stage_then_done(j))
    await _finish(job)
    await _finish(other)
    assert job.status == "failed" and ran == [] and other.status == "done"
    assert job.error["cause"] == "injected fault (TT_ROBOTICS_FAULT)"
    assert "TT_ROBOTICS_FAULT=dataset was set when the app started" in job.error["detail"]
    assert job.stages[0]["status"] == "failed" and job.stages[1]["status"] == "pending"
    assert job.error["consequence"].startswith("The job stopped at “Generate”")
    assert [a["kind"] for a in job.error["actions"]][-2:] == ["retry", "log"]


async def _first_stage_then_done(job):
    job.start_stage("evaluate")
    return {}


async def test_the_fault_also_reaches_a_stage_started_in_a_worker_thread(monkeypatch):
    monkeypatch.setattr(jobs, "FAULT_KINDS", frozenset({"train_v2"}))

    def in_thread(job):
        job.start_stage("train")
        return "trained"

    async def work(job):
        return {"r": await asyncio.to_thread(in_thread, job)}

    job = jobs.run(jobs.create("train_v2", None, ["train"]), work)
    await _finish(job)
    assert job.status == "failed" and job.error["cause"] == "injected fault (TT_ROBOTICS_FAULT)"
    assert job.stages[0]["status"] == "failed"


async def test_a_faulted_job_without_stages_fails_before_its_work(monkeypatch):
    monkeypatch.setattr(jobs, "FAULT_KINDS", frozenset({"soak"}))
    ran = []

    async def work(job):
        ran.append(1)

    job = jobs.run(jobs.create("soak", None, []), work)
    await _finish(job)
    assert job.status == "failed" and ran == [] and job.error["cause"] == "injected fault (TT_ROBOTICS_FAULT)"


def test_a_faulted_processing_job_fails_the_skill_through_its_real_failure_path(api, monkeypatch):  # noqa: F811
    monkeypatch.setattr(jobs, "FAULT_KINDS", frozenset({"process"}))
    sid = api.post("/api/skills", json={"source": "sample", "sample_id": "smp_unit"}).json()["skill_id"]
    jid = api.post(f"/api/skills/{sid}/process").json()["job_id"]
    j = _wait_status(api, jid, ("failed", "done"))
    assert j["status"] == "failed" and j["error"]["cause"] == "injected fault (TT_ROBOTICS_FAULT)"
    assert j["stages"][0] == {**j["stages"][0], "name": "decode", "status": "failed"}
    assert api.get(f"/api/skills/{sid}").json()["status"] == "failed"
    step = api.get(f"/api/skills/{sid}/pipeline").json()[0]
    assert step["status"] == "failed" and step["summary"] == "injected fault (TT_ROBOTICS_FAULT)"


def test_a_robot_state_error_marks_the_robot_steps_failed_instead_of_a_500(api, monkeypatch):  # noqa: F811
    sid = api.post("/api/skills", json={"source": "sample", "sample_id": "smp_unit"}).json()["skill_id"]
    fake = types.ModuleType("tt_robotics.robot.api")

    def pipeline_state(skill_id):
        raise KeyError("datasets")

    fake.pipeline_state = pipeline_state
    monkeypatch.setitem(sys.modules, "tt_robotics.robot.api", fake)
    monkeypatch.setattr("importlib.util.find_spec", lambda name, *a: object() if name == "tt_robotics.robot.api" else None)
    r = api.get(f"/api/skills/{sid}/pipeline")
    assert r.status_code == 200
    steps = r.json()
    assert steps[0]["key"] == "skill" and steps[0]["status"] != "failed"
    for s in steps[1:]:
        assert s["status"] == "failed" and s["summary"] == "Robot state unavailable: KeyError: 'datasets'" and s["run"] is None
    assert steps[1]["command"] == f"tt robotics demo task check {sid}"


def test_a_malformed_robot_step_fails_alone(api, monkeypatch):  # noqa: F811
    sid = api.post("/api/skills", json={"source": "sample", "sample_id": "smp_unit"}).json()["skill_id"]
    fake = types.ModuleType("tt_robotics.robot.api")
    fake.pipeline_state = lambda skill_id: {"train": {"status": "idle", "cli": {"args": ["ds_1"]}}}
    monkeypatch.setitem(sys.modules, "tt_robotics.robot.api", fake)
    monkeypatch.setattr("importlib.util.find_spec", lambda name, *a: object() if name == "tt_robotics.robot.api" else None)
    steps = {s["key"]: s for s in api.get(f"/api/skills/{sid}/pipeline").json()}
    assert steps["train"]["status"] == "failed" and steps["train"]["summary"].startswith("Robot step unavailable: KeyError")
    assert steps["task"]["status"] == "idle"


async def test_cancelling_a_transcode_stops_ffmpeg_and_leaves_no_part_file(tmp_path):
    import shutil
    import subprocess
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg not installed")
    from tt_robotics.pipeline import video
    src = tmp_path / "long.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=30", "-t", "20",
                    "-c:v", "libx264", "-preset", "ultrafast", str(src)], check=True)
    dst = tmp_path / "out.mp4"
    task = asyncio.create_task(video.transcode(src, dst))
    t0 = time.monotonic()
    while not any(tmp_path.glob("out.part.mp4")) and time.monotonic() - t0 < 10:
        await asyncio.sleep(0.02)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert not (tmp_path / "out.part.mp4").exists() and not dst.exists()
    out = subprocess.run(["pgrep", "-f", f"ffmpeg .*{tmp_path}/out.part.mp4"], capture_output=True, text=True)
    assert out.stdout.strip() == ""


def test_the_setup_step_is_done_only_with_the_models_and_the_required_samples(tmp_path):
    from tt_robotics import steps
    lock = {"assets": [{"id": n, "kind": "sample", "cut": {"video": f"samples/{n}.mp4"}, **({"optional": True} if n == "fake" else {})}
                       for n in ("vase", "jars", "fake")]}

    def state():
        return steps.setup_state(tmp_path, lock)

    assert state() == {"done": False, "summary": "MediaPipe models missing (2 of 2) · sample videos not fetched"}
    (tmp_path / "models").mkdir()
    for n in ("hand_landmarker.task", "pose_landmarker_full.task"):
        (tmp_path / "models" / n).write_bytes(b"x")
    assert state() == {"done": False, "summary": "MediaPipe models present · sample videos not fetched"}
    (tmp_path / "samples").mkdir()
    (tmp_path / "samples" / "vase.mp4").write_bytes(b"x")
    assert state() == {"done": False, "summary": "MediaPipe models present · 1 of 3 sample videos (1 optional skipped)"}
    (tmp_path / "samples" / "jars.mp4").write_bytes(b"x")
    assert state() == {"done": True, "summary": "MediaPipe models present · 2 of 3 sample videos (1 optional skipped)"}


# ------------------------------------------------------------------------- POST /api/pipeline/preview
@pytest.fixture()
def robot_state(monkeypatch):
    """A robot part shaped like the robot card's pipeline_state: a dataset exists, a policy is trained."""
    fake = types.ModuleType("tt_robotics.robot.api")

    def pipeline_state(sid):
        return {
            "task": {"status": "done", "cli": {"verb": "task check", "args": [sid], "opts": {}},
                     "run": {"method": "POST", "path": f"/api/v2/robot/{sid}/task/check", "params": {"episodes": 20}}},
            "dataset": {"status": "done", "cli": {"verb": "dataset build", "args": [sid], "opts": {"preset": "realistic"}},
                        "run": {"method": "POST", "path": f"/api/v2/robot/{sid}/datasets",
                                "params": {"preset": "realistic", "episodes": 1000, "source": "scripted", "workers": 6, "seed": 0}}},
            "train": {"status": "idle", "cli": {"verb": "train", "args": ["ds_8k2m"], "opts": {"steps": 20000, "seeds": 3}},
                      "run": {"method": "POST", "path": "/api/v2/robot/datasets/ds_8k2m/train",
                              "params": {"preset": "realistic", "steps": 20000, "seeds": 3, "policy": "bc-mlp", "device": "cpu"}}},
            "eval": {"status": "idle", "cli": {"verb": "eval", "args": ["tr_9x"], "opts": {"skill": sid, "split": ["test-id", "test-ood"],
                                                                                          "episodes": 100, "baseline": "scripted"}},
                     "run": {"method": "POST", "path": "/api/v2/robot/evals",
                             "params": {"skill_id": sid, "target": "tr_9x", "splits": ["test_id", "test_ood"], "episodes": 100,
                                        "workers": 6, "baseline": "scripted"}}},
            "export": {"status": "idle", "cli": None, "run": None},
            "deploy": {"status": "idle", "cli": None, "run": None},
        }

    fake.pipeline_state = pipeline_state
    monkeypatch.setitem(sys.modules, "tt_robotics.robot.api", fake)
    monkeypatch.setattr("importlib.util.find_spec", lambda name, *a: object() if name == "tt_robotics.robot.api" else None)


def _preview(api, **body):  # noqa: F811
    return api.post("/api/pipeline/preview", json=body)


def test_preview_of_unedited_params_is_the_steps_own_command(api, robot_state):  # noqa: F811
    sid = api.post("/api/skills", json={"source": "sample", "sample_id": "smp_unit"}).json()["skill_id"]
    for s in api.get(f"/api/skills/{sid}/pipeline").json():
        if s["run"]:
            got = _preview(api, skill_id=sid, key=s["key"], params=s["run"]["params"]).json()
            assert (got["command"], got["argv"]) == (s["command"], s["argv"]), s["key"]


def test_preview_renders_edited_params_through_the_grammar(api, robot_state):  # noqa: F811
    sid = api.post("/api/skills", json={"source": "sample", "sample_id": "smp_unit"}).json()["skill_id"]
    p = {"preset": "quick", "episodes": 200, "source": "scripted", "workers": 12, "seed": 0, "cameras": ["wrist"]}
    got = _preview(api, skill_id=sid, key="dataset", params=p).json()
    assert got["command"] == f"tt robotics demo dataset build {sid} --preset quick --episodes 200 --workers 12"
    assert got["unrendered"] == ["cameras"] and got["missing"] == []   # edited, but no flag in the grammar
    got = _preview(api, skill_id=sid, key="eval", params={"skill_id": sid, "target": "tr_9x", "splits": ["test_id"], "episodes": 100,
                                                          "workers": 6, "baseline": "scripted"}).json()
    assert got["command"] == f"tt robotics demo eval tr_9x --skill {sid} --split test-id --episodes 100 --baseline scripted"
    got = _preview(api, skill_id=sid, key="train", params={"steps": 5000, "seeds": 3}).json()
    assert got["argv"] == ["tt", "robotics", "demo", "train", "ds_8k2m", "--steps", "5000", "--seeds", "3"]


def test_preview_says_what_is_missing_and_refuses_unknown_steps(api, robot_state):  # noqa: F811
    sid = api.post("/api/skills", json={"source": "sample", "sample_id": "smp_unit"}).json()["skill_id"]
    got = _preview(api, skill_id=sid, key="export", params={"format": "mcap"}).json()
    assert got["command"] is None and got["missing"] == ["source"]
    assert _preview(api, skill_id=sid, key="export", params={"source": "ds_8k2m", "format": "mcap"}).json()["command"] == \
        "tt robotics demo export ds_8k2m --format mcap"
    assert _preview(api, skill_id=None, key="setup", params={"no_samples": True}).json()["command"] == "tt robotics demo setup --no-samples"
    assert _preview(api, skill_id=sid, key="skill", params={}).json()["command"] == f"tt robotics demo skill process {sid}"
    r = _preview(api, skill_id=sid, key="fly", params={})
    assert r.status_code == 400 and r.json()["error"]["code"] == "bad_request"
    assert _preview(api, skill_id="sk_nope0000", key="dataset", params={}).status_code == 404
    assert _preview(api, skill_id=None, key="dataset", params={}).status_code == 400


def test_preview_of_new_skill_is_the_ingest_of_a_recorded_file(api):  # noqa: F811
    """DECISIONS 32: a sample renders the path `tt-robotics setup` stored it at; live capture has no CLI form."""
    got = _preview(api, skill_id=None, key="ingest", params={"source": "sample", "sample_id": "smp_unit", "title": "Check candle jars",
                                                             "expert": "Ana Silva", "consent": True}).json()
    assert got["argv"] == ["tt", "robotics", "demo", "ingest", str(config.SAMPLES / "unit.mp4"), "--title", "Check candle jars",
                           "--expert", "Ana Silva", "--consent"]
    got = _preview(api, skill_id=None, key="ingest", params={"source": "upload", "video": "C:\\fakepath\\vase.mp4", "title": "",
                                                             "expert": "  ", "consent": False}).json()
    assert got["command"] == "tt robotics demo ingest vase.mp4"
    got = _preview(api, skill_id=None, key="ingest", params={"source": "upload"}).json()
    assert got["command"] is None and got["missing"] == ["video"]   # no file chosen yet: nothing to copy
    got = _preview(api, skill_id=None, key="ingest", params={"source": "live", "title": "Sort parts"}).json()
    assert got["command"] is None and got["note"] == "live capture runs in the browser; the CLI ingests a recorded file"
    assert _preview(api, skill_id=None, key="ingest", params={"source": "sample", "sample_id": "smp_nope"}).status_code == 404
    assert _preview(api, skill_id=None, key="ingest", params={"source": "fax"}).status_code == 400


def test_preview_of_an_audit_is_the_audit_run_of_the_workers_file(api):  # noqa: F811
    """ui2: Skill -> Audit shows its command before it runs (DECISIONS 25)."""
    sid = api.post("/api/skills", json={"source": "sample", "sample_id": "smp_unit"}).json()["skill_id"]
    got = _preview(api, skill_id=sid, key="audit", params={"video": "C:\\fakepath\\run 2.mp4", "worker": " Sam Okafor "}).json()
    assert got["command"] == commands.audit_run(sid, "run 2.mp4", worker="Sam Okafor")["command"]
    assert got["argv"] == ["tt", "robotics", "demo", "audit", "run", sid, "run 2.mp4", "--worker", "Sam Okafor"]
    assert _preview(api, skill_id=sid, key="audit", params={"video": "run.mp4"}).json()["command"] == f"tt robotics demo audit run {sid} run.mp4"
    got = _preview(api, skill_id=sid, key="audit", params={"worker": "Sam"}).json()
    assert got["command"] is None and got["missing"] == ["video"]   # no file chosen yet
    assert _preview(api, skill_id=None, key="audit", params={"video": "run.mp4"}).status_code == 400
    assert _preview(api, skill_id="sk_nope0000", key="audit", params={"video": "run.mp4"}).status_code == 404

