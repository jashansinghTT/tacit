"""The backend takes its model URLs, chips and ports from the recipe `tacit up` runs, not from code."""
from __future__ import annotations

import json

from tacit import config


def test_endpoints_follow_the_active_recipe_and_fall_back_to_the_default(tmp_path):
    default = config.endpoints()
    assert (default["hamer"].chip, default["gr00t"].chip, default["hamer"].group) == (0, 3, "tacit-vision")
    text = (config.RECIPES_DIR / "default.toml").read_text()
    moved = text.replace('chips = "0"', 'chips = "X"').replace('chips = "3"', 'chips = "0"').replace('chips = "X"', 'chips = "3"')
    moved = moved.replace("port = 21030", "port = 21130").replace('name = "default"', 'name = "swapped"')
    recipe = tmp_path / "swapped.toml"
    recipe.write_text(moved)
    state = config.RUN_DIR / "state.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps({"recipe": "swapped", "recipe_path": str(recipe), "groups": {}}))
    try:
        e = config.endpoints()
        assert (e["hamer"].chip, e["vggt"].chip, e["gr00t"].chip) == (3, 3, 0)
        assert e["gr00t"].url == "http://127.0.0.1:21130" and e["hamer"].url == "http://127.0.0.1:21000"
        assert config.cohost_status_ports() == {3: 21004, 1: 21013}
        assert config.recipe_name() == "swapped"
    finally:
        state.unlink()
    assert config.endpoints()["gr00t"].chip == 3 and config.cohost_status_ports() == {0: 21004, 1: 21013}


def test_an_env_url_still_wins(monkeypatch):
    monkeypatch.setenv("TACIT_LLM_URL", "http://10.0.0.9:9000")
    assert config.endpoints()["llm"].url == "http://10.0.0.9:9000" and config.llm_model_id() == "openai/gpt-oss-20b"
