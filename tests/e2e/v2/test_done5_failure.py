# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Done 5, failure cards end to end, on a QA app instance started with the test-only fault switch
(DECISIONS 17): `TT_ROBOTICS_FAULT=process tt-robotics serve --port 18714`, then `QA_FAULT_URL=http://127.0.0.1:18714`.

Jobs of a faulted kind fail at their first stage with a classified error, so no model and nothing real is
touched. The browser half is `web/e2e/v2/pipeline.qa.ts` ("live failure").
"""
from __future__ import annotations

import os
import re
import time
from pathlib import Path

import pytest

import qa

pytestmark = pytest.mark.done(5)

FAULT_URL = os.environ.get("QA_FAULT_URL", "").rstrip("/")
KIND = os.environ.get("QA_FAULT_KIND", "process")


@pytest.fixture(scope="module")
def fault_api():
    if not FAULT_URL:
        qa.not_landed("a fault instance to test failure cards on (QA_FAULT_URL, an app started with TT_ROBOTICS_FAULT)")
    if not qa.app_up(FAULT_URL):
        qa.not_landed(f"the fault instance at {FAULT_URL} is not answering")
    with qa.client(FAULT_URL) as c:
        yield c


@pytest.fixture(scope="module")
def failed_job(fault_api):
    video = Path(os.environ.get("QA_VIDEO", qa.DEFAULT_VIDEO))
    with video.open("rb") as f:
        r = fault_api.post("/api/skills", files={"file": (video.name, f, "video/mp4")},
                           data={"title": "Failure card check " + time.strftime("%H%M%S")})
    r.raise_for_status()
    sid = r.json()["skill_id"]
    jid = qa.ok_json(fault_api.post(f"/api/skills/{sid}/process"), "POST /api/skills/{id}/process")["job_id"]
    try:
        try:
            job = qa.wait_job(fault_api, jid, 90)   # a faulted job fails at its first stage, in seconds
        except TimeoutError:
            qa.not_landed(f"TT_ROBOTICS_FAULT={KIND} (DECISIONS 17): the job is still running after 90 s")
        if job["status"] == "done":
            qa.not_landed(f"TT_ROBOTICS_FAULT={KIND} (DECISIONS 17): the job finished instead of failing")
        if not isinstance(job.get("error"), dict):
            qa.not_landed(f"the failure card (CONTRACT 2 error object); error is still {type(job.get('error')).__name__}")
        yield sid, job
    finally:
        fault_api.delete(f"/api/skills/{sid}")


def test_faulted_job_fails_with_a_classified_card(fault_api, failed_job, rec):
    sid, job = failed_job
    rec.save("job.json", job)
    assert job["status"] == "failed", f"TT_ROBOTICS_FAULT={KIND} makes the job fail: {job['status']}"
    qa.check_error_card(job.get("error"))
    err = job["error"]
    assert err["consequence"].strip(), "the card says what still stands"
    assert err["log_path"] and Path(err["log_path"]).is_file(), f"log_path points at the job's log: {err['log_path']}"
    lines = qa.job_log(fault_api, job["id"])
    rec.save("log.json", lines)
    errors = [ln for ln in lines if ln["level"] == "error"]
    assert errors, "the log holds the error line"
    if "line" in err["evidence"]:
        assert any(str(ln["n"]) in err["evidence"] for ln in errors), "the evidence cites the error's log line"
    assert job.get("cli", "").startswith("tt tacit "), f"a failed job still says its command: {job.get('cli')}"


def test_cli_prints_the_card_not_a_traceback(fault_api, cli, rec):
    video = Path(os.environ.get("QA_VIDEO", qa.DEFAULT_VIDEO))
    p = cli.run(["skill", "ingest", str(video), "--title", "Failure card check (CLI)"], timeout=300,
                env={"TT_ROBOTICS_URL": FAULT_URL, "TT_ROBOTICS_HOME": str(qa.EMPTY_HOME)})
    rec.save("ingest_fault.txt", p)
    assert p.returncode == 1, f"a failed job exits 1 (got {p.returncode})"
    out = p.stdout + p.stderr
    assert "Traceback" not in out, out[-1500:]
    jid = next(iter(re.findall(r"\bjob_[0-9a-z]{2,16}\b", out)), None)
    sid = next(iter(re.findall(r"\bsk_[0-9a-z]{2,16}\b", out)), None)
    if jid:
        cause = fault_api.get(f"/api/jobs/{jid}").json()["error"]["cause"]
        assert cause in out, f"the terminal shows the same cause as the UI: {cause!r}"
    assert "tt tacit logs" in out or "logs" in out.lower(), "and how to see the log"
    if sid:
        fault_api.delete(f"/api/skills/{sid}")


def test_logs_command_shows_the_error(fault_api, failed_job, cli, rec):
    _, job = failed_job
    p = cli.run(["logs", job["id"]], timeout=60, env={"TT_ROBOTICS_URL": FAULT_URL, "TT_ROBOTICS_HOME": str(qa.EMPTY_HOME)})
    rec.save("logs.txt", p)
    assert p.returncode == 0, p.stderr[-400:]
    last_error = [ln for ln in qa.job_log(fault_api, job["id"]) if ln["level"] == "error"][-1]
    assert last_error["text"] in p.stdout, "`logs` prints the same error line the UI shows"
