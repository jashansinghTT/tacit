"""Per-episode variation from a task spec and a seed.

`variation(spec, split, seed)` returns the dict `SimEnv(variation=...)` takes. Train, val and
test_id share the train distribution; test_ood draws from the spec's held-out variation, so a
spec without one has no test_ood split.

Today the variation covers the spawn region and the arm's start noise (no physics change); object
size, mass and friction, bin jitter, latency and distractors come with the held-out split.
"""

from __future__ import annotations

from .task import SPLITS, TaskError


def variation(spec: dict, split: str, seed: int) -> dict:  # noqa: ARG001 - seed drives later draws
    if split not in SPLITS:
        raise TaskError(f"split must be one of {', '.join(SPLITS)}, got {split!r}")
    spawn = spec["scene"]["spawn"]
    train = spec.get("randomisation", {}).get("train") or {}
    out = {"spawn_x": [float(v) for v in spawn["x"]], "spawn_y": [float(v) for v in spawn["y"]],
           "arm_noise_rad": float(train.get("arm_noise_rad", 0.05))}
    if split == "test_ood":
        if not spec.get("randomisation", {}).get("ood"):
            raise TaskError("this task has no held-out (test_ood) variation yet; evaluate test_id")
        raise TaskError("held-out variation is not implemented yet; evaluate test_id")
    return out
