# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The reference app's contract files (v2 CONTRACT 5, kept by `demo` in v3). These tests check
`tests/contract/recipes.json`, `status_up.json` and `status_down.json` from the real `demo recipes` and `demo status`;
tools that read the v2 shape copy them. A run compares (versions aside) and rewrites them only with
TT_ROBOTICS_WRITE_FIXTURES=1, so the suite leaves the tree clean (round 2, U8). Paths are written as an installed TT-Robotics would report them (home
`~/.tt-robotics`, recipes inside the package). The last tests check the v3 command layout (v3 D3)."""
from __future__ import annotations

import json
import os
from pathlib import Path

from fakebox import FakeBox
from typer.testing import CliRunner

from tt_robotics import board, config
from tt_robotics.cli import app

HERE = Path(__file__).parent
HOME = "/home/user/.tt-robotics"
SITE = "/home/user/.local/share/tenstorrent/tools/tt-robotics/lib/python3.12/site-packages/tt_robotics"


def _installed_paths(text: str) -> str:
    return text.replace(str(config.RECIPES_DIR), f"{SITE}/_recipes").replace(str(config.HOME), HOME)


def _versionless(obj):
    """The document without its `version` keys: they move with every release, the shape does not."""
    if isinstance(obj, dict):
        return {k: _versionless(v) for k, v in obj.items() if k != "version"}
    if isinstance(obj, list):
        return [_versionless(v) for v in obj]
    return obj


def _write(name: str, obj) -> dict | list:
    """The contract file as the command prints it now, compared with the tracked copy (versions aside). Rewritten only
    with TT_ROBOTICS_WRITE_FIXTURES=1: a suite run leaves the tree clean (ACCEPTANCE U8)."""
    text = _installed_paths(json.dumps(obj, indent=2)) + "\n"
    new = json.loads(text)
    if os.environ.get("TT_ROBOTICS_WRITE_FIXTURES"):
        (HERE / name).write_text(text)
        return new
    assert _versionless(json.loads((HERE / name).read_text())) == _versionless(new), (
        f"tests/contract/{name} is not what the command prints now: rewrite it with "
        f"TT_ROBOTICS_WRITE_FIXTURES=1 .venv/bin/python -m pytest tests/contract/test_fixtures.py, and commit it")
    return new


def _invoke(*args) -> str:
    res = CliRunner().invoke(app, list(args))
    assert res.exit_code == 0, res.stderr
    return res.stdout


def test_recipes_json_is_the_shape_tt_reads_and_is_written_for_tt_cli():
    items = _write("recipes.json", json.loads(_invoke("demo", "recipes", "--json")))
    (r,) = items
    assert {"name", "default", "path", "description", "requires", "bundles", "groups", "models", "ui", "app_port"} <= set(r)
    assert r["name"] == "default" and r["default"] is True and r["ui"] is True and r["app_port"] == 8710
    assert r["path"] == f"{SITE}/_recipes/default.toml"
    assert r["requires"] == {"arch": "blackhole", "chips": 4}
    assert [g["name"] for g in r["groups"]] == ["vision", "speech", "llm", "gr00t"]
    vision = r["groups"][0]
    assert vision == {"name": "vision", "bundle": "tt-robotics/cohost-vision", "source": "local", "manifest_name": "cohost-vision",
                      "profile": "p150", "chips": "0", "container": "tt-model-cohost-vision-p150.vision",
                      "ports": [21000, 21001, 21002, 21003, 21004], "optional": False, "status_url": "http://127.0.0.1:21004/",
                      "manifest": f"{HOME}/build/cohost-vision/tt_kernel_manifest.json"}
    assert r["groups"][3]["container"] == "tt-model-gr00t-n1.7-3b-p150-default" and r["groups"][3]["optional"] is True
    assert len(r["models"]) == 9
    llm = next(m for m in r["models"] if m["name"] == "llm")
    assert llm == {"name": "llm", "roles": ["llm"], "model": "openai/gpt-oss-20b", "bundle": "jashansinghTT/gpt-oss-20b-blackhole-fast",
                   "url": "http://127.0.0.1:21020/v1", "health": "http://127.0.0.1:21020/v1/models", "chips": "2", "cohosted_with": None}
    hamer = next(m for m in r["models"] if m["name"] == "hamer")
    assert hamer["cohosted_with"] == "vision" and hamer["health"] == "http://127.0.0.1:21000/health"


def test_status_up_json_is_written_for_tt_cli(monkeypatch):
    box = FakeBox()
    for g in ("vision", "speech", "llm", "gr00t"):
        box.running(g)
    pid = box.app_up(8710, pid=41233)
    config.RUN_DIR.mkdir(parents=True, exist_ok=True)
    (config.RUN_DIR / "app.json").write_text(json.dumps({"pid": pid, "url": "http://127.0.0.1:8710"}))
    (config.RUN_DIR / "state.json").write_text(json.dumps({"recipe": "default", "groups": {
        "vision": {"started_by_tt_robotics": False}, "speech": {"started_by_tt_robotics": True}, "llm": {"started_by_tt_robotics": True},
        "gr00t": {"started_by_tt_robotics": True}}}))
    monkeypatch.setattr(board, "Box", lambda: box)
    s = _write("status_up.json", json.loads(_invoke("demo", "status", "--json")))
    assert s["ready"] is True and s["home"] == HOME and s["recipe"] == "default"
    assert s["app"] == {"running": True, "pid": 41233, "url": "http://127.0.0.1:8710", "healthy": True, "version": "2.1.0b1",
                        "home": HOME, "elsewhere": []}
    assert [(g["name"], g["state"], g["chips"], g["started_by_tt_robotics"]) for g in s["groups"]] == [
        ("vision", "ready", [0], False), ("speech", "ready", [1], True), ("llm", "ready", [2], True), ("gr00t", "ready", [3], True)]
    assert s["groups"][0]["members"][0] == {"name": "hamer", "key": "hamer", "model": "HaMeR", "url": "http://127.0.0.1:21000", "ready": True}


def test_status_down_json_is_written_for_tt_cli(monkeypatch):
    monkeypatch.setattr(board, "Box", FakeBox)
    s = _write("status_down.json", json.loads(_invoke("demo", "status", "--json")))
    assert s["ready"] is False and s["app"]["running"] is False
    assert {g["state"] for g in s["groups"]} == {"absent"} and not any(g["started_by_tt_robotics"] for g in s["groups"])


# v3 D3: the top level is the robotics group; the reference app's verbs live under `demo`, and the old top-level
# names that the robotics group did not take stay as hidden aliases for one release.
DEMO = ["recipes", "status", "up", "down", "serve", "setup", "open", "vision", "skill", "lesson", "audit", "run", "jobs",
        "cancel", "task", "dataset", "train", "eval", "export", "deploy", "sim"]
CORE = ["list", "logs", "demo", "ui"]


def _commands(group=None) -> dict:
    import typer.main
    return dict((group or typer.main.get_command(app)).commands)


def test_the_top_level_is_the_robotics_group_and_the_reference_app_is_under_demo():
    top = _commands()
    assert set(CORE) <= {n for n, c in top.items() if not c.hidden}
    assert set(DEMO) <= set(_commands(top["demo"]))
    from tt_robotics import _legacy
    assert {n for n, c in top.items() if c.hidden} == set(_legacy.OLD_VERBS)


def test_status_degraded_json_is_written_for_tt_cli(monkeypatch):
    """The required groups and the app are ready; the optional GR00T group is still booting (DECISIONS 22)."""
    box = FakeBox()
    for g in ("vision", "speech", "llm"):
        box.running(g)
    box.running("gr00t", state="boot")
    pid = box.app_up(8710, pid=41233)
    config.RUN_DIR.mkdir(parents=True, exist_ok=True)
    (config.RUN_DIR / "app.json").write_text(json.dumps({"pid": pid, "url": "http://127.0.0.1:8710"}))
    monkeypatch.setattr(board, "Box", lambda: box)
    s = _write("status_degraded.json", json.loads(_invoke("demo", "status", "--json")))
    assert s["ready"] is True and s["degraded"] is True
    assert [(g["name"], g["state"], g["optional"]) for g in s["groups"]] == [
        ("vision", "ready", False), ("speech", "ready", False), ("llm", "ready", False), ("gr00t", "booting", True)]


def test_a_fixture_that_differs_fails_and_is_left_as_it_was(tmp_path, monkeypatch):
    """U8: the suite used to rewrite these tracked files on every run (a version bump showed as a change)."""
    import pytest
    monkeypatch.setitem(globals(), "HERE", tmp_path)
    (tmp_path / "x.json").write_text(json.dumps({"version": "1.0", "ready": True}, indent=2) + "\n")
    assert _write("x.json", {"version": "9.9", "ready": True}) == {"version": "9.9", "ready": True}   # a version: same shape
    with pytest.raises(AssertionError, match="TT_ROBOTICS_WRITE_FIXTURES=1"):
        _write("x.json", {"version": "1.0", "ready": False})
    assert json.loads((tmp_path / "x.json").read_text()) == {"version": "1.0", "ready": True}
    monkeypatch.setenv("TT_ROBOTICS_WRITE_FIXTURES", "1")
    _write("x.json", {"version": "1.0", "ready": False})
    assert json.loads((tmp_path / "x.json").read_text())["ready"] is False
