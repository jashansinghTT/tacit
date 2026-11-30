"""The `tacit` wheel carries everything an install needs: the web UI, recipes, vision build context, robot model."""
from __future__ import annotations

import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


@pytest.mark.skipif(not (REPO / "web" / "dist" / "index.html").is_file(), reason="web/dist not built (cd web && npm run build)")
@pytest.mark.skipif(shutil.which("uv") is None, reason="uv not on PATH")
def test_the_wheel_contains_the_ui_recipes_vision_context_and_robot_model(tmp_path):
    subprocess.run(["uv", "build", "--wheel", "-o", str(tmp_path), str(REPO)], check=True, capture_output=True, timeout=300)
    (wheel,) = tmp_path.glob("tacit-*.whl")
    names = set(zipfile.ZipFile(wheel).namelist())
    for want in ("tacit/_web/index.html", "tacit/_recipes/default.toml", "tacit/_vision/build.sh", "tacit/_vision/tt-model.yaml",
                 "tacit/_menagerie/franka_emika_panda/panda.xml", "tacit/_assets.lock.json", "tacit/cli/__init__.py", "tacit/app.py",
                 "tacit_sim/scene.py"):
        assert want in names, want
    assert not any(n.startswith("tacit/recipes/") for n in names)       # shipped once, as _recipes
    assert not any("__pycache__" in n for n in names)
    entry = next(n for n in names if n.endswith(".dist-info/entry_points.txt"))
    assert "tacit = tacit.cli:app" in zipfile.ZipFile(wheel).read(entry).decode()
