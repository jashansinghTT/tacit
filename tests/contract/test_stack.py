# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt-robotics status`, `up` and `down` against a fake box: board states (ttcli.md D9), parallel start, reuse,
failure rollback of only what this run started (D3), provenance, the app's port and stop checks (D10)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from fakebox import FakeBox
from rich.console import Console
from typer.testing import CliRunner

from tt_robotics import board, config, recipes, stack
from tt_robotics.cli import app
from tt_robotics.cli.ui import Failure, Ui

TT = "/opt/tt/bin/tt-model"


def quiet_ui() -> Ui:
    return Ui(Console(file=open("/dev/null", "w"), width=200))


def states(box: FakeBox) -> dict:
    return {g["name"]: (g["state"], g.get("blocked_by")) for g in board.read(box.recipe, box)["groups"]}


def _build(built: list):
    """A vision build that writes the manifest `tt-model deploy up` is handed (`demo vision build` does)."""
    def build(g, ui):
        built.append(g["name"])
        m = Path(g["manifest_path"])
        m.parent.mkdir(parents=True, exist_ok=True)
        m.write_text(json.dumps({"name": "cohost-vision"}))
    return build


def deploy_file(box: FakeBox, n: int = 0) -> list[dict]:
    """The instances of the n-th `tt-model deploy` file this run handed tt-model."""
    import yaml
    return yaml.safe_load(Path([a for a in box.runs if a[1] == "deploy"][n][3]).read_text())["instances"]


def up(box: FakeBox, **kw):
    built = kw.pop("built", [])
    setups = kw.pop("setups", [])
    return stack.up(box.recipe, quiet_ui(), box=box, tt_model=TT, poll=0, build_vision=_build(built),
                    wait=kw.pop("wait", 0.2), setup=lambda ui: setups.append(1), **kw)


# --------------------------------------------------------------------------------------- board
def test_every_state_of_the_board():
    box = FakeBox()
    box.running("vision")
    box.running("speech", state="boot")
    box.container("tt-model-qwen-72b-p150", [2], {"org.tenstorrent.tt-model": "qwen-72b"})
    assert states(box) == {"vision": ("ready", None), "speech": ("booting", None),
                           "llm": ("blocked", "tt-model-qwen-72b-p150 (qwen-72b) holds chip 2"), "gr00t": ("absent", None)}


def test_the_same_bundle_on_the_wrong_chip_blocks():
    box = FakeBox()
    box.container("tt-model-gpt-oss-20b-blackhole-fast-p150", [3])
    assert states(box)["llm"] == ("blocked", "tt-model-gpt-oss-20b-blackhole-fast-p150 runs on chip 3, not chip 2")
    assert states(box)["gr00t"][0] == "blocked"


def test_a_foreign_server_on_a_member_port_blocks():
    box = FakeBox()
    box.ports.add(21020)
    assert states(box)["llm"] == ("blocked", "port 21020 answers, but no tt-model-gpt-oss-20b-blackhole-fast-p150.llm container runs")


def test_a_cohost_with_one_member_not_ready_is_booting():
    box = FakeBox()
    box.running("speech", state="boot")
    box.answer("speech", not_ready=("music3",))
    rows = {g["name"]: g for g in board.read(box.recipe, box)["groups"]}
    assert rows["speech"]["state"] == "booting"
    assert [(m["name"], m["ready"]) for m in rows["speech"]["members"]] == [("whisper", True), ("s2pro", True), ("music3", False)]


def test_speech_is_recognised_by_its_container_name_despite_its_repo_label():
    box = FakeBox()
    box.running("speech", labels={"org.tenstorrent.tt-model.repo": "jashansinghTT/s2-pro-blackhole"})
    assert states(box)["speech"] == ("ready", None)


def test_without_docker_the_board_judges_by_the_models_alone():
    box = FakeBox()
    box.answer("llm")
    box.docker_down = True
    r = board.read(box.recipe, box)
    assert r["docker"] is False and {g["name"]: g["state"] for g in r["groups"]}["llm"] == "ready"


