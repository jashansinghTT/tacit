# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`demo up` on a box that does not have the stack yet (tt-cli#163, finding 1).

`demo up` filled a 50 GB disk in four minutes and said nothing about sizes, and Ctrl-C left its containers running with
nothing that would stop them. Now it states what it downloads and writes, refuses when the disk cannot hold it, asks,
and stops what it started on Ctrl-C.
"""
from __future__ import annotations

import io
import json
from pathlib import Path

import pytest
from fakebox import GB, HUB, FakeBox
from rich.console import Console
from typer.testing import CliRunner

from tt_robotics import board, disk, stack
from tt_robotics.cli import app
from tt_robotics.cli import stack as stack_cli
from tt_robotics.cli.ui import THEME, Failure, Ui

TT = "/opt/tt/bin/tt-model"
SPEECH, LLM = "jashansinghTT/cohost-speech-blackhole", "jashansinghTT/gpt-oss-20b-blackhole-fast"


def recording_ui() -> tuple[Ui, io.StringIO]:
    out = io.StringIO()
    return Ui(Console(file=out, width=300, theme=THEME)), out


def _build(built: list):
    def build(g, ui):
        built.append(g["name"])
        m = Path(g["manifest_path"])
        m.parent.mkdir(parents=True, exist_ok=True)
        m.write_text(json.dumps({"name": "cohost-vision"}))
    return build


def up(box: FakeBox, ui: Ui | None = None, **kw):
    built = kw.pop("built", [])
    return stack.up(box.recipe, ui or recording_ui()[0], box=box, tt_model=TT, poll=0, build_vision=_build(built),
                    wait=kw.pop("wait", 0.2), setup=lambda ui: None, **kw)


def pulls(box: FakeBox) -> list[list[str]]:
    return [a for a in box.runs if a[1] == "pull"]


def weights_here(box: FakeBox) -> None:
    """Every group's Hugging Face weights are in the cache (`tt model pull` fetched them)."""
    box.on_disk = {**(box.on_disk or {}), **{f"{HUB}/models--{r.replace('/', '--')}": 100 * GB
                                              for g in box.recipe["groups"] for r in (g.get("disk") or {}).get("weights", [])}}


# ------------------------------------------------------------------------------------- finding 1: the disk
def test_a_fresh_box_too_small_for_the_stack_is_refused_with_both_numbers_before_anything_starts():
    box = FakeBox().fresh(free_gb=114)
    ui, out = recording_ui()
    built = []
    with pytest.raises(Failure) as e:
        up(box, ui, built=built, confirm=lambda p: True)
    assert e.value.cause == "Not enough disk space for the reference stack"
    assert e.value.detail == "It needs about 159 GB on /, and 114 GB is free there."
    assert e.value.consequence == "Nothing was pulled, built or served."
    assert e.value.actions == ["Free at least 45 GB on /, then: tt-robotics demo up"]
    assert box.runs == [] and built == [] and not stack.read_state().get("groups")
    said = out.getvalue()
    assert "This run downloads about 98 GB, and its models write about 61 GB more on their first start:" in said
    assert f"speech  {SPEECH}: 47 GB to download, 28 GB written on its first start" in said
    assert f"llm     {LLM}: 20 GB to download, 30 GB written on its first start" in said
    assert "vision  4 member images: 32 GB to download, 2.4 GB written on its first start" in said
    assert "/ has 114 GB free and this needs about 159 GB there (images, weights, converted weights)" in said


def test_bundles_pulled_by_hand_still_need_room_for_their_first_start():
    """Nate's reproduction: both bundles pulled (`tt model pull`, with their weights), then `demo up` with 50 GB free.
    Their first start converts the weights into tt-model's cache: about 61 GB with the vision co-host's."""
    box = FakeBox()
    box.on_disk, box.free = {}, {"/": 50 * GB}
    weights_here(box)
    ui, out = recording_ui()
    with pytest.raises(Failure) as e:
        up(box, ui, confirm=lambda p: True)
    assert e.value.detail == "It needs about 61 GB on /, and 50 GB is free there."
    assert box.runs == []
    assert "Its models write about 61 GB on their first start (weights converted for the chip):" in out.getvalue()
    assert f"speech  {SPEECH}: downloaded already, 28 GB written on its first start" in out.getvalue()


def test_each_part_is_counted_on_the_disk_it_lands_on():
    box = FakeBox().fresh()
    box.free = {"/": 30 * GB, "/var/lib/docker": 500 * GB, "/home/u/.cache": 500 * GB}
    p = disk.plan([g for g in box.recipe["groups"] if not g["optional"]], box, TT)
    assert {pl.mount: (round(pl.need / GB, 1), pl.holds) for pl in p.places} == {
        "/var/lib/docker": (33.9, ["images"]), "/home/u/.cache": (125.5, ["weights", "converted weights"])}
    assert p.short == []                 # / itself is nearly full, but nothing of this run lands there


