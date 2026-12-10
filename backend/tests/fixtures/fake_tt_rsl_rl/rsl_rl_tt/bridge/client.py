# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""A fake `RemoteVecEnv`: 64 environments behind an endpoint; the server's agent configuration is rsl_rl 5.x unless the
endpoint names `nocfg`."""
from __future__ import annotations


class RemoteVecEnv:
    def __init__(self, endpoint: str, timeout_s: float = 300.0):
        self.endpoint, self.num_envs, self.num_actions, self.closed = endpoint, 64, 1, False
        self.agent_cfg = None if "nocfg" in endpoint else {
            "actor": {"class_name": "MLPModel"}, "critic": {"class_name": "MLPModel"}, "obs_groups": {"actor": ["policy"]},
            "algorithm": {"class_name": "PPO"}, "num_steps_per_env": 16, "save_interval": 50}

    def close(self) -> None:
        self.closed = True
