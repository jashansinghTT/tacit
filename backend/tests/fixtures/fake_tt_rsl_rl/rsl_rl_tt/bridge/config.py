# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""A fake `tt_agent_cfg`: the algorithm becomes TTPPO on a mesh, as tt_rsl_rl's does."""
from __future__ import annotations

import copy


def tt_agent_cfg(agent_cfg: dict, *, mesh_shape=(1, 1), trace: bool = True, csv_log: bool = True, extra_tt_cfg=None) -> dict:
    cfg = copy.deepcopy(agent_cfg)
    cfg["algorithm"]["class_name"] = "rsl_rl_tt.ppo:TTPPO"
    cfg["algorithm"]["tt_cfg"] = {"mesh_shape": list(mesh_shape), "trace": trace}
    return cfg
