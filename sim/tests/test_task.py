# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import json

import pytest

from tt_robotics_sim import task
from tt_robotics_sim.task import TaskError


def test_default_spec_round_trip(tmp_path, sort2):
    spec = task.default_spec(sort2, skill_id="sk_test")
    assert spec["version"] == 1 and spec["skill_id"] == "sk_test"
    assert [o["name"] for o in spec["scene"]["objects"]] == ["bracket", "bolt"]
    assert [o["shape"] for o in spec["scene"]["objects"]] == ["box", "cylinder"]
    kit = task.default_spec([{"op": "pick", "object": "scissors"}, {"op": "place", "target": "tray"}])
    assert kit["scene"]["objects"][0]["shape"] == "slim_box"
    assert [b["name"] for b in spec["scene"]["bins"]] == ["left bin", "right bin"]
    path = task.save(spec, tmp_path / "task.json")
    assert task.load(path) == spec
    # A partial spec gets the defaults filled in.
    assert task.validate({"version": 1, "program": sort2}) == task.default_spec(sort2)


def test_split_seeds_are_disjoint(sort2):
    spec = task.default_spec(sort2)
    seen = {}
    for split in ("val", "test_id", "test_ood"):
        seen[split] = set(task.split_seeds(spec, split))
    seen["train"] = set(s for d in range(100) for s in task.split_seeds(spec, "train", 1000, dataset_seed=d))
    names = list(seen)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            assert not seen[a] & seen[b], (a, b)
    assert len(task.split_seeds(spec, "val")) == 50 and len(task.split_seeds(spec, "test_id")) == 100
    assert task.split_seeds(spec, "test_id", 3) == [3_000_000, 3_000_001, 3_000_002]
    # v1 evaluation seeds (0..N-1) are outside every split.
    assert min(min(s) for s in seen.values()) >= 1_000_000
    with pytest.raises(TaskError):
        task.split_seeds(spec, "test_id", 1_000_001)
    with pytest.raises(TaskError):
        task.split_seeds(spec, "train")
    with pytest.raises(TaskError):
        task.split_seeds(spec, "holdout", 3)


def test_hash_ignores_skill_and_tracks_episode_changes(sort2):
    a = task.default_spec(sort2, "sk_a")
    b = task.default_spec(sort2, "sk_b")
    assert task.task_hash(a) == task.task_hash(b) and len(task.task_hash(a)) == 12
    c = json.loads(json.dumps(a))
    c["scene"]["spawn"]["x"] = [0.33, 0.50]
    assert task.task_hash(task.validate(c)) != task.task_hash(a)


@pytest.mark.parametrize("change, message", [
    (lambda s: s.update(version=2), "version"),
    (lambda s: s.update(program=[]), "program"),
    (lambda s: s["scene"]["objects"].pop(), "scene.objects"),
    (lambda s: s["scene"]["spawn"].update(x=[0.5, 0.3]), "spawn.x"),
    (lambda s: s["scene"]["spawn"].update(x=[0.3, 0.62]), "clear of the bins"),
    (lambda s: s["observation"].update(mode="pixels"), "observation.mode"),
    (lambda s: s["splits"].update(val=[3_000_500, 50]), "overlap"),
    (lambda s: s["splits"].update(test_id=[3_000_000, 0]), "test_id"),
    (lambda s: s.update(horizon_s_per_task=1), "horizon"),
    (lambda s: s.update(control_hz=60), "control_hz"),
])
def test_validate_rejects(sort2, change, message):
    spec = task.default_spec(sort2)
    change(spec)
    with pytest.raises(TaskError, match=message):
        task.validate(spec)


def test_horizon_matches_v1_budget(sort2):
    from tt_robotics_sim.demos import max_steps
    from tt_robotics_sim.env import DT
    from tt_robotics_sim.program import parse_program

    spec = task.default_spec(sort2)
    assert round(task.horizon_seconds(spec) / DT) == max_steps(parse_program(sort2))


def test_summary(sort2):
    s = task.summary(task.default_spec(sort2))
    assert s["tasks"] == ["bracket -> left bin", "bolt -> right bin"]
    assert s["splits"]["test_id"] == {"first_seed": 3_000_000, "episodes": 100}


def test_check_reports_expert_success_per_split(sort2):
    res = task.check(task.default_spec(sort2), episodes=3, workers=2)
    assert set(res["splits"]) == {"train", "val", "test_id", "test_ood"}
    # A v1 spec (privileged, nominal scene) has no held-out split to check.
    assert set(task.check(task.v1_spec(sort2), episodes=1, workers=1)["splits"]) == {"train", "val", "test_id"}
    for r in res["splits"].values():
        assert r["n"] == 3 and 0 <= r["ci"][0] <= r["rate"] <= r["ci"][1] <= 1
    assert res["ok"] and res["reason"] is None
    assert res["splits"]["train"]["k"] == 3


def test_m2_defaults_and_their_validation(sort2):
    spec = task.default_spec(sort2)
    assert spec["observation"]["mode"] == "noisy_state" and spec["observation"]["latency_steps"] == 2
    assert spec["randomisation"]["ood"]["spawn_margin"] == 0.25
    for change, message in [
        (lambda s: s["randomisation"]["train"].update(size_scale=[0.2, 1.0]), "size_scale"),
        (lambda s: s["randomisation"]["ood"].update(size_scale=[[0.7, 0.85], [1.2, 9.0]]), r"size_scale\[1\]"),
        (lambda s: s["randomisation"]["train"].update(bin_jitter_m=0.5), "bin_jitter_m"),
        (lambda s: s["randomisation"]["train"].update(gravity=2), "not a known variation"),
        (lambda s: s["observation"].update(dropout=0.9), "observation.dropout"),
        (lambda s: s["observation"].update(blur=1), "not a known setting"),
    ]:
        bad = task.default_spec(sort2)
        change(bad)
        with pytest.raises(TaskError, match=message):
            task.validate(bad)
    v1 = task.v1_spec(sort2)
    assert v1["observation"] == {"mode": "privileged"} and v1["randomisation"]["ood"] is None
    assert task.validate(v1) == v1