def test_what_is_here_already_is_not_counted_again():
    box = FakeBox().fresh()
    box.pulled = {LLM}                                                     # pulled, weights fetched
    box.images = {"tt-model/vggt-1b-p150:2c77d478b134", "tt-model/hamer-p150:3076831557f0"}   # 2 of 4 member images
    box.on_disk = {f"{HUB}/models--openai--gpt-oss-20b": int(13.8 * GB),
                   f"{HUB}/models--fishaudio--s2-pro": int(11.0 * GB),     # shared with another bundle
                   "/home/u/.cache/tt-model/gpt-oss-20b-blackhole-fast": int(20 * GB)}   # a first start cut short
    p = disk.plan([g for g in box.recipe["groups"] if not g["optional"]], box, TT)
    need = {n.group: (round(n.image / GB, 1), round(n.weights / GB, 1), round(n.cache / GB, 1), n.pull) for n in p.needs}
    assert need == {"vision": (12.0, 8.2, 2.4, "tt robotics demo vision build"),
                    "speech": (4.1, 31.6, 28.5, f"tt model pull {SPEECH}"),
                    "llm": (0.0, 0.0, 10.0, None)}
    assert [n.what for n in p.needs] == ["2 of 4 member images", SPEECH, LLM]


def test_nothing_is_said_or_asked_when_everything_is_here():
    box = FakeBox()                 # pulled, loaded, converted
    ui, out = recording_ui()
    asked = []
    up(box, ui, confirm=lambda p: asked.append(p) or True)
    assert asked == [] and "download" not in out.getvalue() and pulls(box) == []


def test_weights_are_measured_through_the_hugging_face_cache_links(tmp_path):
    """On p06t08 the weights of a pulled bundle (3.5 GB) read as 1 MB: its huggingface_hub keeps every repo's blobs in
    one `hub/blobs/xx/` store, and the repo directory only links there. Both layouts count the blob once."""
    blob = b"w" * (1 << 20)
    old = tmp_path / "old" / "models--a--b"                       # models--a--b/blobs/<sha>, linked from snapshots/
    (old / "blobs").mkdir(parents=True)
    (old / "blobs" / "sha1").write_bytes(blob)
    (old / "snapshots" / "rev").mkdir(parents=True)
    (old / "snapshots" / "rev" / "model.safetensors").symlink_to("../../blobs/sha1")
    shared = tmp_path / "new"                                     # hub/blobs/96/<sha>, linked from models--a--b
    (shared / "blobs" / "96").mkdir(parents=True)
    (shared / "blobs" / "96" / "sha1").write_bytes(blob)
    (shared / "models--a--b" / "snapshots" / "rev").mkdir(parents=True)
    (shared / "models--a--b" / "snapshots" / "rev" / "model.safetensors").symlink_to("../../../blobs/96/sha1")
    (shared / "models--a--b" / "snapshots" / "rev" / "broken.json").symlink_to("../../../blobs/96/gone")
    box = board.Box()
    for repo in (old, shared / "models--a--b"):
        assert (1 << 20) <= box.dir_bytes(str(repo)) < (1 << 20) + 64 * 1024
    assert box.dir_bytes(str(tmp_path / "missing")) == 0


def test_it_asks_before_it_downloads_and_no_starts_nothing():
    box = FakeBox().fresh(free_gb=400)
    asked, built = [], []
    with pytest.raises(stack.Declined) as e:
        up(box, built=built, confirm=lambda p: asked.append(p.question([n.group for n in p.needs])) or False)
    assert asked == ["Download about 98 GB and serve vision, speech, llm?"]
    assert box.runs == [] and built == []
    assert e.value.plan.pull_commands() == ["tt-robotics demo vision build", f"tt model pull {SPEECH}", f"tt model pull {LLM}"]


def test_without_a_way_to_ask_it_stops_at_once_with_the_yes_and_the_pull_lines(monkeypatch):
    monkeypatch.setenv("TT_ROBOTICS_FRONTEND", "tt")
    box = FakeBox().fresh(free_gb=400)
    with pytest.raises(Failure) as e:
        up(box)                                      # no confirm: nothing can ask
    assert e.value.cause == "This run would download about 98 GB" and e.value.code == 2
    assert e.value.actions == ["Go ahead: tt robotics demo up --yes", "Or download it first: tt robotics demo vision build",
                               f"Or download it first: tt model pull {SPEECH}", f"Or download it first: tt model pull {LLM}"]
    assert box.runs == []


