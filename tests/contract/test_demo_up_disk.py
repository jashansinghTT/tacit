# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`demo up` on a box that does not have the stack yet (tt-cli#163, findings 1 and 2).

Finding 1: `demo up` filled a 50 GB disk in four minutes and said nothing about sizes, and Ctrl-C left its containers
running with nothing that would stop them. Finding 2: on a fresh box it failed after 3 minutes because tt-model's
`deploy up` refuses a bundle that is not pulled; the cause was only in serve.log and both hints on the card failed
when typed. Now `demo up` states what it downloads and writes, refuses when the disk cannot hold it, asks, pulls what is
missing, puts tt-model's first error on the card, and stops what it started on Ctrl-C.
"""
from __future__ import annotations

import io
import json
import re
from pathlib import Path

import pytest
from fakebox import GB, HUB, FakeBox
from rich.console import Console
from typer.testing import CliRunner

from tt_robotics import board, config, disk, stack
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


# ------------------------------------------------------------------------- finding 2: a fresh box comes up
def test_a_fresh_box_pulls_every_member_after_stating_the_size_then_serves_the_stack():
    box = FakeBox().fresh(free_gb=400)
    ui, out = recording_ui()
    built = []
    res = up(box, ui, built=built, confirm=lambda p: True)
    assert built == ["vision"]
    assert pulls(box) == [[TT, "pull", SPEECH, "--with-weights"], [TT, "pull", LLM, "--with-weights"]]
    assert box.deployed() == [("up", ["vision", "speech", "llm"])]
    assert [a[1] for a in box.runs] == ["pull", "pull", "deploy"]                 # every pull before the deploy
    assert res["started"] == ["vision", "speech", "llm"]
    said = out.getvalue()
    assert said.index("This run downloads about 98 GB") < said.index(f"pull {SPEECH}  about 47 GB")


def test_with_optional_pulls_the_optional_bundle_too():
    box = FakeBox().fresh(free_gb=400)
    res = up(box, with_optional=True, confirm=lambda p: True)
    assert [a[2] for a in pulls(box)] == [SPEECH, LLM, "changh95/GR00T-N1.7-3B-p150"]
    assert res["started"] == ["vision", "speech", "llm", "gr00t"]


def test_a_pull_that_fails_puts_tt_models_error_on_the_card_and_serves_nothing():
    box = FakeBox().fresh(free_gb=400)
    box.behaviour.update(speech="pull-fail")
    with pytest.raises(Failure) as e:
        up(box, confirm=lambda p: True)
    assert e.value.cause == f"Could not pull {SPEECH}"
    assert e.value.evidence.startswith(f"error: not enough disk space for the weights {SPEECH}: needs 43.0 GB more")
    assert e.value.actions == [f"Pull it here to see why: tt model pull {SPEECH}", "Then: tt-robotics demo up"]
    assert box.deployed() == [] and not stack.read_state().get("groups")


def test_a_deploy_tt_model_refuses_shows_its_first_error_and_hints_that_work():
    """The 3-minute failure of finding 2: the card said "llm, speech, vision did not come up" and pointed at
    `tt model logs` (no container to show) and at running it again (which failed the same way)."""
    box = FakeBox()
    box.behaviour.update(speech="not-pulled")        # tt-model has it in its index, but deploy up cannot find it
    with pytest.raises(Failure) as e:
        up(box, confirm=lambda p: True)
    assert e.value.evidence == (f"{SPEECH} is not a pulled container package (nor a container manifest path). Pull it "
                                f"first:  tt-model pull {SPEECH}")
    assert e.value.actions == [f"Pull it: tt model pull {SPEECH}",
                               f"Read what tt-model said: less {config.LOGS_DIR / 'serve.log'}",
                               "Then: tt-robotics demo up"]
    assert not any("tt model logs" in a for a in e.value.actions)
    assert stack.read_state()["groups"] == {}


def test_a_boot_failure_card_quotes_the_failed_instance_not_tt_models_summary():
    box = FakeBox()
    box.behaviour.update(llm="fail")
    with pytest.raises(Failure) as e:
        up(box, confirm=lambda p: True)
    assert e.value.evidence == "llm: boot failed"
    assert e.value.actions[-1] == "Try again: tt-robotics demo up"


def test_the_card_names_a_models_log_only_while_its_container_runs():
    box = FakeBox()
    for g in ("vision", "speech"):
        box.running(g)
    box.running("llm", state="boot")                  # reused (not started here), never answers
    with pytest.raises(Failure) as e:
        up(box, confirm=lambda p: True)
    assert f"See its log: tt model logs {LLM}" in e.value.actions


def test_a_blocked_chip_names_the_bundle_that_holds_it_not_a_placeholder():
    box = FakeBox()
    box.container("tt-model-xvla-base-p150-default", [2], {"org.tenstorrent.tt-model": "xvla-base-p150",
                                                          "org.tenstorrent.tt-model.repo": "changh95/xvla-base-p150"})
    with pytest.raises(Failure) as e:
        up(box)
    assert e.value.actions == ["See what holds it: tt model ps", "Stop it if it is yours: tt model stop changh95/xvla-base-p150"]
    other = FakeBox()
    other.container("tt-inference-server-llama", [2])
    with pytest.raises(Failure) as e:
        up(other)
    assert e.value.actions == ["See what holds it: tt model ps"]          # not a tt-model container: no stop line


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


class InterruptedStop(InterruptedDeploy):
    """The second Ctrl-C lands on the `nth` stop, after the ones before it went through."""

    def __init__(self, nth: int):
        super().__init__()
        self.nth, self.downs = nth, 0

    def run(self, argv, log, env=None):
        if argv[1:3] == ["deploy", "down"]:
            self.downs += 1
            if self.downs == self.nth:
                raise KeyboardInterrupt
        return super().run(argv, log, env)


def test_a_second_ctrl_c_part_way_names_only_what_is_still_running():
    box = InterruptedStop(nth=2)
    ui, out = recording_ui()
    with pytest.raises(KeyboardInterrupt):
        up(box, ui)
    said = out.getvalue()
    assert "vision  stopped (this run started it)" in said
    assert "Left running: speech, llm. Stop them: tt-robotics demo down" in said
    assert set(stack.read_state()["groups"]) == {"speech", "llm"}       # written as each one stopped
    box.nth = 0
    res = stack.down(box.recipe, Ui(Console(file=io.StringIO())), box=box, tt_model=TT)
    assert sorted(res["stopped"]) == ["llm", "speech"] and box.items == []


def _ctrl_c_on_sleep(monkeypatch):
    def sleep(_s):
        raise KeyboardInterrupt
    monkeypatch.setattr(stack.time, "sleep", sleep)


def test_ctrl_c_while_waiting_stops_the_groups_this_run_started_that_are_ready_too(monkeypatch):
    box = FakeBox()
    box.behaviour.update(speech="boot", llm="boot")
    ui, out = recording_ui()
    _ctrl_c_on_sleep(monkeypatch)
    with pytest.raises(KeyboardInterrupt):
        up(box, ui)
    said = out.getvalue()
    assert "vision  chip 0  ready" in said
    assert "Ctrl-C: stopping what this run started (vision, speech, llm)" in said
    assert box.items == [] and stack.read_state()["groups"] == {}
    assert "Stopped. Nothing this run started is left running" in said


def test_ctrl_c_while_waiting_leaves_groups_it_found_running(monkeypatch):
    box = FakeBox()
    box.running("vision")                       # running before this run: reused, not stopped
    box.behaviour.update(speech="boot", llm="boot")
    ui, out = recording_ui()
    _ctrl_c_on_sleep(monkeypatch)
    with pytest.raises(KeyboardInterrupt):
        up(box, ui)
    assert "Ctrl-C: stopping what this run started (speech, llm)" in out.getvalue()
    assert [c.name for c in box.items] == [box.group("vision")["container"]]
    assert stack.read_state()["groups"]["vision"]["started_by_tt_robotics"] is False


def test_ctrl_c_during_setup_after_the_models_are_up_stops_what_this_run_started():
    box = FakeBox()
    ui, out = recording_ui()

    def setup(_ui):
        raise KeyboardInterrupt                  # downloading the MediaPipe models

    with pytest.raises(KeyboardInterrupt):
        stack.up(box.recipe, ui, box=box, tt_model=TT, poll=0, build_vision=_build([]), wait=0.2, setup=setup)
    said = out.getvalue()
    assert "Ctrl-C: stopping what this run started (vision, speech, llm)" in said
    assert box.items == [] and stack.read_state()["groups"] == {}
    assert "Stopped. Nothing this run started is left running" in said


def test_ctrl_c_while_the_app_starts_stops_the_app_and_the_models():
    class SlowApp(FakeBox):
        spawned = False

        def spawn(self, argv, log, env=None):
            self.spawned = True
            return super().spawn(argv, log, env)

        def get(self, url, timeout=board.PROBE_TIMEOUT):
            if self.spawned and url.endswith("/api/health"):
                raise KeyboardInterrupt             # waiting for the app to answer
            return super().get(url, timeout)

    box = SlowApp()
    ui, out = recording_ui()
    with pytest.raises(KeyboardInterrupt):
        up(box, ui)
    assert box.spawned and box.procs == {}                   # the app it spawned is gone
    assert box.items == [] and stack.read_state()["groups"] == {}
    assert "Stopped. Nothing this run started is left running" in out.getvalue()


def test_ctrl_c_while_serving_the_optional_group_stops_it_and_the_stack():
    class InterruptedServe(FakeBox):
        def run(self, argv, log, env=None):
            if argv[1] == "serve":
                super().run(argv, log, env)              # its container is up
                raise KeyboardInterrupt
            return super().run(argv, log, env)

    box = InterruptedServe()
    ui, out = recording_ui()
    with pytest.raises(KeyboardInterrupt):
        up(box, ui, with_optional=True)
    assert "Ctrl-C: stopping what this run started (vision, speech, llm, gr00t)" in out.getvalue()
    assert box.stopped() == ["changh95/GR00T-N1.7-3B-p150"]
    assert box.items == [] and stack.read_state()["groups"] == {}


def test_ctrl_c_before_anything_is_pulled_says_nothing_was_started():
    box = FakeBox().fresh(free_gb=400)
    ui, out = recording_ui()

    def ask(_p):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        up(box, ui, confirm=ask)
    assert box.runs == [] and "Stopped. Nothing was pulled, built or served." in out.getvalue()


def test_ctrl_c_while_pulling_serves_nothing_and_says_how_to_go_on():
    class InterruptedPull(FakeBox):
        def run(self, argv, log, env=None):
            if argv[1] == "pull":
                raise KeyboardInterrupt
            return super().run(argv, log, env)

    box = InterruptedPull().fresh(free_gb=400)
    ui, out = recording_ui()
    with pytest.raises(KeyboardInterrupt):
        up(box, ui, confirm=lambda p: True)
    assert box.deployed() == [] and not stack.read_state().get("groups")
    assert "Stopped before anything was served; what was downloaded stays. Go on: tt-robotics demo up" in out.getvalue()


# --------------------------------------------------------------------------------------------- the command
#: What tt's catalog verifies of the reference stack, as it did on the QB2 (backend/tests/fixtures/tt-model-list-p300x2.json):
#: the LLM and GR00T, not the speech co-host. The vision co-host is built here, so the catalog is not asked about it.
VERIFIED = {LLM.lower(), "changh95/gr00t-n1.7-3b-p150"}


def _cli(monkeypatch, box: FakeBox, args: list[str], *, can_ask: bool = False, answer: str = ""):
    from tt_robotics import steps
    from tt_robotics.robotics import catalog
    # demo up's unverified-bundle question reads tt's catalog (`tt model list`): this one, never the box's tt, so the
    # answers are the same with or without a tt installed (e2e-new-3)
    monkeypatch.setattr(catalog, "verified_ids", lambda: set(VERIFIED))
    monkeypatch.setattr(board, "Box", lambda: box)
    monkeypatch.setattr(steps, "setup_state", lambda: {"done": True, "summary": ""})
    monkeypatch.setattr(stack_cli, "_can_ask", lambda: can_ask)
    from tt_robotics.cli import run as run_cli
    monkeypatch.setattr(run_cli, "_can_ask", lambda: can_ask)      # the unverified-bundle question (Nate #11)
    monkeypatch.setenv("TT_ROBOTICS_TT_MODEL", TT)
    from tt_robotics.cli import tt_model
    monkeypatch.setattr(tt_model, "require_cohost", lambda deploy=False: Path(TT))
    from tt_robotics.cli import vision
    monkeypatch.setattr(vision, "build", lambda g, ui, checked_tt_model=None: _build([])(g, ui))
    return CliRunner().invoke(app, ["demo", "up", *args], input=answer, env={"COLUMNS": "200"})


def test_cli_without_a_terminal_exits_2_with_the_command_to_go_on(monkeypatch):
    monkeypatch.setattr(stack_cli, "_unverified_to_start", lambda r, o: [])   # every bundle verified: the size question
    res = _cli(monkeypatch, FakeBox().fresh(free_gb=400), ["--with-optional", "--json"])
    assert res.exit_code == 2, res.stderr
    assert json.loads(res.stdout)["error"]["cause"] == "This run would download about 110 GB"
    assert "Go ahead: tt-robotics demo up --with-optional --json --yes" in res.stderr


def test_cli_without_a_terminal_the_unverified_bundle_is_refused_first_with_the_same_command(monkeypatch):
    """The reference stack's speech co-host is unverified: without a terminal that refusal (Nate #11) comes before the
    size one, names the same --yes, and nothing is pulled."""
    box = FakeBox().fresh(free_gb=400)
    res = _cli(monkeypatch, box, ["--with-optional", "--json"])
    assert res.exit_code == 2, res.stderr
    assert json.loads(res.stdout)["error"]["cause"].startswith("Refusing to serve an unverified bundle")
    assert "tt-robotics demo up --with-optional --json --yes" in " ".join(res.stderr.split())
    assert box.runs == []


def test_cli_yes_downloads_and_serves(monkeypatch):
    box = FakeBox().fresh(free_gb=400)
    res = _cli(monkeypatch, box, ["--yes"])
    assert res.exit_code == 0, res.stderr
    assert [a[2] for a in pulls(box)] == [SPEECH, LLM] and "This run downloads about 98 GB" in res.stderr


def test_cli_json_yes_without_a_terminal_comes_up_and_a_second_json_run_starts_nothing(monkeypatch):
    """What e2e row 679.3 runs (stdin not a terminal): `demo up --json --yes`, then `demo up --json`."""
    box = FakeBox().fresh(free_gb=400)
    res = _cli(monkeypatch, box, ["--json", "--yes"])
    assert res.exit_code == 0, res.stderr
    assert json.loads(res.stdout)["started"] == ["vision", "speech", "llm"]
    res = _cli(monkeypatch, box, ["--json"])
    assert res.exit_code == 0, res.stderr
    assert json.loads(res.stdout)["started"] == [] and "already running" in res.stderr


def test_cli_no_at_the_question_is_a_clean_exit_with_the_pull_lines(monkeypatch):
    box = FakeBox().fresh(free_gb=400)
    res = _cli(monkeypatch, box, [], can_ask=True, answer="y\nn\n")    # yes to the unverified bundle, no to the size
    assert res.exit_code == 0, res.stderr
    assert "Serve this unverified bundle? [y/N]" in res.stderr
    assert "Download about 98 GB and serve vision, speech, llm? [y/N]" in res.stderr
    assert "Nothing was downloaded or served." in res.stderr
    assert f"→ Download it yourself: tt model pull {SPEECH}" in res.stderr and "→ Then: tt-robotics demo up" in res.stderr
    assert box.runs == []


def test_cli_no_at_the_unverified_bundle_question_is_a_clean_exit_too(monkeypatch):
    """A no at either of demo up's questions is exit 0 and starts nothing: declining is not a failure, as at `stop`'s
    question and tt's own (robotics e2e run, e2e-new-5 d)."""
    box = FakeBox().fresh(free_gb=400)
    res = _cli(monkeypatch, box, [], can_ask=True, answer="n\n")
    assert res.exit_code == 0, res.stderr
    assert "Serve this unverified bundle? [y/N]" in res.stderr and "Nothing was served." in res.stderr
    assert "Download about" not in res.stderr and box.runs == []


