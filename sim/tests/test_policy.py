# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import json

import numpy as np
import pytest
import pyarrow.parquet as pq

from tt_robotics_sim import run_episode, train_policy
from tt_robotics_sim.features import ACT_DIM, CHUNK, OBS_DIM
from tt_robotics_sim.policy import PolicyController


def test_demos_are_written(tiny_policy):
    ds = tiny_policy["demos"]
    assert ds.n == 6 and ds.frames > 0 and 0 < ds.success_rate <= 1
    z = np.load(f"{ds.path}/episodes.npz")
    assert z["obs"].shape[1] == OBS_DIM
    assert len(z["starts"]) == 6 and z["ends"][-1] == len(z["obs"])
    meta = json.loads(open(f"{ds.path}/meta.json").read())
    assert meta["instruction"].startswith("Put the bracket in the left bin")


def test_lerobot_dataset(tiny_policy):
    root = tiny_policy["demos"].lerobot_path
    info = json.loads(open(f"{root}/meta/info.json").read())
    assert info["total_episodes"] == tiny_policy["demos"].episodes_ok
    t = pq.read_table(f"{root}/data/chunk-000/episode_000000.parquet")
    for col in ("observation.state", "observation.environment_state", "action", "action.ee",
                "timestamp", "frame_index", "episode_index", "index", "task_index", "next.done"):
        assert col in t.column_names
    assert len(t["action"][0]) == 8
    assert t["next.done"][-1].as_py() is True


def test_policy_trains_on_a_tiny_set(tiny_policy):
    tr = tiny_policy["train"]
    assert [e for e, _ in tiny_policy["epochs"]] == [1, 2]
    assert [e for e, _ in tr["loss_curve"]] == [1, 2]
    assert tr["loss_curve"][1][1] < tr["loss_curve"][0][1]
    ctrl = PolicyController(tr["policy_path"])
    assert ctrl.predict(np.zeros(OBS_DIM, dtype=np.float32)).shape == (CHUNK, ACT_DIM)


def test_policy_episode_runs(sort2, tiny_policy):
    r = run_episode(sort2, "policy", 0, policy_path=tiny_policy["train"]["policy_path"], max_seconds=3)
    assert set(r) >= {"success", "steps", "reason"}
    assert r["steps"] == 90


def test_policy_refuses_a_different_program(sort2, tiny_policy):
    import pytest

    from tt_robotics_sim import ProgramMismatch, Runner, evaluate_policy, policy_info

    path = tiny_policy["train"]["policy_path"]
    assert policy_info(path)["program"] == sort2
    other = [{"op": "pick", "object": "bracket"}, {"op": "pick", "object": "bolt"}]
    with pytest.raises(ProgramMismatch, match="train the policy again"):
        evaluate_policy(other, path, trials=1)
    with pytest.raises(ProgramMismatch):
        Runner(other, "policy", policy_path=path)
    # Same tasks written differently is fine.
    Runner([{"op": "PICK", "object": "Bracket"}, {"op": "place", "target": "left bin"},
            {"op": "pick", "object": "bolt"}, {"op": "place", "target": "Right Bin"}], "policy", policy_path=path)


@pytest.mark.parametrize("epochs, epoch_samples", [(2, 320), (1, 64), (1, 128)])
def test_tiny_runs_do_not_crash_the_scheduler(tmp_path, tiny_policy, epochs, epoch_samples):
    # 10, 1 and 2 optimiser steps: OneCycleLR used to divide by zero at 10 (8 demos x 2 epochs).
    res = train_policy(tiny_policy["demos"].path, tmp_path / "p.pt", epochs=epochs, batch_size=64,
                       epoch_samples=epoch_samples)
    assert len(res["loss_curve"]) == epochs


def test_a_policy_saved_before_the_rename_still_loads(tmp_path, tiny_policy):
    """Runs made by Tacit say `tacit-bc-chunk-mlp/1`; deploy, sim and the policy server must still load them."""
    import torch

    from tt_robotics_sim import serve
    from tt_robotics_sim.policy import PolicyController, policy_info

    ck = torch.load(tiny_policy["train"]["policy_path"], map_location="cpu", weights_only=False)
    old = tmp_path / "best.pt"
    torch.save({**ck, "format": "tacit-bc-chunk-mlp/1"}, old)
    assert policy_info(old)["format"] == "tacit-bc-chunk-mlp/1"
    assert PolicyController(old).chunk == ck["config"]["chunk"]
    assert serve._load(old)[0]["format"] == "tacit-bc-chunk-mlp/1"
    bad = tmp_path / "bad.pt"
    torch.save({**ck, "format": "something-else/1"}, bad)
    with pytest.raises(ValueError, match="not a tt-robotics-bc-chunk-mlp/1 checkpoint"):
        policy_info(bad)
