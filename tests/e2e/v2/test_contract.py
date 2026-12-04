# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""CONTRACT sections 1, 2, 2b and 4 at the API and CLI level: the pieces every 'Done means' flow stands on."""
from __future__ import annotations

import re
import shlex

import pytest

import qa


# ------------------------------------------------------------------------------------ 1. health
def test_health_has_identity(api, rec):
    h = api.get("/api/health").json()
    rec.save("health.json", h)
    assert h.get("ok") is True, h
    missing = {"version", "home", "recipe", "pid"} - set(h)
    if missing:
        qa.not_landed(f"/api/health identity fields {sorted(missing)} (CONTRACT 1)")
    assert re.match(r"^\d+\.\d+\.\d+", h["version"]), h
    assert h["version"].startswith("2."), f"v2 app reports version {h['version']}"
    assert isinstance(h["pid"], int) and h["pid"] > 0, h


# ------------------------------------------------------------------------------------ 2. pipeline steps
def _check_step(step: dict, where: str) -> None:
    missing = STEP_FIELDS_REQUIRED - set(step)
    assert not missing, f"{where}: step {step.get('key')} lacks {sorted(missing)}"
    if step["command"] is None:  # its input does not exist yet: no command to show, nothing to run, and it says why
        assert step["argv"] is None and step["run"] is None, f"{where}: {step['key']} has no command but can run"
        assert (step.get("summary") or "").strip(), f"{where}: {step['key']} says what it needs"
        return
    assert isinstance(step["argv"], list) and all(isinstance(a, str) for a in step["argv"]), step
    assert shlex.split(step["command"]) == step["argv"], (
        f"{where}: command and argv disagree for {step['key']}: {step['command']!r} vs {step['argv']}")
    assert step["argv"][:1] == ["tt"], f"{where}: the shown command is a tt command: {step['command']!r}"
    assert step["status"] in qa.STEP_STATUS, f"{where}: status {step['status']!r}"
    assert re.fullmatch(r"cpu|chip:\d|chips:\d-\d|gpu-host", step["runs_on"]), f"{where}: runs_on {step['runs_on']!r}"
    if step["run"] is not None:
        assert step["run"].get("method") == "POST" and step["run"].get("path", "").startswith("/api/"), step["run"]
        assert isinstance(step["run"].get("params", {}), dict), step["run"]
    for k in ("logs_command", "cancel_command"):
        if step[k]:
            assert shlex.split(step[k])[:1] == ["tt"], f"{where}: {k} is a tt command: {step[k]!r}"


STEP_FIELDS_REQUIRED = qa.STEP_FIELDS


def test_box_pipeline_has_setup_and_one_serve_step_per_group(api, rec):
    body = qa.ok_json(api.get("/api/pipeline"), "GET /api/pipeline (CONTRACT 2)")
    rec.save("pipeline.json", body)
    steps = body if isinstance(body, list) else body.get("steps", [])
    for s in steps:
        _check_step(s, "/api/pipeline")
    keys = [s["key"] for s in steps]
    assert "setup" in keys, keys
    serve = [s for s in steps if s["key"] == "serve" or s["key"].startswith("serve")]
    assert len(serve) == 4, f"one serve step per model group, got {len(serve)}: {keys}"
    seen = {}
    for s in serve:
        a = s["argv"]
        assert a[:2] == ["tt", "serve"] and "--device-id" in a and "--port" in a, s["command"]
        chip = int(a[a.index("--device-id") + 1])
        port = int(a[a.index("--port") + 1])
        seen[chip] = port
        assert s["runs_on"] == f"chip:{chip}", s
    assert seen == {0: 21000, 1: 21010, 2: 21020, 3: 21030}, f"chips and ports as in CONTRACT 6: {seen}"


def test_skill_pipeline_steps_in_order(api, rec, ingested):
    body = qa.ok_json(api.get(f"/api/skills/{ingested.skill_id}/pipeline"), "GET /api/skills/{id}/pipeline (CONTRACT 2)")
    rec.save("skill_pipeline.json", body)
    steps = body if isinstance(body, list) else body.get("steps", [])
    assert [s["key"] for s in steps] == qa.SKILL_STEPS
    for s in steps:
        _check_step(s, f"skill {ingested.skill_id}")
        if s["argv"]:
            assert s["argv"][:2] == ["tt", "tacit"], f"skill steps run through tt tacit: {s['command']}"
    assert ingested.skill_id in steps[0]["command"] or steps[0]["status"] == "done", steps[0]


# ------------------------------------------------------------------------------------ 2. jobs list
def test_jobs_list_filters_and_is_newest_first(api, rec):
    r = qa.need(api.get("/api/jobs", params={"limit": 20}), "GET /api/jobs (CONTRACT 2)")
    assert r.status_code == 200, r.text
    body = r.json()
    rows = body if isinstance(body, list) else body.get("jobs", [])
    rec.save("jobs.json", rows)
    assert len(rows) <= 20
    created = [j.get("created") or j.get("created_at") for j in rows]
    assert all(c is not None for c in created), "each job says when it was created"
    assert created == sorted(created, reverse=True), "newest first"
    for j in rows:
        for k in ("cli", "argv"):
            assert k in j, f"job {j.get('id')} lacks {k} (CONTRACT 2)"
    if rows:
        kind = rows[0]["kind"]
        same = api.get("/api/jobs", params={"kind": kind, "limit": 5}).json()
        same = same if isinstance(same, list) else same.get("jobs", [])
        assert same and all(j["kind"] == kind for j in same), f"kind filter: {[j['kind'] for j in same]}"


