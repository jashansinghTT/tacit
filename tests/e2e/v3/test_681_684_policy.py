# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""DEVSTACK-681 to 684 on the policy that serves here (X-VLA on chip 3 today; a GR00T if one starts): `spec`, `check`
and a short `bench`, all through the one policy-server contract (v3 D8). Read-only: one request at a time."""
from __future__ import annotations

import json
import shlex
import subprocess

import pytest

import qa3


@pytest.fixture(scope="module")
def spec(policy) -> dict:
    qa3.need_verb("spec")
    r = qa3.run(["spec", "--json"], timeout=120)
    assert r.code == 0, r.text[-1500:]
    return r.doc


@pytest.fixture(scope="module")
def checked(policy) -> dict:
    qa3.need_verb("check")
    r = qa3.run(["check", "--json"], timeout=300)
    assert r.code == 0, r.text[-2000:]
    return r.doc


@pytest.mark.row("682.2")
def test_spec_reads_the_running_policy(spec, policy, rec):
    rec.note(json.dumps(spec, indent=1)[:4000])
    assert {"model", "name", "url", "contract", "cameras", "state", "instruction", "actions", "horizon", "notes"} <= set(spec)
    assert spec["url"] == policy["endpoint"]
    assert spec["contract"] in ("full", "reduced")
    assert spec["cameras"] and spec["actions"] and isinstance(spec["horizon"], int) and spec["horizon"] > 0
    if spec["contract"] == "reduced":
        assert any("adapter" in n for n in spec["notes"]), "a reduced contract must say it comes from the adapter"


@pytest.mark.row("682.UI")
def test_the_spec_api_is_the_same_document(spec, api, rec):
    r = api.get("/api/robotics/spec")
    if r.status_code == 404 and r.json().get("detail") == "Not Found":
        qa3.not_landed("GET /api/robotics/spec")
    assert r.status_code == 200, r.text[:500]
    doc = r.json()
    assert doc.pop("command").startswith("tt robotics spec")
    assert doc == spec


def test_spec_of_an_endpoint_that_does_not_answer_says_so(rec):
    qa3.need_verb("spec")
    r = qa3.run(["spec", "http://127.0.0.1:9", "--json"], rec=rec)
    assert r.code != 0
    d = r.doc
    assert d["ok"] is False and "127.0.0.1:9" in json.dumps(d["error"])
    assert "Traceback" not in r.err


@pytest.mark.row("683.1")
def test_check_passes_and_reports_shape_and_timing(checked, spec, rec):
    rec.note(json.dumps({k: v for k, v in checked.items() if k != "curl"}, indent=1))
    assert checked["ok"] and checked["sent"] and checked["shape_ok"] and checked["finite"]
    assert checked["horizon"] == spec["horizon"]
    assert set(checked["actions"]) == {a["name"] for a in spec["actions"]}
    for name, shape in checked["actions"].items():
        assert shape[0] == spec["horizon"], f"{name}: {shape[0]} steps, the spec says {spec['horizon']}"
    t = checked["timing_ms"]
    assert t["client"] > 0 and t["server"] > 0 and t["client"] >= t["server"]


@pytest.mark.row("683.3")
def test_the_printed_curl_works_when_pasted(checked, rec):
    p = subprocess.run(["bash", "-c", checked["curl"]], capture_output=True, text=True, timeout=120)
    rec.note(f"$ {checked['curl']}\nexit {p.returncode}\n{p.stdout[:600]}{p.stderr[-600:]}")
    assert p.returncode == 0
    body = json.loads(p.stdout)
    assert "actions" in body


def _contract_body(checked: dict, spec: dict) -> dict:
    """The demo request as a contract /predict body ({images: {camera: …}, state: {group: …}, instruction})."""
    wire = json.load(open(checked["payload"]))
    images = wire["images"]
    if isinstance(images, list):           # a reduced server's wire form: cameras in the spec's order
        images = {c["name"]: images[i] for i, c in enumerate(spec["cameras"])}
    state = wire["state"]
    if isinstance(state, list):
        state = {spec["state"][0]["name"]: state}
    return {"images": images, "state": state, "instruction": wire.get("instruction", "")}


@pytest.mark.row("683.2")
def test_a_missing_camera_fails_naming_it(checked, spec, tmp_path, rec):
    body = _contract_body(checked, spec)
    gone = spec["cameras"][-1]["name"]
    body["images"].pop(gone)
    f = tmp_path / "no-camera.json"
    f.write_text(json.dumps(body))
    r = qa3.run(["check", "--observation", str(f), "--json"], rec=rec, timeout=120)
    assert r.code == 1, r.text[-1500:]
    d = r.doc
    assert d["ok"] is False and d["sent"] is False
    assert any(e["field"] == f"images.{gone}" for e in d["errors"]), d["errors"]


@pytest.mark.row("683.2")
def test_a_wrong_state_width_fails_naming_it(checked, spec, tmp_path, rec):
    body = _contract_body(checked, spec)
    group = spec["state"][0]["name"]
    body["state"][group] = [0.0] * 25
    f = tmp_path / "wide-state.json"
    f.write_text(json.dumps(body))
    r = qa3.run(["check", "--observation", str(f), "--json"], rec=rec, timeout=120)
    assert r.code == 1, r.text[-1500:]
    d = r.doc
    assert d["ok"] is False
    assert any(e["field"] == f"state.{group}" for e in d["errors"]), d["errors"]


@pytest.mark.row("684.1")
def test_a_short_bench_splits_the_latencies_and_gives_the_control_rate(policy, rec):
    qa3.need_verb("bench")
    r = qa3.run(["bench", "-n", "5", "--warmup", "1", "--json"], rec=rec, timeout=600)
    assert r.code == 0, r.text[-1500:]
    d = r.doc
    assert d["n"] == 5 and d["errors"] == 0
    lat = d["latency_ms"]
    assert lat["client"]["p50"] > 0 and lat["client"]["n"] == 5
    assert lat["server"]["p50"] > 0
    c = d["control"]
    assert c["horizon"] > 0 and c["requery_hz"] > 0 and c["explain"]
    assert d["load"] is False and d["loaded"] is None


@pytest.mark.row("683.UI")
def test_check_through_the_api_is_a_job_running_the_shown_command(api, policy, rec):
    import time
    r = api.post("/api/robotics/check", json={})
    if r.status_code in (404, 501):
        qa3.not_landed("POST /api/robotics/check")
    assert r.status_code == 200, r.text[:500]
    job = r.json()["job"]
    assert job["cli"].startswith("tt robotics check")
    for _ in range(120):
        j = api.get(f"/api/jobs/{job['id']}").json()
        if j["status"] in ("done", "failed", "cancelled"):
            break
        time.sleep(1)
    rec.note(f"{job['cli']} -> {j['status']} {shlex.quote(json.dumps(j.get('result'))[:800])}")
    assert j["status"] == "done", j
    assert j["result"]["ok"] is True
