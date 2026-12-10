# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""DEVSTACK-677: `status` is everything robotics that runs here (v3 D4), one row per model and per co-host member, with
the chips docker gave its container and an endpoint that answers; `logs` reads a model's container. Read-only."""
from __future__ import annotations

import socket
import threading
import time
from urllib.parse import urlparse

import httpx
import pytest

import qa3


@pytest.mark.row("677.2")
def test_status_json_has_the_stable_shape(status, rec):
    rec.note(str({k: v for k, v in status.items() if k != "models"}))
    assert {"models", "app", "free_chips", "command"} <= set(status)
    assert status["command"] == "tt robotics status"
    assert {"running", "url", "command"} <= set(status["app"])
    if status["models"] and "bundle" not in status["models"][0]:
        qa3.not_landed("`bundle` on status rows (core 53a21ab)")
    for m in status["models"]:
        assert qa3.RUNNING_ROW <= set(m), f"{m.get('name')}: missing {qa3.RUNNING_ROW - set(m)}"
        assert m["health"] in qa3.HEALTH
        assert m["role"] in ("policy", "perception", None)
        assert m["commands"]["logs"].startswith("tt robotics logs ")
        assert m["commands"]["stop"].startswith("tt robotics stop ")
        assert m["bundle"], f"{m['name']}: no bundle (CONTRACT 2, core 53a21ab)"


@pytest.mark.row("677.1")
def test_one_row_per_model_with_the_chips_docker_gave_it(status, rec):
    rows = status["models"]
    if not rows:
        qa3.unavailable("nothing serves on this box")
    names = [m["name"] for m in rows]
    assert len(names) == len(set(names)), f"duplicate names: {names}"
    by_container: dict[str, list[dict]] = {}
    for m in rows:
        by_container.setdefault(m["container"], []).append(m)
    for container, members in by_container.items():
        chips = qa3.docker_chips(container)
        rec.note(f"{container}: docker chips {chips}; rows {[(m['name'], m['chips'], m['endpoint']) for m in members]}")
        for m in members:
            assert m["chips"] == chips, f"{m['name']}: status says chips {m['chips']}, docker gave {chips}"
        if len(members) > 1:   # a co-host: each member its own row and endpoint, one group, the co-host's commands
            assert len({m["endpoint"] for m in members}) == len(members), f"{container}: members share an endpoint"
            assert len({m["group"] for m in members}) == 1 and members[0]["group"]
            assert all(m["commands"]["stop"] == f"tt robotics stop {m['group']}" for m in members)
    used = {c for m in rows for c in m["chips"]}
    assert set(status["free_chips"]).isdisjoint(used), f"free {status['free_chips']} but used {sorted(used)}"


@pytest.mark.row("677.1")
def test_every_ready_endpoint_answers(status, rec):
    for m in status["models"]:
        if m["health"] != "ready":
            continue
        u = urlparse(m["endpoint"])
        with socket.create_connection((u.hostname, u.port), timeout=5):
            pass
        r = httpx.get(m["endpoint"].rstrip("/") + "/health" if not u.path.endswith("/v1") else m["endpoint"] + "/models",
                      timeout=10)
        rec.note(f"{m['name']} {m['endpoint']} -> HTTP {r.status_code}")
        assert r.status_code < 500, f"{m['name']} is ready but {m['endpoint']} answers {r.status_code}"


@pytest.mark.row("677.UI")
def test_the_api_shows_the_same_rows(status, api, rec):
    r = api.get("/api/robotics/status")
    assert r.status_code == 200, r.text[:500]
    doc = r.json()
    rec.note(f"GET /api/robotics/status -> {[(m['name'], m['health']) for m in doc['models']]}")
    assert [(m["name"], m["chips"], m["endpoint"], m["container"]) for m in doc["models"]] == \
        [(m["name"], m["chips"], m["endpoint"], m["container"]) for m in status["models"]]
    assert doc["command"] == status["command"]


@pytest.mark.row("677.UI")
def test_logs_of_a_model_and_of_a_co_host_member(status, api, rec):
    if not status["models"]:
        qa3.unavailable("nothing serves on this box")
    one = status["models"][0]
    r = qa3.run(["logs", one["name"], "--tail", "3"], rec=rec)
    assert r.code == 0, r.text[-1000:]
    assert len([ln for ln in r.out.splitlines() if ln.strip()]) <= 3
    member = next((m for m in status["models"] if m["group"] and m["name"] != m["group"]), None)
    if member:
        r = qa3.run(["logs", member["name"], "--tail", "1"], rec=rec)
        assert r.code == 0 and "co-host" in r.err
    r = api.get(f"/api/robotics/logs/{one['name']}", params={"tail": 3})
    rec.note(f"GET /api/robotics/logs/{one['name']}?tail=3 -> {r.status_code} {r.text[:400]}")
    assert r.status_code == 200
    doc = r.json()
    assert doc["command"] == f"tt robotics logs {one['commands']['logs'].split()[-1]} --follow"
    assert len(doc["lines"]) <= 3


def test_logs_of_nothing_says_where_to_look(api, rec):
    r = qa3.run(["logs", "qa-nothing-runs-under-this-name"], rec=rec)
    assert r.code == 1
    assert "tt robotics status" in r.text or "tt-robotics status" in r.text
    assert "Traceback" not in r.text
    r = api.get("/api/robotics/logs/qa-nothing-runs-under-this-name")
    assert r.status_code == 404


@pytest.mark.row("677.4")
@pytest.mark.load
def test_a_member_in_a_long_request_is_busy_then_ready(status, rec):
    """Hold one ordinary TTS request on S2 Pro (about 25 s) and watch its row; Whisper in the same co-host stays ready."""
    rows = {m["name"]: m for m in status["models"]}
    if "s2pro" not in rows or rows["s2pro"]["health"] != "ready":
        qa3.unavailable("S2 Pro is not serving ready")
    done: dict = {}

    def speak():
        t0 = time.monotonic()
        r = httpx.post(rows["s2pro"]["endpoint"] + "/v1/tts", timeout=300,
                       json={"text": "A robot learns a task by watching a person do it. Then it practises in simulation.",
                             "format": "wav"})
        done.update(code=r.status_code, seconds=round(time.monotonic() - t0, 1))

    th = threading.Thread(target=speak, daemon=True)
    th.start()
    seen = []
    for _ in range(90):
        r = qa3.run(["status", "--json"])
        d = {m["name"]: m for m in r.doc["models"]}
        seen.append((time.strftime("%H:%M:%S", time.gmtime()), d["s2pro"]["health"], d["s2pro"]["why"],
                     d.get("whisper", {}).get("health")))
        if done and d["s2pro"]["health"] == "ready":
            break
        time.sleep(1)
    th.join(timeout=300)
    rec.note(f"tts: {done}\n" + "\n".join(map(str, seen)))
    assert done.get("code") == 200
    assert any(s[1] == "busy" for s in seen), "S2 Pro never showed busy during the request"
    assert seen[-1][1] == "ready"
    assert all(s[3] in (None, "ready") for s in seen), "Whisper changed while S2 Pro was busy"
