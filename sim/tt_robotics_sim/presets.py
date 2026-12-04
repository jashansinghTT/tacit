# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Pipeline presets, shared by `tt-robotics-sim`, the backend jobs and the `tt tacit` verbs.

- `quick`: the live demo (about 3 minutes); still reports intervals.
- `realistic`: the default for the CLI (about 15 minutes state-only on this box): 1,000 episodes,
  20k steps x 3 seeds with simulated validation, 100 test episodes in distribution and 100 held out.
"""

PRESETS = {
    "quick": {
        "dataset": {"episodes": 200},
        "train": {"steps": 5000, "seeds": 1, "sim_val_every": 2500, "sim_val_episodes": 20},
        "eval": {"episodes": 50, "splits": ["test_id"]},
    },
    "realistic": {
        "dataset": {"episodes": 1000},
        "train": {"steps": 20000, "seeds": 3, "sim_val_every": 5000, "sim_val_episodes": 50},
        "eval": {"episodes": 100, "splits": ["test_id", "test_ood"]},
    },
}
DEFAULT = "realistic"


def preset(name: str | None) -> dict:
    name = name or DEFAULT
    if name not in PRESETS:
        raise ValueError(f"preset must be one of {', '.join(PRESETS)}, got {name!r}")
    return PRESETS[name]
