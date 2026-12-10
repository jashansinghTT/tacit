# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The backend takes its model URLs, chips and ports from the recipe `tt-robotics up` runs, not from code."""
from __future__ import annotations

import json

from tt_robotics import config


def test_endpoints_follow_the_active_recipe_and_fall_back_to_the_default(tmp_path):
    default = config.endpoints()
    vision, gr00t = default["hamer"].chip, default["gr00t"].chip
    assert default["hamer"].group == "tt-robotics-vision" and default["vggt"].chip == vision
    # the same layout with vision and GR00T swapped: vision's chip is its stack file's, GR00T's the recipe's
    swapped_stack = tmp_path / "swapped-stack.yaml"
    swapped_stack.write_text((config.STACKS_DIR / "reference.yaml").read_text().replace(f"chips: [{vision}]", f"chips: [{gr00t}]"))
    text = (config.RECIPES_DIR / "default.toml").read_text()
    moved = text.replace(f'chips = "{gr00t}"', f'chips = "{vision}"').replace("port = 21030", "port = 21130")
    moved = moved.replace('name = "default"', 'name = "swapped"').replace('stack = "reference"', f'stack = "{swapped_stack}"')
    recipe = tmp_path / "swapped.toml"
    recipe.write_text(moved)
    state = config.RUN_DIR / "state.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps({"recipe": "swapped", "recipe_path": str(recipe), "groups": {}}))
    try:
        e = config.endpoints()
        assert (e["hamer"].chip, e["vggt"].chip, e["gr00t"].chip) == (gr00t, gr00t, vision)
        assert e["gr00t"].url == "http://127.0.0.1:21130" and e["hamer"].url == "http://127.0.0.1:21000"
        assert config.cohost_status_ports() == {gr00t: 21004, 1: 21013}
        assert config.recipe_name() == "swapped"
    finally:
        state.unlink()
    assert config.endpoints()["gr00t"].chip == gr00t and config.cohost_status_ports() == {vision: 21004, 1: 21013}


def test_an_env_url_still_wins(monkeypatch):
    monkeypatch.setenv("TT_ROBOTICS_LLM_URL", "http://10.0.0.9:9000")
    assert config.endpoints()["llm"].url == "http://10.0.0.9:9000" and config.llm_model_id() == "openai/gpt-oss-20b"