def test_cli_too_little_disk_exits_1_even_with_yes(monkeypatch):
    res = _cli(monkeypatch, FakeBox().fresh(free_gb=100), ["--yes"])
    assert res.exit_code == 1 and "Not enough disk space for the reference stack" in res.stderr


def test_cli_ctrl_c_exits_130(monkeypatch):
    res = _cli(monkeypatch, InterruptedDeploy(), ["--yes"])
    assert res.exit_code == 130 and "Stopped. Nothing this run started is left running" in res.stderr


@pytest.mark.parametrize("answer", ["", "y\n"], ids=["at the unverified-bundle question", "at the size question"])
def test_cli_ctrl_c_at_the_question_exits_130_and_starts_nothing(monkeypatch, answer):
    box = FakeBox().fresh(free_gb=400)
    res = _cli(monkeypatch, box, [], can_ask=True, answer=answer)   # end of input: what click turns Ctrl-C into too
    assert res.exit_code == 130, res.stderr
    assert "Aborted" not in res.stderr and "Stopped. Nothing was pulled, built or served." in res.stderr
    assert box.runs == []


def test_every_tt_robotics_command_a_demo_up_card_names_exists():
    """Every hint works as typed: each `tt-robotics …` line above parses with this CLI's own commands and options."""
    import typer.main
    root = typer.main.get_command(app)
    lines = ["tt-robotics demo up --with-optional --json --yes", "tt-robotics demo vision build", "tt-robotics demo down",
             "tt-robotics demo up --recipe default --port 8711 --wait 60"]
    for line in lines:
        args = line.split()[1:]
        cmd, ctx = root, None
        while hasattr(cmd, "commands") and args and args[0] in cmd.commands:
            cmd, args = cmd.commands[args[0]], args[1:]
        ctx = cmd.make_context(line, list(args), resilient_parsing=False)
        assert ctx is not None, line


