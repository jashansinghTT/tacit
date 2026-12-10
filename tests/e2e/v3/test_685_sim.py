# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""DEVSTACK-685: `sim MODEL` drives the Robot Lab's MuJoCo scene with a served policy through the contract; without a
task check it is a smoke test and claims no success (v3 D10). The closed loop runs against a CPU reference policy
server that QA_SIM_POLICY_URL names (`python -m tt_robotics_sim.serve --policy best.pt --port P`); no chip. The X-VLA
check reads only its /health and /info."""
from __future__ import annotations

import os

import pytest

import qa3

URL = os.environ.get("QA_SIM_POLICY_URL")


@pytest.fixture(autouse=True)
def _landed():
    if "Arguments" not in qa3.help_of("sim").out:
        qa3.not_landed("`sim MODEL` (a served policy in the simulator)")


def _sim(*args, rec=None) -> qa3.Result:
    return qa3.run(["sim", *args, "--no-video", "--json"], rec=rec, timeout=600)


@pytest.mark.row("685.3")
def test_without_a_task_check_it_is_a_smoke_test_and_claims_nothing(rec):
    if not URL:
        qa3.unavailable("QA_SIM_POLICY_URL is not set (a CPU reference policy server)")
    r = _sim(URL, "--seconds", "5", rec=rec)
    assert r.code == 0, r.text[-1500:]
    d = r.doc
    assert d["kind"] == "policy" and d["state"] == "done"
    assert d["smoke_test"] is True and d["check"] is None and d.get("success") is None
    episodes = d.get("runs") or d["metrics"]["episodes"]   # per-episode results: `runs` since 0354739, `metrics.episodes` before
    assert all(e["success"] is None for e in episodes), "an episode claims success without a task check"
    assert any("smoke test" in n.lower() for n in d["notes"])
    assert "CPU" in d["where"] or "cpu" in d["where"]


@pytest.mark.row("685.1")
def test_full_episodes_with_a_task_check(rec):
    if not URL:
        qa3.unavailable("QA_SIM_POLICY_URL is not set (a CPU reference policy server)")
    r = _sim(URL, "--task-check", "--episodes", "2", rec=rec)
    assert r.code == 0, r.text[-1500:]
    d = r.doc
    assert d["smoke_test"] is False and d["check"] is not None
    assert d["check"]["of"] == 2 and 0 <= d["check"]["passed"] <= 2


@pytest.mark.row("685.3")
def test_a_policy_the_scene_cannot_drive_is_refused_before_any_predict(policy, rec):
    """X-VLA's reduced contract: raw model-space actions the scene cannot apply. Exit 7, nothing ran."""
    spec = qa3.run(["spec", policy["name"], "--json"], timeout=120).doc
    if spec["contract"] != "reduced":
        pytest.skip(f"{policy['name']} is on the full contract; refusing it is not expected")
    r = qa3.run(["sim", policy["name"], "--no-video"], rec=rec, timeout=300)
    assert r.code == 7, r.text[-1500:]
    assert "Nothing ran" in r.text