# --------------------------------------------------------------------------------------- status
def test_status_json_when_nothing_runs_exits_zero_with_every_group_absent(monkeypatch):
    monkeypatch.setattr(board, "Box", FakeBox)
    res = CliRunner().invoke(app, ["demo", "status", "--json"])
    assert res.exit_code == 0
    s = json.loads(res.stdout)
    assert s["ready"] is False and s["app"] == {"running": False, "pid": None, "url": None, "healthy": False, "version": None, "home": None, "elsewhere": []}
    assert [(g["name"], g["state"], g["chips"]) for g in s["groups"]] == [
        ("vision", "absent", [0]), ("speech", "absent", [1]), ("llm", "absent", [2]), ("gr00t", "absent", [3])]
    assert set(s) == {"version", "home", "recipe", "ready", "degraded", "docker", "app", "groups"}


def test_status_human_output_names_every_chip(monkeypatch):
    box = FakeBox()
    box.running("llm")
    monkeypatch.setattr(board, "Box", lambda: box)
    res = CliRunner().invoke(app, ["demo", "status"], env={"COLUMNS": "200"})
    assert res.exit_code == 0
    assert "recipe     default · 1 of 9 models answering" in res.stdout
    assert "chip 2     llm" in res.stdout and "ready  (not started by tt-robotics)" in res.stdout


def test_status_says_what_the_app_is_and_an_unserved_optional_group_as_a_fact(monkeypatch):
    """qa F6: `demo status` named the licences but not "not a product", and "degraded: an optional group is not
    ready" read as a fault while chip 3 served another model on purpose."""
    box = FakeBox()
    for g in ("vision", "speech", "llm"):
        box.running(g)
    monkeypatch.setattr(board, "Box", lambda: box)
    res = CliRunner().invoke(app, ["demo", "status"], env={"COLUMNS": "200"})
    assert res.exit_code == 0
    assert "· optional not served: gr00t" in res.stdout and "degraded" not in res.stdout
    assert "about      the reference app: an example of what the chips do together" in res.stdout and "not a product" in res.stdout
    js = CliRunner().invoke(app, ["demo", "status", "--json"])
    assert json.loads(js.stdout)["degraded"] is True                       # --json keeps the field


# ------------------------------------------------------------------------------------------- up
def test_a_free_board_serves_the_stack_with_one_deploy_up_then_starts_the_app():
    """v3 D7: the reference stack's groups come from stacks/reference.yaml, all in one `tt-model deploy up`; the
    optional GR00T group is not served unless asked."""
    box = FakeBox()
    built = []
    out = up(box, built=built)
    assert built == ["vision"]                       # the local vision group is built before it is served
    assert box.deployed() == [("up", ["vision", "speech", "llm"])] and box.served() == []
    assert [(i["name"], i["model"], i["chips"], i["port"], i["profile"]) for i in deploy_file(box)] == [
        ("vision", str(config.HOME / "build/cohost-vision/tt_kernel_manifest.json"), [0], 21000, "p150"),
        ("speech", "jashansinghTT/cohost-speech-blackhole", [1], 21010, "p150"),
        ("llm", "jashansinghTT/gpt-oss-20b-blackhole-fast", [2], 21020, "p150")]
    assert out["url"] == "http://127.0.0.1:8710" and out["started"] == ["vision", "speech", "llm"]
    st = stack.read_state()
    assert st["recipe"] == "default" and all(g["started_by_tt_robotics"] for g in st["groups"].values())
    assert st["groups"]["llm"] == {**st["groups"]["llm"], "container": "tt-model-gpt-oss-20b-blackhole-fast-p150.llm",
                                   "stack_instance": "llm"}
    assert st["app"]["started_by_tt_robotics"] is True and st["app"]["port"] == 8710
    s = stack.status(box.recipe, box)
    assert s["ready"] is True and s["degraded"] is True          # GR00T, optional, is not there


def test_with_optional_also_serves_gr00t_detached():
    box = FakeBox()
    out = up(box, with_optional=True)
    assert box.deployed() == [("up", ["vision", "speech", "llm"])]
    assert box.served() == [[TT, "serve", "changh95/GR00T-N1.7-3B-p150", "--device-id", "3", "--port", "21030", "--detach"]]
    assert out["started"] == ["vision", "speech", "llm", "gr00t"]


