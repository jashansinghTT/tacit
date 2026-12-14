# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt-robotics vision build` against a fake tt-model and a fake docker: pinned pulls, the build script's
inputs, the record that makes a second run a no-op, and failure cards."""
from __future__ import annotations

import json
import os
import stat
from pathlib import Path

import pytest
from typer.testing import CliRunner

from tt_robotics import config, recipes
from tt_robotics.cli import app
from tt_robotics.cli import vision as vision_cli

runner = CliRunner()


def _script(path: Path, body: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/usr/bin/env bash\n" + body)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return path


@pytest.fixture()
def box(tmp_path, monkeypatch):
    """A fake tt-model venv (cohost-capable), docker with an image list, and a build context."""
    monkeypatch.setenv("HOME", str(tmp_path / "user"))     # the latest-build note goes to ~/.cache: never the real one
    images = tmp_path / "docker-images.txt"
    images.write_text("")
    calls = tmp_path / "calls.log"
    pins = {i["bundle"] + "@" + i["revision"]: i["image"] for i in recipes.load()["groups"][0]["build"]["images"]}
    pull_map = "\n".join(f'  "{k}") echo "{v}" >> "{images}";;' for k, v in pins.items())
    ttm = tmp_path / "ttm"
    _script(ttm / "bin" / "python", 'case "$*" in *"tt_cohost.launch"*) exit "${FAKE_NO_COHOST:-0}";; esac; exit 0\n')
    _script(ttm / "bin" / "tt-model", f'echo "tt-model $*" >> "{calls}"\n[ "$1" = pull ] || exit 2\n'
            f'[ -n "$FAKE_PULL_FAILS" ] && {{ echo "Error: 404 revision not found" >&2; exit 1; }}\n'
            f'case "$2" in\n{pull_map}\n  *) exit 3;;\nesac\necho "pulled $2"\n')
    bindir = tmp_path / "bin"
    _script(bindir / "docker", f'echo "docker $*" >> "{calls}"\n'
            f'if [ "$1 $2" = "image inspect" ]; then grep -qxF "$3" "{images}" && exit 0 || exit 1; fi\nexit 0\n')
    ctx = tmp_path / "vision"
    ctx.mkdir()
    (ctx / "Dockerfile").write_text("FROM scratch\n")
    _script(ctx / "build.sh", f'echo "build.sh TTM=$TTM OUT=$OUT CTX=$CTX BASE=$BASE_IMAGE HAMER=$HAMER_IMAGE GAZE=$GAZE_IMAGE RFDETR=$RFDETR_IMAGE" >> "{calls}"\n'
            f'[ -n "$FAKE_BUILD_FAILS" ] && {{ echo "imports failed: No module named orjson"; exit 1; }}\n'
            f'mkdir -p "$OUT"; echo "tt-model/cohost-vision:abc123def456" >> "{images}"\n'
            f'echo \'{{"name": "cohost-vision", "container": {{"image": {{"tag": "tt-model/cohost-vision:abc123def456"}}}}}}\' > "$OUT/tt_kernel_manifest.json"\n')
    monkeypatch.setattr(config, "VISION_DIR", ctx)
    monkeypatch.setenv("TT_ROBOTICS_TT_MODEL", str(ttm / "bin" / "tt-model"))
    from tt_robotics.robotics import tools
    monkeypatch.setattr(tools, "TT_INSTALLED_TT_MODEL", tmp_path / "no-tt-install" / "tt-model")   # not this box's tt's
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
    for k in ("FAKE_NO_COHOST", "FAKE_PULL_FAILS", "FAKE_BUILD_FAILS"):
        monkeypatch.delenv(k, raising=False)
    manifest = Path(recipes.load()["groups"][0]["manifest_path"])
    (manifest.parent / vision_cli.STATE_NAME).unlink(missing_ok=True)
    manifest.unlink(missing_ok=True)
    return {"images": images, "calls": calls, "ttm": ttm, "ctx": ctx, "manifest": manifest, "pins": pins}


def _calls(box) -> list[str]:
    return box["calls"].read_text().splitlines() if box["calls"].exists() else []


def test_build_pulls_only_missing_members_at_their_pinned_revisions(box):
    box["images"].write_text("tt-model/vggt-1b-p150:2c77d478b134\n")   # the base is already loaded
    res = runner.invoke(app, ["vision", "build", "--json"])
    assert res.exit_code == 0, res.stderr
    pulls = [c for c in _calls(box) if c.startswith("tt-model pull")]
    assert pulls == ["tt-model pull changh95/hamer-p150@843986ed9b974bdb1325900cdafcc3695df195f3",
                     "tt-model pull changh95/gaze-lle-p150@d833eaf333040ee8bfb80cdea5a8f1d0b0c2e5fd",
                     "tt-model pull changh95/rf-detr-p150@4d1ac7a84b26a7c99523013a01c824f321b6e63e"]
    out = json.loads(res.stdout)
    assert out["ok"] and out["built"] and out["image"] == "tt-model/cohost-vision:abc123def456"
    assert out["manifest"] == str(config.HOME / "build" / "cohost-vision" / "tt_kernel_manifest.json")
    assert [m["pulled"] for m in out["members"]] == [False, True, True, True]
    build = next(c for c in _calls(box) if c.startswith("build.sh"))
    assert f"TTM={box['ttm']}" in build and f"OUT={box['manifest'].parent}" in build
    assert f"CTX={config.HOME / 'build' / 'cohost-vision-ctx'}" in build
    assert "BASE=tt-model/vggt-1b-p150:2c77d478b134 HAMER=tt-model/hamer-p150:3076831557f0" in build
    assert "GAZE=tt-model/gaze-lle-p150:94a42abd6b1a RFDETR=tt-model/rf-detr-p150:02df248674e8" in build
    assert "Vision group built: tt-model/cohost-vision:abc123def456" in res.stderr
    assert (config.LOGS_DIR / "vision-build.log").exists()
    # the latest build, whichever home made it, is noted for a restore from another home (lead 21:55Z)
    from tt_robotics.robotics import stacks
    noted = json.loads(stacks.last_vision_build().read_text())
    assert (noted["manifest"], noted["image"], noted["home"]) == (out["manifest"], out["image"], str(config.HOME))


def test_a_second_build_with_the_same_inputs_does_nothing_until_forced_or_changed(box):
    assert runner.invoke(app, ["vision", "build"]).exit_code == 0
    n = len(_calls(box))
    res = runner.invoke(app, ["vision", "build", "--json"])
    assert res.exit_code == 0 and json.loads(res.stdout)["built"] is False
    assert "already built" in res.stderr
    assert not any(c.startswith(("tt-model pull", "build.sh")) for c in _calls(box)[n:])
    assert vision_cli.status(vision_cli.vision_group())["built"] is True
    (box["ctx"] / "Dockerfile").write_text("FROM scratch\n# changed\n")
    assert vision_cli.status(vision_cli.vision_group())["reason"] == "its inputs changed since the last build"
    res = runner.invoke(app, ["vision", "build", "--json"])
    assert json.loads(res.stdout)["built"] is True
    n = len(_calls(box))
    assert json.loads(runner.invoke(app, ["vision", "build", "--force", "--json"]).stdout)["built"] is True
    assert any(c.startswith("build.sh") for c in _calls(box)[n:])


def test_a_failed_pull_is_a_card_naming_the_revision_and_the_log(box, monkeypatch):
    monkeypatch.setenv("FAKE_PULL_FAILS", "1")
    res = runner.invoke(app, ["vision", "build", "--json"])
    assert res.exit_code == 1
    err = json.loads(res.stdout)["error"]
    assert err["cause"] == "tt-model pull changh95/vggt-1b-p150@5904b641d1452a2b43e60a8824ed02a21e377d92 failed (exit 1)"
    assert err["evidence"] == "Error: 404 revision not found"
    assert err["consequence"] == f"The vision group was not built; chip {vision_cli.vision_group()['chips']} cannot serve it."
    assert err["log_path"].endswith("logs/vision-build.log")
    assert "✗ changh95/vggt-1b-p150@5904b641" in res.stderr
    assert not box["manifest"].exists()


def test_a_failed_image_build_is_a_card_with_the_last_log_line(box, monkeypatch):
    monkeypatch.setenv("FAKE_BUILD_FAILS", "1")
    res = runner.invoke(app, ["vision", "build", "--json"])
    assert res.exit_code == 1
    err = json.loads(res.stdout)["error"]
    assert err["cause"] == "The co-host image build failed (exit 1)"
    assert err["evidence"] == "imports failed: No module named orjson"
    assert not (box["manifest"].parent / vision_cli.STATE_NAME).exists()


def test_a_tt_model_without_the_cohost_runtime_is_refused_before_any_pull(box, monkeypatch):
    monkeypatch.setenv("FAKE_NO_COHOST", "1")
    res = runner.invoke(app, ["vision", "build"], env={"COLUMNS": "200"})
    assert res.exit_code == 1
    assert "This tt-model has no cohost kind on the tt-cohost runtime" in res.stderr and "tt robotics demo up" in res.stderr
    assert not any(c.startswith("tt-model pull") for c in _calls(box))


def test_no_tt_model_at_all_says_how_to_get_one(box, monkeypatch):
    monkeypatch.setenv("TT_ROBOTICS_TT_MODEL", str(box["ttm"] / "bin" / "missing"))
    monkeypatch.setenv("PATH", str(box["ttm"].parent / "bin"))   # fake docker only
    res = runner.invoke(app, ["vision", "build"])
    assert res.exit_code == 1 and "tt-model is not installed" in res.stderr


def test_a_tt_model_up_already_checked_is_used_and_not_shown_again(box):
    """cli's H6: `tt-robotics up` shows the tt-model row, then the vision build showed it a second time."""
    from rich.console import Console

    from tt_robotics.cli.ui import Ui
    ui = Ui(Console(record=True, width=200, file=open(os.devnull, "w")))
    out = vision_cli.build(vision_cli.vision_group(), ui, checked_tt_model=box["ttm"] / "bin" / "tt-model")
    assert out["built"] and "tt-model with the co-host runtime" not in ui.console.export_text()
    assert any(c.startswith("tt-model pull") for c in _calls(box))
