# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Fake reference specs and configs with tt_rsl_rl's names (REF_SPECS, make_train_cfg)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RefSpec:
    num_envs: int
    num_steps: int
    iterations: int


REF_SPECS = {"cartpole": RefSpec(1024, 24, 100), "pendulum": RefSpec(1024, 32, 200), "tracking12": RefSpec(2048, 24, 300)}


def make_train_cfg(env_name: str, spec: RefSpec | None = None) -> dict:
    spec = spec or REF_SPECS[env_name]
    return {"env": env_name, "num_steps_per_env": spec.num_steps, "save_interval": 10_000, "algorithm": {"class_name": "PPO"}}