def test_everything_running_means_already_running_and_nothing_is_started():
    box = FakeBox()
    for g in ("vision", "speech", "llm", "gr00t"):
        box.running(g)
    pid = box.app_up(8710)
    config.RUN_DIR.mkdir(parents=True, exist_ok=True)
    (config.RUN_DIR / "app.json").write_text(json.dumps({"pid": pid, "url": "http://127.0.0.1:8710"}))
    out = up(box)
    assert out["already_running"] is True and box.runs == []
    assert not any(g["started_by_tt_robotics"] for g in stack.read_state()["groups"].values())


def test_running_groups_are_reused_by_container_name_and_only_the_absent_one_is_served():
    """A group that runs under the name `tt serve`/v2 gave it (no `.instance`) is ours too (D9): no build, reused."""
    box = FakeBox()
    box.container("tt-model-cohost-vision-p150", [0])           # the running stack's vision group, served before deploy
    box.answer("vision")
    box.running("speech")
    built = []
    out = up(box, built=built)
    assert built == [] and box.deployed() == [("up", ["llm"])]
    st = stack.read_state()["groups"]
    assert {n: g["started_by_tt_robotics"] for n, g in st.items()} == {"vision": False, "speech": False, "llm": True}
    assert sorted(out["reused"]) == ["speech", "vision"]


def test_a_booting_group_is_waited_for_not_restarted():
    box = FakeBox()
    for g in ("vision", "speech", "llm"):
        box.running(g)
    box.running("gr00t", state="boot")
    real_get, calls = box.get, {"n": 0}

    def get(url, timeout=2.0):   # GR00T answers after a few polls
        calls["n"] += 1
        if calls["n"] > 10:
            box.answer("gr00t")
        return real_get(url, timeout)

    box.get = get
    out = up(box, wait=5)
    assert box.served() == [] and out["started"] == [] and "gr00t" in out["reused"]
    assert stack.read_state()["groups"]["gr00t"]["started_by_tt_robotics"] is False


def test_another_recipe_forgets_groups_it_does_not_have_unless_tt_robotics_started_them():
    box = FakeBox()
    for g in ("vision", "speech", "llm", "gr00t"):
        box.running(g)
    stack.write_state({"recipe": "default", "groups": {"gr00t": {"started_by_tt_robotics": False}}, "app": {}})
    smaller = {**box.recipe, "name": "no-gr00t", "groups": [g for g in box.recipe["groups"] if g["name"] != "gr00t"]}
    stack.up(smaller, quiet_ui(), box=box, tt_model=TT, poll=0, wait=0.2, setup=lambda ui: None)
    assert sorted(stack.read_state()["groups"]) == ["llm", "speech", "vision"]


def test_a_blocked_board_runs_nothing_and_names_the_holder():
    box = FakeBox()
    box.container("tt-inference-server-llama", [2])
    with pytest.raises(Failure) as e:
        up(box)
    assert e.value.cause == "Chip 2 is not free for the llm group"
    assert e.value.detail == "tt-inference-server-llama (tt-inference-server-llama) holds chip 2"
    assert e.value.consequence == "Nothing was pulled, built or served."
    assert box.runs == [] and not stack.state_path().exists()


def test_a_chip_another_run_claimed_refuses_the_deploy_naming_the_claim(monkeypatch):
    """Lead 21:25Z: what docker does not show (train's claim on chips it took) also refuses, before `deploy up`."""
    from tt_robotics.robotics import chips, stacks
    monkeypatch.setattr(stacks, "_chip_holders", lambda: {1: chips.Holder(1, "claim", "tt-robotics train cartpole (tr_1)",
                                                                          pid=4242, ours=True)})
    box = FakeBox()
    with pytest.raises(Failure) as e:
        up(box)
    assert e.value.cause == "speech: chip 1 is held by tt-robotics train cartpole (tr_1) (a TT-Robotics run, pid 4242)"
    assert e.value.consequence == "Nothing was started for the stack."
    assert box.deployed() == []


def test_a_second_bring_up_on_the_box_waits_its_turn_by_refusing():
    import fcntl
    from tt_robotics.robotics import chips
    box = FakeBox()
    with (chips.LOCKS / "tt-robotics-stack-up.lock").open("a+") as f:        # another process's hold: its own flock
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        f.write(json.dumps({"pid": 4242, "label": "serve --stack policy-perception"}))
        f.flush()
        with pytest.raises(Failure) as e:
            up(box)
        fcntl.flock(f, fcntl.LOCK_UN)
    assert e.value.cause == "another stack is being brought up: serve --stack policy-perception (pid 4242, since ?)"
    assert box.deployed() == []
    assert up(box)["started"] == ["vision", "speech", "llm"]                  # and goes once the other is done