def test_unknown_job_is_a_contract_404(api):
    r = api.get("/api/jobs/job_qa0doesnotexist")
    assert r.status_code == 404 and r.json().get("error", {}).get("code") == "not_found", r.text
    r = qa.need(api.get("/api/jobs/job_qa0doesnotexist/log"), "GET /api/jobs/{id}/log (CONTRACT 2)")
    assert r.status_code == 404, r.text


# ------------------------------------------------------------------------------------ 2b. box
def test_box_reports_devices_host_and_who_serves(api, rec):
    box = api.get("/api/box").json()
    rec.save("box.json", box)
    if "devices" not in box or "host_load" not in box:
        qa.not_landed("/api/box devices and host_load telemetry (CONTRACT 2b, DECISIONS 16)")
    assert isinstance(box.get("host"), str), "host stays the hostname (DECISIONS 16)"
    devs = box["devices"]
    assert [d["index"] for d in devs] == [0, 1, 2, 3], f"four chips, 0-based: {devs}"
    for d in devs:
        for k in ("board_type", "temperature_c", "power_w", "aiclk_mhz", "voltage_v"):
            assert k in d, f"chip {d.get('index')} lacks {k}"
    for k in ("cpu_pct", "ram_pct", "ram_gb"):
        assert isinstance(box["host_load"].get(k), (int, float)), f"host_load.{k}: {box['host_load']}"
    groups = box.get("chips") or box.get("groups") or []
    assert groups, f"/api/box lists model groups: {list(box)}"
    for g in groups:
        assert "served_by" in g and "serve_command" in g, f"group lacks served_by/serve_command: {g}"
        assert shlex.split(g["serve_command"])[:2] == ["tt", "serve"], g["serve_command"]


# ------------------------------------------------------------------------------------ 4. the CLI
@pytest.mark.parametrize("verb", qa.TOP_LEVEL_VERBS)
def test_every_forwarded_verb_exists(cli, verb):
    p = cli.run([verb, "--help"], timeout=60)
    assert p.returncode == 0, f"`{cli.via} {verb} --help` exit {p.returncode}: {p.stderr[-400:]}"
    assert p.stdout.strip(), f"`{cli.via} {verb} --help` printed nothing"


def test_usage_error_exits_2(cli):
    p = cli.run(["jobs", "--no-such-flag-qa"], timeout=60)
    assert p.returncode == 2, f"exit {p.returncode} for a usage error: {p.stderr[-400:]}"


def test_app_down_says_how_to_start_it(cli, rec, tmp_path):
    """With no app at the URL, a pipeline verb exits 1 and points at `tt launch tacit` (TT_ROBOTICS_FRONTEND=tt)."""
    p = cli.run(["jobs"], env={"TT_ROBOTICS_URL": "http://127.0.0.1:9", "TT_ROBOTICS_FRONTEND": "tt", "TT_ROBOTICS_HOME": str(tmp_path)},
                timeout=60)
    rec.save("app_down.txt", p)
    assert p.returncode == 1, f"exit {p.returncode}: {p.stderr[-400:]}"
    text = p.stdout + p.stderr
    assert "tt launch tacit" in text, f"hint names the front door: {text[-400:]}"
    assert "Traceback" not in text, text[-800:]


def test_json_output_is_only_json(api, cli, rec):
    p = cli.run(["jobs", "--json"], timeout=60)
    rec.save("jobs_json.txt", p)
    qa.json_stdout(p, f"{cli.via} jobs --json")
    p = cli.run(["status", "--json"], timeout=60)
    rec.save("status_json.txt", p)
    qa.json_stdout(p, f"{cli.via} status --json")


# ------------------------------------------------------------------------------------ 2. failure cards
def test_every_failed_job_carries_a_failure_card(api, rec):
    """Diagnose, don't dump: each failed job on the box has a classified card, not a raw exception string."""
    r = qa.need(api.get("/api/jobs", params={"status": "failed", "limit": 50}), "GET /api/jobs (CONTRACT 2)")
    rows = r.json() if isinstance(r.json(), list) else r.json().get("jobs", [])
    rec.save("failed_jobs.json", rows)
    if not rows:
        pytest.skip("no failed job on this box to inspect")
    for j in rows:
        assert j["status"] == "failed", f"status filter: {j['id']} is {j['status']}"
        qa.check_error_card(j.get("error"))
        lines = qa.job_log(api, j["id"])
        assert any(ln["level"] == "error" for ln in lines), f"{j['id']}: the log holds the error line"
