# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Per-episode variation from a task spec and a seed.

`variation(spec, split, seed)` returns the dict `SimEnv(variation=...)` applies at reset. It is drawn
from its own random stream (seed, split), so the same episode is the same everywhere (parent,
worker, replay) and the variation never shifts the scene's spawn draws.

- train, val and test_id share the train distribution (`randomisation.train`);
- test_ood draws from the held-out one (`randomisation.ood`): a spawn ring outside the train region,
  part sizes outside the train range and slippery parts. A spec without `randomisation.ood` has no
  test_ood split.

What varies (scales are per part, offsets per bin):

| Key | Train default | Held-out default | Applied as |
|---|---|---|---|
| `size_scale` | [0.85, 1.15] | [0.70, 0.85] or [1.15, 1.30] | part half sizes, inertia |
| `mass_scale` | [0.5, 2.0] | as train | part mass |
| `friction_scale` | [0.7, 1.3] | [0.5, 0.5] | part sliding friction |
| `bin_jitter_m` | 0.02 | as train | bin position, x and y |
| `arm_noise_rad` | 0.1 | as train | start joint noise |
| `latency_steps` | [0, 1] | as train (see task.py) | control steps between command and actuation |
| `spawn_margin` | | 0.25 | ring of 25% of the spawn region's size around it, clipped to reach |

Every number the scene uses is also in the observation model (`observation` in the spec), which the
dict carries so policies see what the robot would see.
"""

from __future__ import annotations

import numpy as np

from .task import SPLITS, TaskError

REACH_X = (0.27, 0.52)          # spawn centres must stay reachable and clear of the bins (x 0.564 on)
REACH_Y = (-0.34, 0.34)
_SPLIT_CODE = {s: i for i, s in enumerate(SPLITS)}


def _uniform(rng, r) -> float:
    lo, hi = float(r[0]), float(r[1])
    return lo if hi <= lo else float(rng.uniform(lo, hi))


def _interval(rng, r) -> float:
    """[lo, hi], or a list of intervals: pick one (equally), then uniform inside it."""
    if r and isinstance(r[0], (list, tuple)):
        return _uniform(rng, r[int(rng.integers(len(r)))])
    return _uniform(rng, r)


def _int_range(rng, r) -> int:
    lo, hi = int(r[0]), int(r[1])
    return lo if hi <= lo else int(rng.integers(lo, hi + 1))


def ranges(spec: dict, split: str) -> dict:
    """The ranges a split draws from: train for train/val/test_id, train overridden by ood for test_ood."""
    rnd = spec.get("randomisation") or {}
    train = {**(rnd.get("train") or {})}
    if split != "test_ood":
        return train
    if not rnd.get("ood"):
        raise TaskError("this task has no held-out (test_ood) variation; set randomisation.ood or evaluate test_id")
    return {**train, **rnd["ood"]}


def variation(spec: dict, split: str, seed: int) -> dict:
    if split not in SPLITS:
        raise TaskError(f"split must be one of {', '.join(SPLITS)}, got {split!r}")
    r = ranges(spec, split)
    rng = np.random.default_rng([int(seed), _SPLIT_CODE[split], 0x7A51])
    spawn = spec["scene"]["spawn"]
    sx, sy = [float(v) for v in spawn["x"]], [float(v) for v in spawn["y"]]
    out: dict = {"spawn_x": sx, "spawn_y": sy, "arm_noise_rad": float(r.get("arm_noise_rad", 0.05))}
    if r.get("spawn_margin"):
        m = float(r["spawn_margin"])
        wx, wy = sx[1] - sx[0], sy[1] - sy[0]
        out["spawn_x"] = [max(REACH_X[0], sx[0] - m * wx), min(REACH_X[1], sx[1] + m * wx)]
        out["spawn_y"] = [max(REACH_Y[0], sy[0] - m * wy), min(REACH_Y[1], sy[1] + m * wy)]
        out["spawn_exclude"] = [sx[0], sx[1], sy[0], sy[1]]     # the ring: outside the train region
    names = [o["name"] for o in spec["scene"]["objects"]]
    if "size_scale" in r:
        out["size_scale"] = {n: _interval(rng, r["size_scale"]) for n in names}
    if "mass_scale" in r:
        out["mass_scale"] = {n: _interval(rng, r["mass_scale"]) for n in names}
    if "friction_scale" in r:
        out["friction_scale"] = {n: _interval(rng, r["friction_scale"]) for n in names}
    if r.get("bin_jitter_m"):
        j = float(r["bin_jitter_m"])
        out["bin_offset"] = {b["name"]: [float(rng.uniform(-j, j)), float(rng.uniform(-j, j))]
                             for b in spec["scene"]["bins"]}
    if "latency_steps" in r:
        out["latency_steps"] = _int_range(rng, r["latency_steps"])
    if spec.get("observation"):
        out["observation"] = dict(spec["observation"])
    return out