def test_a_failure_stops_only_what_this_run_started_and_did_not_come_up():
    box = FakeBox()
    box.running("vision", state="boot")       # reused, never gets ready
    box.running("gr00t")                      # reused, ready (optional)
    box.behaviour.update(speech="fail")
    with pytest.raises(Failure) as e:
        up(box)
    assert box.deployed() == [("up", ["speech", "llm"])] and box.stopped() == []   # tt-model rolled its deploy back
    assert e.value.cause == "speech, vision did not come up"
    assert "tt-model stopped what this run's deploy started: speech, llm." in e.value.consequence
    assert "Left running (it was running before): vision" in e.value.consequence
    assert e.value.actions[-1] == "Try again: tt-robotics demo up"
    st = stack.read_state()
    assert "llm" not in st["groups"] and "speech" not in st["groups"] and st["groups"]["vision"]["started_by_tt_robotics"] is False
    assert not box.procs   # the app was not started


def test_under_tt_the_failure_card_names_the_tt_robotics_command(monkeypatch):
    """cli's H16: under TT_ROBOTICS_FRONTEND=tt the next step is tt's command (`tt robotics demo up`, v3 D3)."""
    monkeypatch.setenv("TT_ROBOTICS_FRONTEND", "tt")
    box = FakeBox()
    box.behaviour.update(llm="boot")
    with pytest.raises(Failure) as e:
        up(box)
    assert e.value.actions[-1] == "Try again: tt robotics demo up"


def test_a_group_that_boots_but_never_answers_is_stopped_with_deploy_down():
    box = FakeBox()
    for g in ("vision", "speech", "gr00t"):
        box.running(g)
    box.behaviour.update(llm="boot")
    with pytest.raises(Failure) as e:
        up(box)
    assert box.deployed() == [("up", ["llm"]), ("down", ["llm"])] and "llm" not in stack.read_state()["groups"]
    assert "Stopped what this run started and did not come up: llm." in e.value.consequence


def test_a_failed_deploy_keeps_nothing_it_started():
    """tt-model deploy up rolls back every instance of the run when one fails (no --keep-going for the demo)."""
    box = FakeBox()
    box.behaviour.update(llm="fail")
    with pytest.raises(Failure) as e:
        up(box)
    assert stack.read_state()["groups"] == {} and box.items == []
    assert e.value.cause == "llm did not come up" and "vision, speech, llm" in e.value.consequence


def test_up_never_starts_a_second_app_beside_another_homes_app():
    """v3 D38 (the user, 2026-12-14): the 2.0.0b2 app of ~/.tacit held 8710, so `demo up` from the demo home started the
    release app on 8711 and `status` showed the old one. Now up uses the app that answers, names it, starts none."""
    box = FakeBox()
    for g in ("vision", "speech", "llm", "gr00t"):
        box.running(g)
    box.app_up(8710, home="/home/someone/.tacit")
    out = up(box)
    assert out["url"] == "http://127.0.0.1:8710" and out["already_running"] is True
    assert 8711 not in box.ports and [p["url"] for p in box.procs.values()] == ["http://127.0.0.1:8710"]


def test_an_app_of_another_home_on_a_later_port_is_found_too():
    box = FakeBox()
    for g in ("vision", "speech", "llm"):
        box.running(g)
    box.app_up(8711, home="/home/someone/demo-home")
    s = stack.status(box.recipe, box)
    assert s["app"]["healthy"] is False and [a["url"] for a in s["app"]["elsewhere"]] == ["http://127.0.0.1:8711"]
    assert s["app"]["elsewhere"][0]["home"] == "/home/someone/demo-home" and s["app"]["elsewhere"][0]["this_home"] is False
    with pytest.raises(Failure) as e:
        stack.start_app(box, "127.0.0.1", None, 8710)
    assert e.value.cause == "A TT-Robotics app already answers at http://127.0.0.1:8711" and "ui --replace" in e.value.detail


def test_a_pinned_busy_port_is_refused():
    box = FakeBox()
    for g in ("vision", "speech", "llm", "gr00t"):
        box.running(g)
    box.ports.add(9000)
    with pytest.raises(Failure) as e:
        up(box, port=9000)
    assert e.value.cause == "Port 9000 is in use"


