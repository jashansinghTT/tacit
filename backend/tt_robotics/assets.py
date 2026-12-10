# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt-robotics setup`: fetch what `assets.lock.json` pins (the MediaPipe models and the sample videos), check
each against its size and sha256, cut the sample clips the app shows, and write `samples.json`.

Downloads resume: a `.part` file is continued with an HTTP Range request. The sample videos are not
redistributed; they come from their sources and are cut here (`cut` in the lock file). An optional asset
without a URL (the AI-made Pixabay clip) is skipped with a note, or used if someone saved it in place.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path
from typing import Callable

import httpx

from . import config
from .cli.ui import Failure, Ui

CHUNK = 1 << 20


def lock() -> dict:
    return json.loads(config.ASSETS_LOCK.read_text())


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(CHUNK):
            h.update(chunk)
    return h.hexdigest()


def _mb(n: int) -> str:
    return f"{n / 1e6:.1f} MB"


def verified(a: dict, path: Path) -> bool:
    if not path.is_file():
        return False
    if a.get("size") and path.stat().st_size != a["size"]:
        return False
    return not a.get("sha256") or sha256(path) == a["sha256"]


def download(a: dict, dest: Path, progress: Callable[[str], None] = lambda s: None) -> None:
    """Fetch `a["url"]` into `dest`, resuming a `.part` file, then check size and sha256."""
    part = dest.with_name(dest.name + ".part")
    part.parent.mkdir(parents=True, exist_ok=True)
    have = part.stat().st_size if part.exists() else 0
    headers = {"Range": f"bytes={have}-"} if have else {}
    try:
        with httpx.stream("GET", a["url"], headers=headers, follow_redirects=True, timeout=httpx.Timeout(30.0, read=120.0)) as r:
            if r.status_code == 416:   # the part is already whole
                pass
            elif r.status_code not in (200, 206):
                raise Failure(f"{a['id']}: the download answered HTTP {r.status_code}", detail=a["url"],
                              consequence="It was not fetched.", actions=[f"Try again later: {_setup_cmd()}"])
            else:
                mode = "ab" if r.status_code == 206 else "wb"
                done = have if mode == "ab" else 0
                total = a.get("size") or int(r.headers.get("content-length", 0)) + done
                last = 0.0
                with part.open(mode) as f:
                    for chunk in r.iter_bytes(CHUNK):
                        f.write(chunk)
                        done += len(chunk)
                        if time.monotonic() - last > 0.5:
                            last = time.monotonic()
                            progress(f"{_mb(done)} of {_mb(total)}" if total else _mb(done))
    except httpx.HTTPError as e:
        raise Failure(f"{a['id']}: the download stopped", detail=f"{type(e).__name__}: {e}",
                      consequence="What arrived is kept; running it again resumes the download.",
                      actions=[f"Resume: {_setup_cmd()}"]) from e
    size = part.stat().st_size
    if a.get("size") and size != a["size"]:
        if size > a["size"]:
            part.unlink()
        raise Failure(f"{a['id']}: got {size:,} bytes, expected {a['size']:,}", detail=a["url"],
                      consequence="The file was not used." + (" Running it again resumes the download." if size < a["size"] else ""),
                      actions=[f"Try again: {_setup_cmd()}"])
    got = sha256(part)
    if a.get("sha256") and got != a["sha256"]:
        part.unlink()
        raise Failure(f"{a['id']}: the file is not the one the lock pins", detail=f"sha256 {got}, expected {a['sha256']}",
                      evidence=a["url"], consequence="The file was deleted and not used.",
                      actions=["If the source changed on purpose, update assets.lock.json and try again"])
    part.replace(dest)


def _ffmpeg(args: list[str]) -> None:
    if shutil.which("ffmpeg") is None:
        raise Failure("ffmpeg is not installed", detail="TT-Robotics cuts the sample clips and decodes videos with ffmpeg.",
                      actions=["Install it: sudo apt install ffmpeg"])
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise Failure("ffmpeg could not cut a sample clip", evidence=(r.stderr.strip().splitlines() or [""])[-1][:300])


def cut(a: dict, raw: Path) -> bool:
    """Make the clip and thumbnail the app shows from the raw video; False when they are already newer."""
    c = a["cut"]
    video, thumb = config.DATA / c["video"], config.DATA / c["thumb"]
    if video.is_file() and thumb.is_file() and video.stat().st_mtime >= raw.stat().st_mtime:
        return False
    vf = ([f"crop={c['crop']}"] if c.get("crop") else []) + [f"scale={c.get('width', 1280)}:-2"]
    part = video.with_name(video.stem + ".part.mp4")
    video.parent.mkdir(parents=True, exist_ok=True)
    _ffmpeg(["-ss", str(c.get("start", 0)), "-t", str(c["duration"]), "-i", str(raw), "-vf", ",".join(vf), "-c:v", "libx264",
             "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(part)])
    part.replace(video)
    _ffmpeg(["-ss", str(c["duration"] / 2), "-i", str(video), "-frames:v", "1", "-q:v", "3", str(thumb)])
    return True


def _setup_cmd() -> str:
    """The setup command as the person types it: `tt robotics demo setup` under tt, else `tt-robotics demo setup`
    (qa F16: it said the old `tt-robotics setup`)."""
    from .cli.common import prog
    return f"{prog()} demo setup"


def run(ui: Ui, *, samples: bool = True, strict: bool = True) -> dict:
    """Fetch, check and cut everything; returns `{assets: [...], samples_json, credits}`.
    With `strict=False` a sample that cannot be fetched is a warning, not a failure (models always fail)."""
    out = {"assets": [], "samples_json": None, "credits": []}
    entries = []
    for a in lock()["assets"]:
        if a["kind"] == "sample" and not samples:
            continue
        dest = config.DATA / a["dest"]
        row = {"id": a["id"], "kind": a["kind"], "path": str(dest), "status": ""}
        try:
            with ui.step(a["id"]) as st:
                if not a.get("url"):   # nothing to fetch: an asset someone saves by hand
                    if dest.is_file():
                        row["status"], row["sha256"] = "present", sha256(dest)
                        st.detail = f"saved by hand (sha256 {row['sha256'][:12]}…)"
                    else:
                        row["status"] = "skipped"
                        st.skip(f"skipped ({'optional' if a.get('optional') else 'no source'}): {a.get('manual', '')}; "
                                f"save it as {dest}, then run {_setup_cmd()} again")
                elif verified(a, dest):
                    row["status"], st.detail = "present", "present"
                else:
                    download(a, dest, lambda s, st=st: setattr(st, "detail", s))
                    row["status"], st.detail = "downloaded", f"downloaded {_mb(dest.stat().st_size)}"
                if row["status"] != "skipped" and a.get("cut"):
                    if cut(a, dest):
                        st.detail += f", cut {a['cut']['duration']} s"
                    entries.append({**a["sample"], **({"optional": True} if a.get("optional") else {})})
        except Failure as f:
            if strict or a["kind"] == "model":
                raise
            row["status"] = "failed"
            ui.note(f"{a['id']} not fetched: {f.cause}")
        out["assets"].append(row)
        if row["status"] != "skipped":
            out["credits"].append({"id": a["id"], "credit": a.get("credit"), "license": a.get("license"),
                                   "source": (a.get("sample") or {}).get("source_url") or a.get("url")})
    if samples:
        p = config.SAMPLES / "samples.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".json.part")
        tmp.write_text(json.dumps(entries, indent=2, ensure_ascii=False))
        tmp.replace(p)
        out["samples_json"] = str(p)
    return out
