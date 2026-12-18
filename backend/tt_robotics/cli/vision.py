# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt-robotics vision build`: the local vision group (chip 0) as a tt-model co-host image (ttcli.md D7).

The four member images are pulled at the revisions the recipe pins (`tt-model pull <bundle>@<rev>`,
only when docker does not have them), then `models/cohost-vision/build.sh` (packaged as
`tt_robotics/_vision`) builds the image and renders `$TT_ROBOTICS_HOME/build/cohost-vision/tt_kernel_manifest.json`
with tt-model's own Python. What went in is recorded next to the manifest, so a second run with the
same inputs does nothing. Output goes to `$TT_ROBOTICS_HOME/logs/vision-build.log`.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import typer

from .. import config, recipes
from . import tt_model
from .common import emit_json, prog
from .ui import Failure, Ui, tilde

STATE_NAME = "tt-robotics-build.json"


def vision_group(recipe: str = "default") -> dict:
    g = next((g for g in recipes.load(recipe).get("groups", []) if g.get("source") == "local" and g.get("build")), None)
    if g is None:
        raise Failure(f"Recipe {recipe} has no local vision group to build", consequence="Nothing was built.")
    return g


def inputs_digest(group: dict) -> str:
    """What the image is made from: the build context's files and the pinned member images."""
    h = hashlib.sha256()
    for p in sorted(config.VISION_DIR.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            h.update(str(p.relative_to(config.VISION_DIR)).encode() + b"\0" + p.read_bytes() + b"\0")
    h.update(json.dumps(group["build"]["images"], sort_keys=True).encode())
    return h.hexdigest()


def docker_has(image: str) -> bool:
    return subprocess.run(["docker", "image", "inspect", image], capture_output=True).returncode == 0


def manifest_image(manifest: Path) -> str | None:
    try:
        return json.loads(manifest.read_text())["container"]["image"]["tag"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def status(group: dict) -> dict:
    """Is the built group current? `{built, image, manifest, reason}` (no network, a few docker calls)."""
    manifest = Path(group["manifest_path"])
    image = manifest_image(manifest)
    try:
        rec = json.loads((manifest.parent / STATE_NAME).read_text())
    except (OSError, ValueError):
        rec = {}
    if not image:
        return {"built": False, "image": None, "manifest": str(manifest), "reason": "not built yet"}
    if not docker_has(image):
        return {"built": False, "image": image, "manifest": str(manifest), "reason": f"image {image} is not in docker"}
    if rec.get("inputs") != inputs_digest(group):
        return {"built": False, "image": image, "manifest": str(manifest), "reason": "its inputs changed since the last build"}
    return {"built": True, "image": image, "manifest": str(manifest), "reason": "up to date"}


def _run(cmd: list[str], log: Path, what: str, env: dict | None = None) -> None:
    with log.open("a") as f:
        f.write(f"\n$ {' '.join(cmd)}\n")
        f.flush()
        r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env=env)
    if r.returncode != 0:
        tail = [ln.strip() for ln in log.read_text(errors="replace").splitlines() if ln.strip()]
        raise Failure(f"{what} failed (exit {r.returncode})", evidence=tail[-1][:300] if tail else "", log_path=str(log))


def build(group: dict, ui: Ui, force: bool = False, checked_tt_model: str | Path | None = None) -> dict:
    """Pull what is missing, build, record. Returns `{built, image, manifest, members}`. `checked_tt_model`:
    a cohost-capable tt-model the caller already checked and showed (`tt-robotics up`), so it is not shown twice."""
    if shutil.which("docker") is None:
        raise Failure("docker is not installed", detail="The vision group runs as a docker image.",
                      consequence="Nothing was built.")
    manifest = Path(group["manifest_path"])
    if checked_tt_model is not None:
        tm = Path(checked_tt_model)
    else:
        with ui.step("tt-model with the co-host runtime") as st:
            tm = tt_model.require_cohost()
            st.detail = tilde(tm)
    images = group["build"]["images"]
    members = []
    if not force:
        now = status(group)
        if now["built"]:
            ui.row("○", f"vision group already built: {now['image']}", "muted")
            from ..robotics import stacks
            stacks.note_vision_build(Path(now["manifest"]), now["image"])
            return {"built": False, "image": now["image"], "manifest": now["manifest"],
                    "members": [{**i, "pulled": False} for i in images]}
    config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log = config.LOGS_DIR / "vision-build.log"
    log.write_text(f"tt-robotics vision build {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n")
    try:
        for img in images:
            ref = f"{img['bundle']}@{img['revision']}"
            with ui.step(f"{img['bundle']}@{img['revision'][:8]}") as st:
                pulled = False
                if docker_has(img["image"]):
                    st.detail = "image present"
                else:
                    _run([str(tm), "pull", ref], log, f"tt-model pull {ref}")
                    if not docker_has(img["image"]):
                        raise Failure(f"{ref} did not load {img['image']}", consequence="The vision group was not built.",
                                      actions=["Check the pinned revision and image in the recipe"], log_path=str(log))
                    pulled, st.detail = True, "pulled"
                members.append({**img, "pulled": pulled})
        env = {**os.environ, "TTM": str(tt_model.venv(tm)), "OUT": str(manifest.parent),
               "CTX": str(config.BUILD_DIR / "cohost-vision-ctx"), **{i["env"]: i["image"] for i in images}}
        with ui.step("co-host image and manifest") as st:
            _run(["bash", str(config.VISION_DIR / group["build"].get("script", "build.sh"))], log, "The co-host image build", env=env)
            image = manifest_image(manifest)
            if not image:
                raise Failure("The build wrote no manifest", detail=str(manifest), log_path=str(log))
            st.detail = image
    except Failure as f:
        f.consequence = f.consequence or f"The vision group was not built; chip {group['chips']} cannot serve it."
        f.actions = f.actions or [f"Read the log: less {tilde(log)}", f"Try again: {prog()} demo vision build"]
        f.log_path = f.log_path or str(log)
        raise
    (manifest.parent / STATE_NAME).write_text(json.dumps(
        {"image": image, "inputs": inputs_digest(group), "images": images, "built_at": time.time()}, indent=2))
    from ..robotics import stacks
    stacks.note_vision_build(manifest, image)
    return {"built": True, "image": image, "manifest": str(manifest), "members": members}


def register(app: typer.Typer) -> None:
    vision_app = typer.Typer(help="The local vision group (HaMeR, Gaze-LLE, RF-DETR, VGGT-1B in one co-host).", no_args_is_help=True)
    app.add_typer(vision_app, name="vision", rich_help_panel="The app and its models")

    @vision_app.command("build")
    def build_cmd(
        force: bool = typer.Option(False, "--force", help="Rebuild even when the image is up to date."),
        recipe: str = typer.Option("default", "--recipe", help="Recipe name or path."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Build the vision co-host image from pinned member images and render its manifest."""
        ui = Ui()
        try:
            out = build(vision_group(recipe), ui, force=force)
        except Failure as f:
            ui.card(f)
            if json_out:
                emit_json({"ok": False, "error": f.to_dict()})
            raise typer.Exit(1) from None
        if out["built"]:
            ui.say(f"Vision group built: {out['image']}")
            ui.note(f"manifest {tilde(out['manifest'])}")
        if json_out:
            emit_json({"ok": True, **out})
