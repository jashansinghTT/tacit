# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""DEVSTACK-680 and 685: the chips' holders (read from sysfs and /proc, never by opening a chip, v3 D17), the tasks,
and (QA_LOAD=1) a short CPU training run played back in its simulator. Nothing here touches a chip."""
from __future__ import annotations

import json

import pytest

import qa3


@pytest.mark.row("680.3")
def test_the_chips_api_names_every_holder(api, status, rec):
    r = api.get("/api/robotics/chips")
    if r.status_code == 404:
        qa3.not_landed("GET /api/robotics/chips")
    assert r.status_code == 200
    chips = r.json()["chips"]
    rec.note(json.dumps(chips, indent=1))
    assert [c["id"] for c in chips] == [0, 1, 2, 3]
    for c in chips:
        assert {"id", "free", "holder", "watchers", "card", "firmware", "temp_c", "power_w"} <= set(c)
        assert c["free"] == (c["holder"] is None), c
    used = {chip for m in status["models"] for chip in m["chips"]}
    for c in chips:
        if c["id"] in used:
            assert not c["free"], f"chip {c['id']} serves a model but /chips says free"
    assert sorted(c["id"] for c in chips if c["free"]) == sorted(status["free_chips"])


@pytest.mark.row("680.6")
def test_train_lists_its_tasks(rec):
    qa3.need_verb("train")
    r = qa3.run(["train", "--list", "--json"], rec=rec, timeout=120)
    assert r.code == 0, r.text[-1500:]
    d = r.doc
    names = [t["name"] for t in d["tasks"]]
    assert "cartpole" in names
    for t in d["tasks"]:
        assert {"name", "title", "env", "about", "num_envs", "num_steps", "iterations", "needs", "reference"} <= set(t)


@pytest.mark.row("680.UI")
def test_the_train_api_lists_the_same_tasks(api, rec):
    qa3.need_verb("train")
    r = api.get("/api/robotics/train/tasks")
    if r.status_code == 404:
        qa3.not_landed("GET /api/robotics/train/tasks")
    assert r.status_code == 200
    cli = qa3.run(["train", "--list", "--json"], timeout=120).doc
    assert [t["name"] for t in r.json()["tasks"]] == [t["name"] for t in cli["tasks"]]


@pytest.mark.row("680.2")
@pytest.mark.load
def test_a_short_cpu_run_checkpoints_and_plays_back(tmp_path, rec):
    """cartpole on the CPU (no chip), a few iterations; then `sim --checkpoint` plays it without a video."""
    qa3.need_verb("train")
    r = qa3.run(["train", "cartpole", "--backend", "cpu", "--iterations", "5", "--json"], rec=rec, timeout=1800)
    assert r.code == 0, r.text[-2000:]
    run = r.doc
    assert run["state"] == "done" and run["backend"] == "cpu" and run["chips"] == []
    assert run["checkpoint"] and "CPU" in run["where"]
    qa3.need_verb("sim")
    r = qa3.run(["sim", "--checkpoint", run["id"], "--episodes", "4", "--no-video", "--json"], rec=rec, timeout=900)
    assert r.code == 0, r.text[-2000:]
    sim = r.doc
    assert sim["state"] == "done" and sim["run"] == run["id"] and sim["video"] is None
    assert sim["metrics"]["episodes"] == 4
