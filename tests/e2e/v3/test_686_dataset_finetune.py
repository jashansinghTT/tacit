# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""DEVSTACK-686: `dataset validate` names every field a dataset misses against a policy's spec (LeRobot and ROS 2),
`dataset convert` writes a dataset that validates, `finetune` says honestly that no backend exists (exit 7, v3 D10).
Device-free: the specs are the recorded /info of tests/fixtures/policy, except the served-policy check."""
from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

import qa3

FIX = Path(__file__).resolve().parents[2] / "fixtures"
N17 = str(FIX / "policy" / "GR00T-N1.7-3B-p150")


@pytest.fixture(autouse=True)
def _landed():
    qa3.need_verb("dataset", "validate")


def validate(path: Path, *args: str, rec=None) -> qa3.Result:
    return qa3.run(["dataset", "validate", str(path), *args, "--json"], rec=rec, timeout=300)


@pytest.mark.row("686.1")
@pytest.mark.parametrize("name", ["lerobot-v3-droid", "ros2-droid"])
def test_a_dataset_that_fits_validates(name, rec):
    r = validate(FIX / "datasets" / name, "--spec", N17, rec=rec)
    assert r.code == 0, r.text[-1500:]
    d = r.doc
    assert d["ok"] is True and d["errors"] == []
    assert d["dataset"]["format"] == ("lerobot" if name.startswith("lerobot") else "ros2")
    assert all(f["ok"] for f in d["fields"])
    assert d["command"].startswith("tt robotics dataset validate ")


@pytest.mark.row("686.1")
def test_a_lerobot_mismatch_names_each_field(rec):
    r = validate(FIX / "datasets" / "lerobot-v21-mismatch", "--spec", N17, rec=rec)
    assert r.code == 1, r.text[-1500:]
    d = r.doc
    got = {(e["field"], e["problem"]) for e in d["errors"]}
    want = {("images.wrist_image_left", "missing camera"), ("images.exterior_image_1_left", "wrong frame size"),
            ("state.gripper_position", "missing state group"), ("state.joint_position", "wrong state width"),
            ("actions.eef_9d", "missing action group"), ("actions.joint_position", "wrong action width")}
    assert want <= got, f"missing from the report: {want - got}"
    card = json.dumps(d["error"])
    assert all(field in card for field, _ in want), "the failure card does not name every field"


@pytest.mark.row("686.1")
def test_a_ros2_mismatch_names_each_field_and_map_pairs_them(rec):
    bag = FIX / "datasets" / "ros2-mismatch.mcap"
    r = validate(bag, "--spec", N17, rec=rec)
    assert r.code == 1
    fields = {e["field"] for e in r.doc["errors"]}
    assert {"images.exterior_image_1_left", "state.joint_position", "actions.joint_position"} <= fields


@pytest.mark.row("686.1")
def test_convert_writes_a_dataset_that_validates(tmp_path, rec):
    qa3.need_verb("dataset", "convert")
    dst = tmp_path / "droid-lerobot"
    r = qa3.run(["dataset", "convert", str(FIX / "datasets" / "ros2-droid"), str(dst), "--to", "lerobot", "--json"],
                rec=rec, timeout=300)
    assert r.code == 0, r.text[-1500:]
    c = r.doc
    assert c["ok"] and c["frames"] == c["dst"]["frames"] == 16 and c["dropped"] == 0
    assert c["next"].startswith(f"tt robotics dataset validate {dst}")
    r = validate(dst, "--spec", N17, rec=rec)
    assert r.code == 0 and r.doc["ok"]


@pytest.mark.row("686.1")
def test_a_dataset_against_the_served_policy(policy, rec):
    """X-VLA's fixture against the policy that serves (its live /info), when that policy is X-VLA."""
    if policy["model"] != "changh95/xvla-base-p150":
        pytest.skip(f"the served policy is {policy['model']}, the fixture is X-VLA's")
    r = validate(FIX / "datasets" / "lerobot-v3-xvla", "--model", policy["name"], rec=rec)
    assert r.code == 0, r.text[-1500:]
    assert r.doc["policy"]["url"] == policy["endpoint"]


@pytest.mark.row("686.2")
def test_finetune_says_why_not_and_what_a_job_needs(rec):
    qa3.need_verb("finetune")
    r = qa3.run(["finetune", "--list", "--json"], rec=rec)
    assert r.code == 0
    fams = r.doc["families"]
    assert fams and all(f["available"] is False for f in fams) and r.doc["why_not"]
    r = qa3.run(["finetune", "changh95/GR00T-N1.6-3B-p150", "--dataset", str(FIX / "datasets" / "lerobot-v3-droid"),
                 "--json"], rec=rec)
    assert r.code == 7, r.text[-1500:]
    d = r.doc
    assert d["ok"] is False and d["job"]["kind"] == "finetune" and d["job"]["target"] == "local"
    assert "Nothing was started" in json.dumps(d["error"])


@pytest.mark.row("686.UI")
def test_the_api_validates_as_a_job_running_the_shown_command(api, rec):
    r = api.post("/api/robotics/dataset/validate",
                 json={"path": str(FIX / "datasets" / "lerobot-v21-mismatch"), "spec": N17})
    if r.status_code == 404 and r.json().get("detail") == "Not Found":
        qa3.not_landed("POST /api/robotics/dataset/validate")
    assert r.status_code == 200, r.text[:500]
    job = r.json()["job"]
    assert job["cli"].startswith("tt robotics dataset validate ")
    for _ in range(120):
        j = api.get(f"/api/jobs/{job['id']}").json()
        if j["status"] in ("done", "failed", "cancelled"):
            break
        time.sleep(1)
    rec.note(f"{job['cli']} -> {j['status']}: {json.dumps(j.get('error'))[:1500]}")
    assert j["status"] == "failed"
    assert "images.wrist_image_left" in j["error"]["detail"]
    r = api.get("/api/robotics/finetune")
    assert r.status_code == 200 and r.json()["command"].startswith("tt robotics finetune")
