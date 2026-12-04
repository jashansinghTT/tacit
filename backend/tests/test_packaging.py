# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The `tt-robotics` wheel carries everything an install needs: the web UI, recipes, vision build context, robot model."""
from __future__ import annotations

import re
import shutil
import subprocess
import tomllib
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


@pytest.mark.skipif(not (REPO / "web" / "dist" / "index.html").is_file(), reason="web/dist not built (cd web && npm run build)")
@pytest.mark.skipif(shutil.which("uv") is None, reason="uv not on PATH")
def test_the_wheel_contains_the_ui_recipes_vision_context_and_robot_model(tmp_path):
    subprocess.run(["uv", "build", "--wheel", "-o", str(tmp_path), str(REPO)], check=True, capture_output=True, timeout=300)
    (wheel,) = tmp_path.glob("tt_robotics-*.whl")
    names = set(zipfile.ZipFile(wheel).namelist())
    for want in ("tt_robotics/_web/index.html", "tt_robotics/_recipes/default.toml", "tt_robotics/_vision/build.sh", "tt_robotics/_vision/tt-model.yaml",
                 "tt_robotics/_menagerie/franka_emika_panda/panda.xml", "tt_robotics/_assets.lock.json", "tt_robotics/cli/__init__.py", "tt_robotics/app.py",
                 "tt_robotics_sim/scene.py"):
        assert want in names, want
    assert not any(n.startswith("tt_robotics/recipes/") for n in names)       # shipped once, as _recipes
    assert not any("__pycache__" in n for n in names)
    entry = next(n for n in names if n.endswith(".dist-info/entry_points.txt"))
    scripts = zipfile.ZipFile(wheel).read(entry).decode()
    assert "tt-robotics = tt_robotics.cli:app" in scripts
    assert "tacit = tt_robotics._legacy:tacit_main" in scripts      # the deprecated alias tt-cli still runs


def _names(reqs: list[str]) -> set[str]:
    return {re.split(r"[<>=!~;@\[ ]", r, maxsplit=1)[0].strip().lower() for r in reqs}


def test_the_robot_extra_carries_what_the_robot_verbs_import():
    """An installed TT-Robotics gets the sim's optional formats and servers from the root `robot` extra: MCAP export
    (data), ONNX and the ZeroMQ bridge of `tt-robotics sim serve|check` (serve). Without pyzmq those verbs exit 7."""
    robot = _names(tomllib.loads((REPO / "pyproject.toml").read_text())["project"]["optional-dependencies"]["robot"])
    sim = tomllib.loads((REPO / "sim" / "pyproject.toml").read_text())["project"]["optional-dependencies"]
    need = _names(sim["data"]) | _names(sim["serve"])
    assert need <= robot, f"missing from the robot extra: {sorted(need - robot)}"
    assert "pyzmq" in robot

