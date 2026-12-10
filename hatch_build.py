# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Put the read-only assets inside the `tt-robotics` wheel: the built web UI, the recipes, the vision build
context and the simulator's robot model. An editable install leaves them where they are (the checkout
fallback in `tt_robotics.config` finds them), so developers do not need a web build to install."""
from __future__ import annotations

from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

ASSETS = {
    "web/dist": "tt_robotics/_web",
    "backend/tt_robotics/recipes": "tt_robotics/_recipes",
    "stacks": "tt_robotics/_stacks",
    "models/cohost-vision": "tt_robotics/_vision",
    "sim/third_party/mujoco_menagerie": "tt_robotics/_menagerie",
    "assets.lock.json": "tt_robotics/_assets.lock.json",
}


class CustomBuildHook(BuildHookInterface):
    def initialize(self, version: str, build_data: dict) -> None:
        if self.target_name != "wheel" or version == "editable":
            return
        root = Path(self.root)
        if not (root / "web" / "dist" / "index.html").is_file():
            raise RuntimeError("web/dist is missing: build the web UI first (cd web && npm ci && npm run build), "
                               "so the wheel can serve it without Node")
        for src, dst in ASSETS.items():
            build_data["force_include"][str(root / src)] = dst
