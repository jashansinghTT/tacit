# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import numpy as np
import torch

from tt_robotics_sim import task
from tt_robotics_sim.dataset import build
from tt_robotics_sim.train import TrainConfig, train


def test_one_round_grows_the_dataset_and_fine_tunes(tmp_path, sort2):
    spec = task.v1_spec(sort2)  # DECISIONS 36: privileged, nominal, no DART: a few episodes never depend on luck
    ds = build(spec, tmp_path / "ds", episodes=3, workers=1, dart=False)
    cfg = TrainConfig(steps=10, seeds=(0,), batch=64, warmup=2, val_every=5, log_every=5, threads=1,
                      sim_val_every=10, sim_val_episodes=1, sim_val_workers=1,
                      dagger=1, dagger_episodes=2, dagger_steps=6)
    events = []
    s = train(tmp_path / "ds", tmp_path / "run", cfg, on_event=events.append)
    assert len(s["dagger"]) == 1
    r = s["dagger"][0]
    assert r["student_rollouts"]["n"] == 2 and r["labelled_frames"] > 0
    assert r["aggregate"]["episodes"] == 3 + 2
    assert r["aggregate"]["used"] == ds["kept"] + 2           # every rollout is used, failed or not
    z = np.load(tmp_path / "run" / "dagger" / "round_1" / "aggregate" / "episodes.npz")
    assert z["use"].tolist()[-2:] == [True, True] and len(z["starts"]) == 5
    roll = np.load(tmp_path / "run" / "dagger" / "round_1" / "rollouts" / "episodes.npz")
    assert len(roll["obs"]) == r["labelled_frames"] and roll["obs"].shape[1] == z["obs"].shape[1]
    # Rollouts come from their own seeds, disjoint from the dataset's.
    assert set(roll["seeds"]).isdisjoint(set(np.load(tmp_path / "ds" / "episodes.npz")["seeds"]))
    # Fine-tuning kept the normalisation of the policy it started from.
    a = torch.load(tmp_path / "run" / "seed_0" / "checkpoints" / "step_000010.pt", weights_only=False)
    b = torch.load(r["path"], weights_only=False)
    assert np.allclose(a["obs_mean"], b["obs_mean"]) and np.allclose(a["act_std"], b["act_std"])
    assert (tmp_path / "run" / "best.pt").exists() and "DAgger" in (tmp_path / "run" / "model_card.md").read_text()
    assert any(e.get("type") == "dagger" and e.get("stage") == "done" for e in events)


def test_lookahead_labels_leave_the_rollout_untouched(sort2, tiny_policy):
    """The expert's lookahead restores the simulation exactly: the student's rollout is the same with and
    without it, and each chunk's first command is the expert's immediate command."""
    from tt_robotics_sim.dagger import student_episode
    from tt_robotics_sim.randomize import variation

    spec = task.default_spec(sort2)
    seed = 1_500_000
    job = {"program": sort2, "seed": seed, "policy_path": tiny_policy["train"]["policy_path"],
           "variation": variation(spec, "train", seed), "limit": 40}
    a = student_episode(job)
    b = student_episode({**job, "lookahead": False})
    assert np.array_equal(a["tcp"], b["tcp"]) and np.array_equal(a["qpos"], b["qpos"])
    assert a["chunk"].shape == (40, 10, 5) and "chunk" not in b
    assert np.allclose(a["chunk"][:, 0, :3], a["tgt_pos"] - a["tcp"], atol=1e-6)
    assert np.allclose(a["chunk"][:, 0, 4], a["grip"])
