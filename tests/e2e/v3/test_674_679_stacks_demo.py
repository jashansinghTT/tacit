# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""DEVSTACK-674 and 679: stack files (`serve/stop/status --stack`, CONTRACT 4) and the reference app on one stack file
(`demo`, v3 D7). The read-only checks run anywhere; bringing a stack up or down is the chip owner's (`owner`)."""
from __future__ import annotations

import pytest

import qa3


@pytest.fixture(scope="module")
def reference() -> dict:
    qa3.need_verb("serve")
    if "--stack" not in qa3.help_of("status").out:
        qa3.not_landed("`status --stack`")
    r = qa3.run(["status", "--stack", "reference", "--json"], timeout=120)
    assert r.code == 0, r.text[-1500:]
    return r.doc


@pytest.mark.row("674.4")
def test_status_of_a_stack_lists_its_instances(reference, rec):
    rec.note(str(reference))
    assert {"stack", "path", "instances", "models", "command"} <= set(reference)
    assert reference["stack"] == "reference"
    names = [i["name"] for i in reference["instances"]]
    assert names[:3] == ["vision", "speech", "llm"], names
    for i in reference["instances"]:
        assert qa3.INSTANCE <= set(i), f"{i['name']}: missing {qa3.INSTANCE - set(i)}"
        assert i["state"] in ("running", "absent", "blocked")
        assert i["chips"] and i["port"]
    assert [i["chips"] for i in reference["instances"][:3]] == [[0], [1], [2]]
    running = {i["name"] for i in reference["instances"] if i["state"] == "running"}
    rows = {m["group"] or m["name"] for m in reference["models"]}
    assert running <= rows, f"running instances {running} without rows ({rows})"


@pytest.mark.row("674.4")
def test_the_stacks_api_has_the_ui_s_shape(api, rec):
    r = api.get("/api/robotics/stacks")
    if r.status_code == 404:
        qa3.not_landed("GET /api/robotics/stacks")
    assert r.status_code == 200
    doc = r.json()
    rec.note(str(doc)[:3000])
    names = {s["name"] for s in doc["stacks"]}
    assert {"reference", "policy-perception"} <= names
    for s in doc["stacks"]:
        assert s["state"] in ("up", "partial", "down")
        assert s["commands"]["serve"] == f"tt robotics serve --stack {s['name']}"
        assert s["commands"]["stop"] == f"tt robotics stop --stack {s['name']}"
        for i in s["instances"]:
            assert qa3.INSTANCE <= set(i)


@pytest.mark.row("674.2")
def test_an_unknown_stack_is_a_usage_error(rec):
    if "--stack" not in qa3.help_of("status").out:
        qa3.not_landed("`status --stack`")
    r = qa3.run(["status", "--stack", "qa-no-such-stack"], rec=rec)
    assert r.code == 2, r.text[-800:]
    assert "reference" in r.text and "Traceback" not in r.text


@pytest.mark.row("679.5")
def test_demo_status_says_reference_app_and_names_the_licences(rec):
    """`demo up` says it in full (owner's run); every user sees it in `demo --help` and the licences in `demo status`."""
    r = qa3.run(["demo", "--help"], rec=rec)
    assert r.code == 0 and "not the product" in " ".join(r.out.replace("│", " ").split())
    r = qa3.run(["demo", "status"], rec=rec, timeout=120)
    assert r.code == 0
    assert "non-commercial" in r.text and "HaMeR" in r.text and "VGGT" in r.text


@pytest.mark.row("679.3")
def test_demo_status_json_keeps_the_v2_shape(rec):
    r = qa3.run(["demo", "status", "--json"], rec=rec, timeout=120)
    assert r.code == 0
    d = r.doc
    assert {"version", "home", "recipe", "ready", "degraded", "docker", "app", "groups"} <= set(d)
    groups = {g["name"]: g for g in d["groups"]}
    assert {"vision", "speech", "llm"} <= set(groups)
    for g in d["groups"]:
        assert g["state"] in ("ready", "booting", "absent", "blocked")
        assert {"name", "bundle", "state", "chips", "optional", "members"} <= set(g)


@pytest.mark.row("679.3")
@pytest.mark.owner
def test_a_second_demo_up_starts_nothing(rec):
    before = qa3.docker_names()
    # --yes: with --json there is no one to ask, so without it `demo up` refuses to serve the stack's unverified speech
    # co-host (Nate #11) and to download what it needs (Nate #1)
    r = qa3.run(["demo", "up", "--yes", "--json"], rec=rec, timeout=1800)
    assert r.code == 0, r.text[-2000:]
    r = qa3.run(["demo", "up", "--yes", "--json"], rec=rec, timeout=600)
    assert r.code == 0
    assert qa3.docker_names() >= before
    assert "already running" in r.err or r.doc.get("started") == []
