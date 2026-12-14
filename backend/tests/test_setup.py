# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt-robotics setup` against a local HTTP server: pinned downloads, resume with Range, checksum refusal,
optional assets, the sample cut and samples.json, and the setup step that reads them."""
from __future__ import annotations

import hashlib
import http.server
import json
import threading
from pathlib import Path

import pytest
from test_api import _video
from typer.testing import CliRunner

from tt_robotics import assets, config, steps
from tt_robotics.cli import app
from tt_robotics.cli.ui import Failure, Ui


class _Range(http.server.SimpleHTTPRequestHandler):
    """Static files with `Range: bytes=N-` support; every request is recorded."""
    seen: list[tuple[str, str | None]] = []

    def log_message(self, *a):
        pass

    def do_GET(self):
        _Range.seen.append((self.path, self.headers.get("Range")))
        p = Path(self.directory) / self.path.lstrip("/")
        if not p.is_file():
            self.send_error(404)
            return
        data = p.read_bytes()
        rng = self.headers.get("Range")
        if rng:
            start = int(rng.split("=")[1].split("-")[0])
            if start >= len(data):
                self.send_response(416)
                self.end_headers()
                return
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{len(data) - 1}/{len(data)}")
            data = data[start:]
        else:
            self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


@pytest.fixture()
def site(tmp_path, monkeypatch):
    files = tmp_path / "site"
    files.mkdir()
    (files / "hand.task").write_bytes(b"H" * 300_000)
    _video(files / "clip.mp4", seconds=3.0)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **k: _Range(*a, directory=str(files), **k))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()  # noqa: E731
    lock = {"version": 1, "assets": [
        {"id": "hand_landmarker", "kind": "model", "dest": "models/t-hand.task", "url": f"{base}/hand.task",
         "size": 300_000, "sha256": sha(files / "hand.task"), "credit": "MediaPipe", "license": "Apache-2.0"},
        {"id": "smp_unitclip", "kind": "sample", "dest": "samples/raw/t-clip.mp4", "url": f"{base}/clip.mp4",
         "size": (files / "clip.mp4").stat().st_size, "sha256": sha(files / "clip.mp4"), "credit": "A. Person", "license": "Pexels License",
         "cut": {"video": "samples/t-clip.mp4", "thumb": "samples/t-clip.jpg", "start": 0, "duration": 2.0, "width": 320},
         "sample": {"id": "smp_unitclip", "title": "Unit clip", "video": "/media/samples/t-clip.mp4", "thumb": "/media/samples/t-clip.jpg",
                    "duration": 2.0, "kind": "real", "source_url": "https://example.org/clip"}},
        {"id": "smp_byhand", "kind": "sample", "optional": True, "dest": "samples/raw/t-byhand.mp4", "url": None, "size": None,
         "sha256": None, "manual": "save it by hand", "credit": "B. Person", "license": "Pixabay",
         "cut": {"video": "samples/t-byhand.mp4", "thumb": "samples/t-byhand.jpg", "start": 0, "duration": 1.0, "width": 320},
         "sample": {"id": "smp_byhand", "title": "By hand", "video": "/media/samples/t-byhand.mp4", "thumb": "/media/samples/t-byhand.jpg",
                    "duration": 1.0, "kind": "ai-generated"}},
    ]}
    monkeypatch.setattr(assets, "lock", lambda: lock)
    for a in lock["assets"]:
        for rel in [a["dest"], a["dest"] + ".part"] + ([a["cut"]["video"], a["cut"]["thumb"]] if a.get("cut") else []):
            (config.DATA / rel).unlink(missing_ok=True)
    saved = (config.SAMPLES / "samples.json").read_text() if (config.SAMPLES / "samples.json").exists() else None
    _Range.seen.clear()
    yield {"lock": lock, "files": files, "base": base}
    srv.shutdown()
    if saved is not None:   # other tests' sample list
        (config.SAMPLES / "samples.json").write_text(saved)


def quiet() -> Ui:
    from rich.console import Console
    return Ui(Console(file=open("/dev/null", "w"), width=200))


def test_setup_fetches_checks_and_cuts_then_a_second_run_fetches_nothing(site):
    out = assets.run(quiet())
    assert [(r["id"], r["status"]) for r in out["assets"]] == [("hand_landmarker", "downloaded"), ("smp_unitclip", "downloaded"),
                                                                ("smp_byhand", "skipped")]
    assert (config.DATA / "models/t-hand.task").stat().st_size == 300_000
    assert (config.DATA / "samples/t-clip.mp4").stat().st_size > 0 and (config.DATA / "samples/t-clip.jpg").stat().st_size > 0
    listed = json.loads((config.SAMPLES / "samples.json").read_text())
    assert [s["id"] for s in listed] == ["smp_unitclip"]
    assert [c["id"] for c in out["credits"]] == ["hand_landmarker", "smp_unitclip"]
    n = len(_Range.seen)
    again = assets.run(quiet())
    assert [r["status"] for r in again["assets"]] == ["present", "present", "skipped"] and len(_Range.seen) == n


def test_a_part_file_is_resumed_with_a_range_request(site):
    whole = (site["files"] / "hand.task").read_bytes()
    part = config.DATA / "models/t-hand.task.part"
    part.parent.mkdir(parents=True, exist_ok=True)
    part.write_bytes(whole[:120_000])
    assets.run(quiet(), samples=False)
    assert ("/hand.task", "bytes=120000-") in _Range.seen
    assert (config.DATA / "models/t-hand.task").read_bytes() == whole and not part.exists()


def test_a_file_that_is_not_the_pinned_one_is_refused_and_deleted(site):
    site["lock"]["assets"][0]["sha256"] = "0" * 64
    with pytest.raises(Failure) as e:
        assets.run(quiet(), samples=False)
    assert e.value.cause == "hand_landmarker: the file is not the one the lock pins"
    assert e.value.consequence == "The file was deleted and not used."
    assert not (config.DATA / "models/t-hand.task").exists() and not (config.DATA / "models/t-hand.task.part").exists()


def test_an_optional_clip_saved_by_hand_is_used_and_its_sha256_shown(site):
    raw = config.DATA / "samples/raw/t-byhand.mp4"
    raw.parent.mkdir(parents=True, exist_ok=True)
    _video(raw, seconds=1.5)
    out = assets.run(quiet())
    row = next(r for r in out["assets"] if r["id"] == "smp_byhand")
    assert row["status"] == "present" and len(row["sha256"]) == 64
    listed = json.loads((config.SAMPLES / "samples.json").read_text())
    assert [(s["id"], s.get("optional", False)) for s in listed] == [("smp_unitclip", False), ("smp_byhand", True)]
    raw.unlink()


def test_samples_that_cannot_be_fetched_only_warn_when_not_strict_but_models_always_fail(site):
    site["lock"]["assets"][1]["url"] = site["base"] + "/missing.mp4"
    out = assets.run(quiet(), strict=False)
    assert [r["status"] for r in out["assets"]][:2] == ["downloaded", "failed"]
    site["lock"]["assets"][0]["url"] = site["base"] + "/missing.task"
    (config.DATA / "models/t-hand.task").unlink()
    with pytest.raises(Failure) as e:
        assets.run(quiet(), strict=False)
    assert e.value.cause == "hand_landmarker: the download answered HTTP 404"


def test_the_setup_verb_shows_credits_and_keeps_stdout_json(site):
    res = CliRunner().invoke(app, ["setup", "--json"], env={"COLUMNS": "200"})
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)
    assert out["ok"] and out["samples_json"].endswith("samples.json")
    assert "Credits" in res.stderr and "smp_unitclip: A. Person · Pexels License · https://example.org/clip" in res.stderr
    assert "○ smp_byhand  skipped (optional): save it by hand" in res.stderr


def test_the_real_lock_pins_every_fetched_asset():
    lock = json.loads(Path(config.ASSETS_LOCK).read_text())
    for a in lock["assets"]:
        if a.get("url"):
            assert len(a["sha256"]) == 64 and a["size"] > 0 and a["dest"] and a["credit"] and a["license"], a["id"]
        else:
            assert a.get("optional") and a.get("manual"), a["id"]
        if a["kind"] == "sample":
            assert a["sample"]["id"] == a["id"] and a["cut"]["video"].endswith(Path(a["sample"]["video"]).name)
    assert {a["id"] for a in lock["assets"]} == {"hand_landmarker", "pose_landmarker_full", "smp_vase", "smp_jars", "smp_fake"}


def test_setup_state_reads_what_setup_wrote(site):
    assets.run(quiet())
    assert steps.setup_state(lock=site["lock"]) == {"done": True, "summary": "MediaPipe models present · 1 of 2 sample videos (1 optional skipped)"}


@pytest.mark.parametrize("frontend, prog", [("", "tt-robotics"), ("tt", "tt robotics")])
def test_a_sample_saved_by_hand_names_its_full_path_and_a_setup_command_that_parses(site, monkeypatch, frontend, prog):
    """qa F16: it said "save it as data/samples/raw/… then run tt-robotics setup again": a path relative to the home
    and the old command. Now the full path, and the command as typed (`tt robotics demo setup` under tt)."""
    import re
    if frontend:
        monkeypatch.setenv("TT_ROBOTICS_FRONTEND", frontend)
    res = CliRunner().invoke(app, ["demo", "setup"], env={"COLUMNS": "400"})
    assert res.exit_code == 0, res.stderr
    said = " ".join(res.stderr.split())
    byhand = next(a for a in site["lock"]["assets"] if a["id"] == "smp_byhand")
    assert f"save it as {config.DATA / byhand['dest']}," in said
    cmd = re.search(r"then run (.+?) again", said).group(1)
    assert cmd == f"{prog} demo setup"
    words = cmd.removeprefix(prog).split()
    assert CliRunner().invoke(app, [*words, "--help"]).exit_code == 0          # the command it names exists