# ----------------------------------------------------------------------------------------- down
def test_down_stops_the_app_and_what_up_started_and_leaves_reused_groups():
    box = FakeBox()
    box.running("vision")
    up(box)
    out = stack.down(box.recipe, quiet_ui(), box=box, tt_model=TT)
    assert box.deployed() == [("up", ["speech", "llm"]), ("down", ["llm"]), ("down", ["speech"])] and box.stopped() == []
    assert out["left_running"] == ["vision"] and out["app"] == "stopped" and not box.procs
    assert sorted(out["stopped"]) == ["llm", "speech"] and not stack.state_path().exists()
    again = stack.down(box.recipe, quiet_ui(), box=box, tt_model=TT)
    assert again == {"app": None, "stopped": [], "left_running": [], "gone": []}


def test_down_names_a_group_served_outside_tt_robotics_after_up_ran():
    """cli's H17: llm was served with `tt serve` after `tt-robotics up`; tt saw the stack ready and never called up again."""
    box = FakeBox()
    up(box)
    st = stack.read_state()
    del st["groups"]["llm"]
    stack.write_state(st)
    ui = Ui(Console(record=True, width=200, file=open("/dev/null", "w")))
    out = stack.down(box.recipe, ui, box=box, tt_model=TT)
    assert out["left_running"] == ["llm"] and ("down", ["llm"]) not in box.deployed()
    assert "llm     left running (not started by demo up)" in ui.console.export_text()


def test_down_keep_models_stops_only_the_app():
    box = FakeBox()
    up(box)
    out = stack.down(box.recipe, quiet_ui(), box=box, tt_model=TT, keep_models=True)
    assert box.deployed() == [("up", ["vision", "speech", "llm"])] and out["app"] == "stopped"
    assert sorted(out["left_running"]) == ["llm", "speech", "vision"]
    assert all(g["started_by_tt_robotics"] for g in stack.read_state()["groups"].values())


def test_down_never_kills_a_pid_that_is_not_tt_robotics():
    box = FakeBox()
    stack.write_state({"recipe": "default", "groups": {}, "app": {"started_by_tt_robotics": True}})
    config.RUN_DIR.mkdir(parents=True, exist_ok=True)
    box.procs[555] = {"cmd": "/usr/bin/postgres -D /var/lib/pg", "url": "http://127.0.0.1:8710"}
    (config.RUN_DIR / "app.json").write_text(json.dumps({"pid": 555, "url": "http://127.0.0.1:8710"}))
    out = stack.down(box.recipe, quiet_ui(), box=box, tt_model=TT)
    assert out["app"] == "left alone: pid 555 is not TT-Robotics" and 555 in box.procs


def test_down_leaves_an_app_that_answers_for_another_home():
    box = FakeBox()
    stack.write_state({"recipe": "default", "groups": {}, "app": {"started_by_tt_robotics": True}})
    pid = box.app_up(8710, home="/home/someone/tt-robotics")
    config.RUN_DIR.mkdir(parents=True, exist_ok=True)
    (config.RUN_DIR / "app.json").write_text(json.dumps({"pid": pid, "url": "http://127.0.0.1:8710"}))
    out = stack.down(box.recipe, quiet_ui(), box=box, tt_model=TT)
    assert out["app"].startswith("left alone: the app at http://127.0.0.1:8710 belongs to /home/someone/tt-robotics")
    assert pid in box.procs


def test_down_cli_is_idempotent_and_json_keeps_stdout_clean(monkeypatch):
    monkeypatch.setattr(board, "Box", FakeBox)
    res = CliRunner().invoke(app, ["demo", "down", "--json"])
    assert res.exit_code == 0
    assert json.loads(res.stdout) == {"ok": True, "app": None, "stopped": [], "left_running": [], "gone": []}
    assert "Nothing to stop." in res.stderr


def test_up_cli_refusal_is_a_card_on_stderr_and_json_on_stdout(monkeypatch):
    box = FakeBox()
    box.container("tt-inference-server-llama", [2])
    monkeypatch.setattr(board, "Box", lambda: box)
    res = CliRunner().invoke(app, ["demo", "up", "--json"], env={"COLUMNS": "200"})
    assert res.exit_code == 1
    assert json.loads(res.stdout)["error"]["cause"] == "Chip 2 is not free for the llm group"
    assert "Chip 2 is not free for the llm group" in res.stderr and "tt model ps" in res.stderr