# ----------------------------------------------------------------------------------------------- serve.log
def test_first_error_reads_through_progress_bars_colours_and_tracebacks():
    assert stack.first_error(["\x1b[31merror: nope\x1b[0m"]) == "error: nope"
    assert stack.first_error(["Downloading 10%\r", "$ tt-model deploy up x.yaml", "  NAME  MODEL", "",
                              "Traceback (most recent call last):", '  File "x", line 1', "    f()",
                              "OSError: [Errno 28] No space left on device"]) == "OSError: [Errno 28] No space left on device"
    lines = ["✗ waiting for 2 instance(s) to be ready  speech did not come up", "✗ speech: the server exited during boot",
             "  out of device memory", "  log · alloc failed", "error: reference: speech did not come up"]
    assert stack.first_error(lines, ["speech", "llm"]) == "speech: the server exited during boot: out of device memory"
    assert stack.first_error(["all good", "ready"]) == ""


def test_first_error_joins_tt_models_explanation_it_wrapped_at_80_columns():
    """From serve.log on p06t08: without a terminal tt-model wraps its notes, and the card quoted "… printed on the"."""
    lines = ["waiting for 1 instance(s) to be ready…", "✗ waiting for 1 instance(s) to be ready  policy did not come up  17.1s",
             "  ✓ stopped 1 container(s)", "  ✗ policy: the container exited before the server was ready",
             "    The engine stopped during boot. The reason is in what it printed on the", "  way out.",
             "    log · Failed to export ASIC to Fabric node ID mapping: filesystem error: cannot create directories:",
             "    try:", "      full log:  tt-model logs changh95/xvla-base-p150",
             "e2e: policy did not come up; stopped the deployment (pass --keep-going to keep the instances that did)"]
    assert stack.first_error(lines, ["policy"]) == ("policy: the container exited before the server was ready: The engine "
                                                    "stopped during boot. The reason is in what it printed on the way out.")


def test_log_since_reads_from_a_byte_offset_past_multibyte_lines(tmp_path):
    log = tmp_path / "serve.log"
    log.write_text("✓ earlier run ✓✓✓\n")
    mark = log.stat().st_size
    with log.open("a") as f:
        f.write("pull 50%\rpull 100%\nerror: this run\n")
    assert stack.log_since(log, mark) == ["pull 100%", "error: this run"]


def test_down_names_a_command_that_works_when_a_stack_group_will_not_stop():
    class StuckDown(FakeBox):
        def run(self, argv, log, env=None):
            return 1 if argv[1:3] == ["deploy", "down"] else super().run(argv, log, env)

    box = StuckDown()
    up(box)
    with pytest.raises(Failure) as e:
        stack.down(box.recipe, Ui(Console(file=io.StringIO())), box=box, tt_model=TT)
    assert e.value.cause == "tt-model deploy down (llm) failed (exit 1)"
    assert e.value.actions == [f"Try: tt model stop {LLM}"]
    assert not re.search(r"tt model stop tt-model", " ".join(e.value.actions))
