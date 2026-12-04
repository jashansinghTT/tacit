# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""CONTRACT 2 on a real job, without needing the models: upload a clip, start processing, watch the job's
typed WebSocket events and stored log, cancel it, and check the pipeline step tells the same story.

On the real stack this briefly uses the vision models (read-only) before the cancel; on a QA instance
without models the job runs degraded, which is just as good for these checks.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import shlex
import threading
import time
from pathlib import Path

import pytest
import websockets

import qa

pytestmark = pytest.mark.done(5)


@pytest.fixture(scope="module")
def upload(api):
    video = Path(os.environ.get("QA_VIDEO", qa.DEFAULT_VIDEO))
    with video.open("rb") as f:
        r = api.post("/api/skills", files={"file": (video.name, f, "video/mp4")},
                     data={"title": "Job and log check " + time.strftime("%H%M%S")})
    r.raise_for_status()
    sid = r.json()["skill_id"]
    yield sid
    api.delete(f"/api/skills/{sid}")


def test_process_job_streams_cancels_and_keeps_its_log(api, upload, rec):
    sid = upload
    step = next(s for s in qa.ok_json(api.get(f"/api/skills/{sid}/pipeline"), "skill pipeline") if s["key"] == "skill")
    rec.save("step_before.json", step)
    assert step["run"] and step["run"]["path"] == f"/api/skills/{sid}/process", step["run"]
    body = qa.ok_json(api.post(step["run"]["path"], json=step["run"].get("params") or {}), step["run"]["path"])
    jid = body["job_id"]
    msgs: list[dict] = []
    stop = threading.Event()

    async def watch():
        async with websockets.connect(f"{qa.WS_BASE}/ws/jobs/{jid}", open_timeout=10, max_size=2**24) as ws:
            while not stop.is_set():
                try:
                    m = json.loads(await asyncio.wait_for(ws.recv(), timeout=1.0))
                except asyncio.TimeoutError:
                    continue
                except websockets.ConnectionClosed:
                    return
                msgs.append(m)
                if "type" not in m and m.get("status") in qa.TERMINAL:
                    return

    t = threading.Thread(target=lambda: asyncio.run(watch()), daemon=True)
    t.start()

    # the snapshot carries the command, its argv and the log tail
    snap = api.get(f"/api/jobs/{jid}").json()
    if snap.get("status") == "failed" and "TT_ROBOTICS_FAULT" in str(snap.get("error")):
        pytest.skip("this app faults process jobs (TT_ROBOTICS_FAULT): run this check against an app without it")
    rec.save("snapshot_start.json", snap)
    assert snap["cli"] == step["command"], f"job.cli {snap['cli']!r} == the step's command {step['command']!r}"
    assert snap["argv"] == step["argv"] and shlex.split(snap["cli"]) == snap["argv"]
    assert isinstance(snap.get("log_tail"), list), "log_tail in the snapshot"

    # let it write some log, then cancel
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline and not any(m.get("type") == "log" for m in msgs):
        time.sleep(0.5)
    assert any(m.get("type") == "log" for m in msgs), "typed log events arrive on the socket while the job runs"
    c = api.post(f"/api/jobs/{jid}/cancel")
    qa.need(c, "POST /api/jobs/{id}/cancel")
    assert c.status_code == 200 and c.json()["status"] in ("cancelling", "cancelled"), c.text
    job = qa.wait_job(api, jid, 120)
    stop.set()
    t.join(timeout=10)
    rec.save("ws.json", msgs)
    rec.save("job.json", job)
    assert job["status"] == "cancelled", job["status"]
    statuses = [m.get("status") for m in msgs if "type" not in m]
    assert "cancelling" in statuses or statuses[-1:] == ["cancelled"], f"states seen on the socket: {statuses}"

    lines = qa.job_log(api, jid)
    rec.save("log.json", lines)
    assert lines, "the log is kept after a cancel"
    for ln in lines:
        qa.check_log_line(ln)
    ns = [ln["n"] for ln in lines]
    assert ns == sorted(ns) and len(set(ns)) == len(ns), "line numbers increase"
    by_n = {ln["n"]: ln["text"] for ln in lines}
    for m in (m for m in msgs if m.get("type") == "log"):
        assert by_n.get(m["n"]) == m["text"], f"socket line {m['n']} is the stored line"
    assert [x["text"] for x in job["log_tail"]] == [ln["text"] for ln in lines[-50:]], "log_tail = last 50 lines"
    page = api.get(f"/api/jobs/{jid}/log", params={"after": ns[len(ns) // 2]}).json()
    assert [ln["n"] for ln in page["lines"]] == [n for n in ns if n > ns[len(ns) // 2]], "after= pages the log"

    # the step and the skill agree
    step2 = next(s for s in api.get(f"/api/skills/{sid}/pipeline").json() if s["key"] == "skill")
    rec.save("step_after.json", step2)
    assert step2["status"] == "cancelled" and step2["job_id"] == jid, step2
    assert "cancel" in step2["summary"].lower(), f"the step says it was cancelled: {step2['summary']!r}"
    assert api.get(f"/api/skills/{sid}").json()["status"] == "draft", "a cancelled skill goes back to draft"
    for k in ("logs_command", "cancel_command"):
        assert step2[k] and jid in step2[k], f"{k} names the job: {step2[k]!r}"

    # listed, filterable
    listed = api.get("/api/jobs", params={"skill_id": sid, "limit": 5}).json()
    listed = listed if isinstance(listed, list) else listed.get("jobs", [])
    assert listed and listed[0]["id"] == jid, "the job is the newest for its skill"
    again = api.post(f"/api/jobs/{jid}/cancel")
    assert again.status_code == 409 and again.json()["error"]["code"] == "not_running", again.text


def test_every_shown_command_can_be_run(api, cli, rec):
    """What you copy is what Run runs: every `tt tacit …` command the API shows names a verb the CLI has."""
    shown = [s["command"] for s in qa.ok_json(api.get("/api/pipeline"), "GET /api/pipeline")]
    sk = (api.get("/api/skills", params={"include_test": True}).json() or [])
    if sk:
        shown += [s["command"] for s in api.get(f"/api/skills/{sk[0]['id']}/pipeline").json() if s.get("command")]
        shown += [s[k] for s in api.get(f"/api/skills/{sk[0]['id']}/pipeline").json()
                  for k in ("logs_command", "cancel_command") if s.get(k)]
    verbs = set()
    for c in shown:
        a = shlex.split(c)
        if a[:2] == ["tt", "tacit"]:
            words = []
            for w in a[2:4]:
                if not re.fullmatch(r"[a-z][a-z-]*", w):
                    break
                words.append(w)
            verbs.add(" ".join(words))
    rec.save("verbs.json", sorted(verbs))
    for v in sorted(verbs):
        p = cli.run([*v.split(), "--help"], timeout=60)   # a missing verb reports as not landed
        assert p.returncode == 0, f"`{cli.via} {v} --help` exit {p.returncode}: {p.stderr[-300:]}"