def test_recipe_paths_resolve_to_the_packaged_default():
    r = recipes.load()
    assert r["path"].endswith("default.toml") and recipes.load(r["path"])["name"] == "default"


def test_up_runs_setup_when_the_models_or_samples_are_missing_and_not_when_done(monkeypatch):
    from tt_robotics import steps
    box = FakeBox()
    for g in ("vision", "speech", "llm", "gr00t"):
        box.running(g)
    setups = []
    monkeypatch.setattr(steps, "setup_state", lambda: {"done": False, "summary": ""})
    up(box, setups=setups)
    assert setups == [1]
    stack.down(box.recipe, quiet_ui(), box=box, tt_model=TT)
    monkeypatch.setattr(steps, "setup_state", lambda: {"done": True, "summary": ""})
    up(box, setups=setups)
    assert setups == [1]


# ------------------------------------------------------------------------- optional groups (DECISIONS 22)
def test_up_does_not_wait_for_an_optional_group_that_is_booting():
    box = FakeBox()
    for g in ("vision", "speech", "llm"):
        box.running(g)
    box.running("gr00t", state="boot")
    out = up(box, wait=30)                    # would time out if it waited for gr00t
    assert out["url"] == "http://127.0.0.1:8710" and box.served() == []
    s = stack.status(box.recipe, box)
    assert s["ready"] is True and s["degraded"] is True
    assert {g["name"]: (g["state"], g["optional"]) for g in s["groups"]}["gr00t"] == ("booting", True)


def test_an_absent_optional_group_is_served_but_not_waited_for_and_down_stops_it():
    box = FakeBox()
    for g in ("vision", "speech", "llm"):
        box.running(g)
    box.behaviour.update(gr00t="boot")
    out = up(box, wait=30, with_optional=True)
    assert [a[2] for a in box.served()] == ["changh95/GR00T-N1.7-3B-p150"] and out["started"] == ["gr00t"]
    assert stack.read_state()["groups"]["gr00t"]["started_by_tt_robotics"] is True
    stack.down(box.recipe, quiet_ui(), box=box, tt_model=TT)
    assert box.stopped() == ["changh95/GR00T-N1.7-3B-p150"]


def test_a_blocked_optional_group_is_noted_not_refused():
    box = FakeBox()
    for g in ("vision", "speech", "llm"):
        box.running(g)
    box.container("tt-inference-server-whisper", [3])
    out = up(box)
    assert out["url"] and box.served() == []
    assert stack.status(box.recipe, box)["degraded"] is True
    again = up(box)                     # already running: the blocked optional group is not "reused"
    assert again["already_running"] is True and again["reused"] == ["vision", "speech", "llm"]


def test_an_optional_group_whose_serve_fails_does_not_stop_the_app():
    box = FakeBox()
    for g in ("vision", "speech", "llm"):
        box.running(g)
    box.behaviour.update(gr00t="fail")
    out = up(box, with_optional=True)
    assert out["url"] and box.stopped() == [] and "gr00t" not in stack.read_state()["groups"]


def test_already_running_ignores_an_optional_group_that_is_not_ready():
    box = FakeBox()
    for g in ("vision", "speech", "llm"):
        box.running(g)
    box.running("gr00t", state="boot")
    pid = box.app_up(8710)
    config.RUN_DIR.mkdir(parents=True, exist_ok=True)
    (config.RUN_DIR / "app.json").write_text(json.dumps({"pid": pid, "url": "http://127.0.0.1:8710"}))
    assert up(box)["already_running"] is True and box.runs == []


def test_up_says_when_the_app_it_starts_has_no_web_build(monkeypatch, tmp_path):
    """qa F12, `demo up`: the line comes before the app's URL, and only when there is no web build."""
    import io
    monkeypatch.setattr(config, "WEB_DIST", tmp_path / "no-dist")
    out = io.StringIO()
    box = FakeBox()
    stack.up(box.recipe, Ui(Console(file=out, width=300)), box=box, tt_model=TT, poll=0, build_vision=_build([]),
             wait=0.2, setup=lambda ui: None)
    said = out.getvalue()
    assert "This install has no web build" in said and said.index("no web build") < said.index("The reference app is running")
