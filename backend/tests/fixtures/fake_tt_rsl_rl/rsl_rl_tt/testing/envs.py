# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Fake test environments: just enough for driver.py to build a runner."""
from __future__ import annotations


class _Env:
    def __init__(self, name: str, num_envs: int, seed: int):
        self.name, self.num_envs, self.seed = name, num_envs, seed
        self.closed = False

    def close(self) -> None:
        self.closed = True


def make_env(name: str, num_envs: int, seed: int = 0, device: str = "cpu"):
    if name not in ("cartpole", "pendulum", "tracking12"):
        raise ValueError(f"unknown test env {name!r}")
    return _Env(name, num_envs, seed)