# ------------------------------------------------------------------------------------- finding 1: Ctrl-C
class InterruptedDeploy(FakeBox):
    """Ctrl-C while `tt-model deploy up` waits: its containers are up and booting, and the run is interrupted (Python
    stops the tt-model child too, before its own rollback finishes). `stop_too`: the second Ctrl-C, during the stops."""

    def __init__(self, stop_too: bool = False):
        super().__init__()
        self.stop_too = stop_too

    def run(self, argv, log, env=None):
        if argv[1:3] == ["deploy", "up"]:
            super().run(argv, log, env)
            for g in ("vision", "speech", "llm"):
                self.silence(g)                       # started, still booting
            raise KeyboardInterrupt
        if argv[1:3] == ["deploy", "down"] and self.stop_too:
            raise KeyboardInterrupt
        return super().run(argv, log, env)


def test_ctrl_c_during_the_deploy_stops_what_this_run_started():
    box = InterruptedDeploy()
    ui, out = recording_ui()
    with pytest.raises(KeyboardInterrupt):
        up(box, ui)
    assert box.deployed()[1:] == [("down", ["vision"]), ("down", ["speech"]), ("down", ["llm"])]
    assert box.items == [] and stack.read_state()["groups"] == {}
    said = out.getvalue()
    assert "Ctrl-C: stopping what this run started (vision, speech, llm); Ctrl-C again leaves them running." in said
    assert "Stopped. Nothing this run started is left running; tt-robotics demo up starts again." in said


def test_a_second_ctrl_c_leaves_them_to_demo_down_which_stops_them():
    box = InterruptedDeploy(stop_too=True)
    ui, out = recording_ui()
    with pytest.raises(KeyboardInterrupt):
        up(box, ui)
    assert "Left running: vision, speech, llm. Stop them: tt-robotics demo down" in out.getvalue()
    st = stack.read_state()["groups"]
    assert {n: (g["started_by_tt_robotics"], g["stack_instance"]) for n, g in st.items()} == {
        "vision": (True, "vision"), "speech": (True, "speech"), "llm": (True, "llm")}
    box.stop_too = False
    res = stack.down(box.recipe, Ui(Console(file=io.StringIO())), box=box, tt_model=TT)
    assert sorted(res["stopped"]) == ["llm", "speech", "vision"] and box.items == []


# --------------------------------------------------------------------------------------------- the command
def _cli(monkeypatch, box: FakeBox, args: list[str], *, can_ask: bool = False, answer: str = ""):
    from tt_robotics import steps
    monkeypatch.setattr(board, "Box", lambda: box)
    monkeypatch.setattr(steps, "setup_state", lambda: {"done": True, "summary": ""})
    monkeypatch.setattr(stack_cli, "_can_ask", lambda: can_ask)
    monkeypatch.setenv("TT_ROBOTICS_TT_MODEL", TT)
    from tt_robotics.cli import tt_model
    monkeypatch.setattr(tt_model, "require_cohost", lambda deploy=False: Path(TT))
    from tt_robotics.cli import vision
    monkeypatch.setattr(vision, "build", lambda g, ui, checked_tt_model=None: _build([])(g, ui))
    return CliRunner().invoke(app, ["demo", "up", *args], input=answer, env={"COLUMNS": "200"})


def test_cli_without_a_terminal_exits_2_with_the_command_to_go_on(monkeypatch):
    res = _cli(monkeypatch, FakeBox().fresh(free_gb=400), ["--with-optional", "--json"])
    assert res.exit_code == 2, res.stderr
    assert json.loads(res.stdout)["error"]["cause"] == "This run would download about 110 GB"
    assert "Go ahead: tt-robotics demo up --with-optional --json --yes" in res.stderr


def test_cli_yes_downloads_and_serves(monkeypatch):
    box = FakeBox().fresh(free_gb=400)
    res = _cli(monkeypatch, box, ["--yes"])
    assert res.exit_code == 0, res.stderr
    assert "This run downloads about 98 GB" in res.stderr and box.deployed() == [("up", ["vision", "speech", "llm"])]


def test_cli_no_at_the_question_is_a_clean_exit_with_the_pull_lines(monkeypatch):
    box = FakeBox().fresh(free_gb=400)
    res = _cli(monkeypatch, box, [], can_ask=True, answer="n\n")
    assert res.exit_code == 0, res.stderr
    assert "Download about 98 GB and serve vision, speech, llm? [y/N]" in res.stderr
    assert "Nothing was downloaded or served." in res.stderr
    assert f"→ Download it yourself: tt model pull {SPEECH}" in res.stderr and "→ Then: tt-robotics demo up" in res.stderr
    assert box.runs == []


def test_cli_too_little_disk_exits_1_even_with_yes(monkeypatch):
    res = _cli(monkeypatch, FakeBox().fresh(free_gb=100), ["--yes"])
    assert res.exit_code == 1 and "Not enough disk space for the reference stack" in res.stderr


def test_cli_ctrl_c_exits_130(monkeypatch):
    res = _cli(monkeypatch, InterruptedDeploy(), ["--yes"])
    assert res.exit_code == 130 and "Stopped. Nothing this run started is left running" in res.stderr


