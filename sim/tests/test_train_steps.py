# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import csv

import numpy as np
import pytest
import torch

from tt_robotics_sim.control import Cancelled, Unsupported
from tt_robotics_sim.policy import PolicyController, policy_info
from tt_robotics_sim.train import TrainConfig, load_dataset, lr_factor, split_episodes, train

FAST = dict(batch=64, warmup=5, val_every=10, log_every=5, threads=1, sim_val_every=0)


def _rows(run):
    with (run / "metrics.csv").open() as f:
        return list(csv.DictReader(f))


def test_validation_episodes_are_disjoint_from_training():
    tr, val = split_episodes(50, 0.1)
    assert len(val) == 5 and len(tr) == 45
    assert not set(tr) & set(val) and set(tr) | set(val) == set(range(50))
    # The same episodes are held out every time (every seed of a dataset compares on them).
    assert np.array_equal(split_episodes(50, 0.1)[1], val)
    assert len(split_episodes(2, 0.1)[1]) == 1


def test_validation_frames_never_come_from_training_episodes(tiny_policy):
    data = load_dataset(tiny_policy["demos"].path)
    tr, val = split_episodes(len(data["starts"]), 0.1)
    tr_frames = {f for i in tr for f in range(data["starts"][i], data["ends"][i])}
    val_frames = {f for i in val for f in range(data["starts"][i], data["ends"][i])}
    assert tr_frames and val_frames and not tr_frames & val_frames


def test_lr_schedule_warms_up_then_decays():
    f = [lr_factor(s, 1000, 100) for s in range(1000)]
    assert f[0] == pytest.approx(0.01) and f[99] == pytest.approx(1.0)
    assert all(a >= b for a, b in zip(f[100:], f[101:]))
    assert f[-1] == pytest.approx(0.02, abs=1e-3)
    assert lr_factor(0, 3, 500) == 1.0      # tiny runs: warm-up shrinks, never divides by zero


def test_exact_steps_rows_and_policy(tmp_path, tiny_policy):
    cfg = TrainConfig(steps=23, seeds=(0,), **FAST)
    events = []
    s = train(tiny_policy["demos"].path, tmp_path / "run", cfg, on_event=events.append)
    rows = _rows(tmp_path / "run")
    assert [int(r["step"]) for r in rows] == [5, 10, 15, 20, 23]
    assert [r["val_loss"] != "" for r in rows] == [False, True, False, True, True]
    assert all(float(r["samples_per_s"]) > 0 for r in rows)
    assert set(rows[0]) == {"seed", "step", "loss", "val_loss", "lr", "sim_val_k", "sim_val_n", "samples_per_s"}
    assert s["best"]["step"] == 23 and s["data"]["val_episodes"] >= 1
    assert events[-1]["type"] == "done"
    for name in ("config.json", "metrics.csv", "best.pt", "summary.json", "model_card.md"):
        assert (tmp_path / "run" / name).exists(), name
    info = policy_info(tmp_path / "run" / "best.pt")
    assert info["trained_on"]["steps"] == 23
    PolicyController(tmp_path / "run" / "best.pt")      # loads as a v1 policy


def test_deterministic_per_seed(tmp_path, tiny_policy):
    cfg = TrainConfig(steps=12, seeds=(3,), **FAST)
    train(tiny_policy["demos"].path, tmp_path / "a", cfg)
    train(tiny_policy["demos"].path, tmp_path / "b", cfg)
    key = lambda rows: [(r["step"], r["loss"], r["val_loss"], r["lr"]) for r in rows]  # noqa: E731
    assert key(_rows(tmp_path / "a")) == key(_rows(tmp_path / "b"))
    other = TrainConfig(steps=12, seeds=(4,), **FAST)
    train(tiny_policy["demos"].path, tmp_path / "c", other)
    assert key(_rows(tmp_path / "c")) != key(_rows(tmp_path / "a"))


def test_resume_continues_exactly(tmp_path, tiny_policy):
    cfg = TrainConfig(steps=120, seeds=(0,), **FAST)
    train(tiny_policy["demos"].path, tmp_path / "full", cfg)
    seen = []

    def on_event(e):
        if e["type"] == "metrics":
            seen.append(e["step"])

    with pytest.raises(Cancelled):
        train(tiny_policy["demos"].path, tmp_path / "cut", cfg, on_event=on_event, stop=lambda: bool(seen) and seen[-1] >= 50)
    assert (tmp_path / "cut" / "seed_0" / "last.pt").exists()
    train(tiny_policy["demos"].path, tmp_path / "cut", cfg, resume=True)
    a = torch.load(tmp_path / "full" / "best.pt", weights_only=False)["state_dict"]
    b = torch.load(tmp_path / "cut" / "best.pt", weights_only=False)["state_dict"]
    assert all(torch.equal(a[k], b[k]) for k in a)
    with pytest.raises(ValueError, match="different config"):
        train(tiny_policy["demos"].path, tmp_path / "cut", TrainConfig(steps=99, seeds=(0,), **FAST), resume=True)


@pytest.mark.slow
def test_seeds_in_parallel_with_simulated_validation(tmp_path, tiny_policy):
    # Two sim-val workers: each seed process starts its own pool (it must not be daemonic).
    cfg = TrainConfig(steps=20, seeds=(0, 1), batch=64, warmup=5, val_every=10, log_every=10, threads=1,
                      sim_val_every=10, sim_val_episodes=2, sim_val_workers=2)
    events = []
    s = train(tiny_policy["demos"].path, tmp_path / "run", cfg, on_event=events.append)
    cks = [e for e in events if e["type"] == "checkpoint"]
    assert sorted((c["seed"], c["step"]) for c in cks) == [(0, 10), (0, 20), (1, 10), (1, 20)]
    assert all(c["sim_val"]["n"] == 2 for c in cks)
    rows = _rows(tmp_path / "run")
    assert {r["seed"] for r in rows} == {"0", "1"} and all(r["sim_val_n"] == "2" for r in rows)
    assert s["best"]["seed"] in (0, 1) and len(s["seeds"]) == 2
    assert (tmp_path / "run" / "seed_1" / "checkpoints" / "step_000020.pt").exists()


@pytest.mark.parametrize("kw", [dict(device="tt:0"), dict(policy="gr00t"), dict(policy="act")])
def test_unsupported_exit_with_next_step(tmp_path, tiny_policy, kw):
    with pytest.raises(Unsupported) as e:
        train(tiny_policy["demos"].path, tmp_path / "x", TrainConfig(steps=1, seeds=(0,), **kw))
    assert e.value.next_step


def test_policy_must_match_the_dataset_observation(tmp_path, tiny_policy):
    with pytest.raises(ValueError, match="privileged"):
        train(tiny_policy["demos"].path, tmp_path / "x", TrainConfig(policy="bc-mlp-noisy", steps=1, seeds=(0,)))
