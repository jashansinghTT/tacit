# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt-robotics status`, `stop NAME`, `logs NAME` and their API (DEVSTACK-677, v3 D4) against this box recorded at
18:56 UTC on 2026-12-10 (`fixtures/running/`: tt's `model ps --json`, docker's containers, the two co-hosts' status
bodies): the reference stack on chips 0-2 (two co-hosts with several published ports, the LLM) and X-VLA on chip 3."""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from tt_robotics import board, config, jobs
from tt_robotics.cli import app
from tt_robotics.robotics import api as robotics_api
from tt_robotics.robotics import running

FIX = Path(__file__).parent / "fixtures" / "running"
runner = CliRunner()
XVLA = "changh95/xvla-base-p150"


class FakeDocker:
    def __init__(self, containers):
        self._c = containers

    def containers(self):
        return list(self._c)

    def port_open(self, host, port):        # no app answers on the app's ports (stack.find_apps)
        return False


@pytest.fixture()
def box(tmp_path, monkeypatch):
    """The recorded box: a fake `tt` (ps, stop, logs), docker's containers, and each URL's answer (all `ok` unless
    a test says otherwise)."""
    monkeypatch.setenv("HOME", str(tmp_path / "user"))          # the other homes' vision builds: never the real ones
    log = tmp_path / "argv.jsonl"
    (tmp_path / "ps.json").write_text((FIX / "tt-model-ps.json").read_text())
    exe = tmp_path / "tt"
    exe.write_text(f"""#!{sys.executable}
import json, os, sys
open({str(log)!r}, "a").write(json.dumps(sys.argv[1:]) + "\\n")
a = sys.argv[1:]
if a[:2] == ["model", "ps"]:
    print(open({str(tmp_path / 'ps.json')!r}).read())
elif a[:2] == ["model", "stop"]:
    print(json.dumps({{"stopped": [a[2]]}}) if "--json" in a else f"Stopped {{a[2]}}")
elif a[:2] == ["model", "list"] and os.path.exists({str(tmp_path / 'catalog-ok')!r}):
    print(open({str(Path(__file__).parent / 'fixtures' / 'tt-model-list-p300x2.json')!r}).read())
elif a[:2] == ["model", "logs"]:
    n = int(a[a.index("--tail") + 1]) if "--tail" in a else 3
    print("\\n".join(f"{{a[2]}} line {{i}}" for i in range(1, n + 1)))
""")
    exe.chmod(0o755)
    monkeypatch.setenv("TT_ROBOTICS_TT", str(exe))
    ttm = tmp_path / "tt-model"                  # tt's tt-model: `stop TARGET --name NAME` (tt's own stop has no --name)
    ttm.write_text(f"""#!{sys.executable}
import json, sys
open({str(log)!r}, "a").write(json.dumps(["tt-model", *sys.argv[1:]]) + "\\n")
print(f"stopped {{sys.argv[sys.argv.index('--name') + 1]}}" if "--name" in sys.argv else "stopped")
""")
    ttm.chmod(0o755)
    monkeypatch.setenv("TT_ROBOTICS_TT_MODEL", str(ttm))
    docker = tmp_path / "docker"                # `docker logs --tail N CONTAINER` (tt's advice for a bundle's tail)
    docker.write_text(f"""#!{sys.executable}
import json, sys
open({str(log)!r}, "a").write(json.dumps(["docker", *sys.argv[1:]]) + "\\n")
a = sys.argv[1:]
n = int(a[a.index("--tail") + 1]) if "--tail" in a else 3
print("\\n".join(f"{{a[-1]}} line {{i}}" for i in range(1, n + 1)))
""")
    docker.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    containers = [board.Container(**c) for c in json.loads((FIX / "containers.json").read_text())]
    monkeypatch.setattr(board, "Box", lambda: FakeDocker(containers))
    bodies = {"http://127.0.0.1:21013/": json.loads((FIX / "status-speech.json").read_text()),
              "http://127.0.0.1:21004/": json.loads((FIX / "status-vision.json").read_text())}
    answers: dict[str, str] = {}
    monkeypatch.setattr(running, "_get", lambda url: (answers.get(url, "ok"), bodies.get(url)))
    (config.RUN_DIR / "health.json").unlink(missing_ok=True)
    for f in (config.RUN_DIR / "cache").glob("tt-model-list-*.json"):
        f.unlink()
    # as recorded: this home's `demo up` started the reference stack's three groups (its state.json says so)
    state = config.RUN_DIR / "state.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps({"recipe": "default", "app": {}, "groups": {
        g: {"container": c, "started_by_tt_robotics": True} for g, c in (
            ("vision", "tt-model-cohost-vision-p150"), ("speech", "tt-model-cohost-speech-blackhole-p150"),
            ("llm", "tt-model-gpt-oss-20b-blackhole-fast-p150"))}}))
    sysfs = tmp_path / "sysfs"
    for i in range(4):
        (sysfs / f"tenstorrent!{i}").mkdir(parents=True)
    monkeypatch.setattr(running.catalog, "SYSFS", sysfs)

    class B:
        def catalog(self, answers: bool):
            (tmp_path / "catalog-ok").write_text("1") if answers else (tmp_path / "catalog-ok").unlink(missing_ok=True)

        def answer(self, url, result):
            answers[url] = result

        bodies_ = bodies

        @property
        def calls(self):
            return [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []

        def ps(self, served):
            (tmp_path / "ps.json").write_text(json.dumps({"served": served, "probed": False}))
    yield B()
    state.unlink(missing_ok=True)
    shutil.rmtree(config.RUN_DIR / "stacks", ignore_errors=True)


def _invoke(*args):
    return runner.invoke(app, list(args), env={"COLUMNS": "200"})


# ---------------------------------------------------------------------------------------------- rows
def test_one_row_per_model_with_each_co_host_member_its_chips_and_endpoints(box):
    """677.1 / 677.5: two co-host containers publishing several ports become one row per member."""
    rows = running.running()
    assert [(r.name, r.group, r.chips, r.endpoint) for r in rows] == [
        ("hamer", "vision", [0], "http://127.0.0.1:21000"), ("gaze", "vision", [0], "http://127.0.0.1:21001"),
        ("rfdetr", "vision", [0], "http://127.0.0.1:21002"), ("vggt", "vision", [0], "http://127.0.0.1:21003"),
        ("whisper", "speech", [1], "http://127.0.0.1:21010"), ("s2pro", "speech", [1], "http://127.0.0.1:21011"),
        ("music3", "speech", [1], "http://127.0.0.1:21012"), ("llm", None, [2], "http://127.0.0.1:21020/v1"),
        ("xvla-base-p150", None, [3], "http://127.0.0.1:21030")]
    by = {r.name: r for r in rows}
    assert by["hamer"].role == "perception" and by["xvla-base-p150"].role == "policy" and by["llm"].role is None
    manifest = config.HOME / "build" / "cohost-vision" / "tt_kernel_manifest.json"     # another test may have built it
    assert by["whisper"].target == "jashansinghTT/cohost-speech-blackhole"
    assert by["hamer"].target == (str(manifest) if manifest.is_file() else "tacit/cohost-vision")
    assert by["llm"].stack == "reference" and by["xvla-base-p150"].stack is None
    assert {r.health for r in rows} == {"ready"} and running.free_chips(rows) == []


def test_a_row_names_the_stack_that_started_its_container_and_no_other(box):
    """Nate's QB2 test, finding 20: the policy-perception stack's members, and a GR00T served on its own, were labelled
    "(reference)": any container whose name matched a recipe group was. The stack is the one whose record (this home's
    `demo up` state, or a `serve --stack` record) started that very container."""
    (config.RUN_DIR / "state.json").unlink()                            # nobody here ran `demo up`
    rows = running.running()
    assert {r.name: r.stack for r in rows if r.stack} == {}
    assert {r.name: r.started_by for r in rows}["hamer"] == "tt"
    rec = config.RUN_DIR / "stacks" / "policy-perception.json"         # `serve --stack policy-perception` started vision
    rec.parent.mkdir(parents=True, exist_ok=True)
    rec.write_text(json.dumps({"started": {"vision": {"container": "tt-model-cohost-vision-p150",
                                                      "since": "2026-12-10T02:22:15.919364285Z", "at": 0}}}))
    by = {r.name: r for r in running.running()}
    assert {n for n, r in by.items() if r.stack} == {"hamer", "gaze", "rfdetr", "vggt"}
    assert by["hamer"].stack == "policy-perception" and by["hamer"].started_by == "tt-robotics"
    rec.write_text(json.dumps({"started": {"vision": {"container": "tt-model-cohost-vision-p150", "since": "earlier"}}}))
    assert running.running()[0].stack is None                         # a record of an older container with that name
    res = _invoke("status")
    assert "reference" not in res.stdout + res.stderr and "policy-perception" not in res.stdout + res.stderr


def test_roles_are_the_same_with_or_without_a_catalog_copy(box, monkeypatch):
    """lead, 19:31 UTC: S2 Pro and MiniMax Music 3 were `perception` with the copy under run/ and `-` without it.
    A member's role is its own (speech synthesis and music are not perception); a bundle's does not hang on the copy."""
    monkeypatch.setenv("TT_ROBOTICS_HW", "p300x2")
    want = {"hamer": "perception", "vggt": "perception", "whisper": "perception", "s2pro": None, "music3": None,
            "llm": None, "xvla-base-p150": "policy"}
    seen = []
    for case in ("no copy, tt fails", "no copy, tt answers", "the copy from that read"):
        if case == "no copy, tt answers":
            box.catalog(True)
        roles = {r.name: r.role for r in running.running()}
        seen.append(case)
        assert {k: roles[k] for k in want} == want, case
    assert (config.RUN_DIR / "cache").exists() and seen[-1] == "the copy from that read"


def test_a_co_host_outside_the_recipe_is_read_from_its_status_endpoint(box, monkeypatch):
    """No recipe group: the members and their ports come from the co-host's own status (its last published port)."""
    monkeypatch.setattr(running, "_recipe", lambda: {"groups": []})
    rows = [r for r in running.running() if r.container == "tt-model-cohost-speech-blackhole-p150"]
    assert [(r.name, r.group, r.endpoint) for r in rows] == [
        ("whisper", "cohost-speech-blackhole", "http://127.0.0.1:21010"),
        ("s2pro", "cohost-speech-blackhole", "http://127.0.0.1:21011"),
        ("music3", "cohost-speech-blackhole", "http://127.0.0.1:21012")]


def test_status_json_is_stable(box):
    """677.2: the shape the web UI and scripts read."""
    res = _invoke("status", "--json")
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)
    assert set(out) == {"models", "app", "free_chips", "held", "command"} and out["command"] == "tt-robotics status"
    assert set(out["app"]) == {"running", "url", "version", "home", "this_home", "command"}
    x = out["models"][-1]
    assert x == {"name": "xvla-base-p150", "model": XVLA, "bundle": XVLA, "role": "policy", "group": None, "chips": [3],
                 "endpoint": "http://127.0.0.1:21030", "health": "ready", "why": "answers", "uptime_s": 183,
                 "container": "tt-model-xvla-base-p150-default", "stack": None, "started_by": "tt",
                 "commands": {"logs": "tt robotics logs xvla-base-p150", "stop": "tt robotics stop xvla-base-p150"},
                 "owner": None, "instance": None, "also_stops": []}
    assert out["models"][0]["commands"] == {"logs": "tt robotics logs vision", "stop": "tt robotics stop vision"}
    # ui: a co-host member names its model, and `bundle` the co-host the catalog lists (so it can say "running")
    whisper = next(m for m in out["models"] if m["name"] == "whisper")
    assert (whisper["model"], whisper["bundle"]) == ("Whisper large-v3", "jashansinghTT/cohost-speech-blackhole")


# -------------------------------------------------------------------------------------------- health
def test_a_member_holding_the_chip_is_busy(box):
    """677.4: the co-host says which member runs on the chip now (its `device_owner`)."""
    box.bodies_["http://127.0.0.1:21013/"]["device_owner"] = "music3"
    by = {r.name: r for r in running.running()}
    assert (by["music3"].health, by["music3"].why) == ("busy", "running a request on the chip")
    assert by["whisper"].health == "ready"


def test_a_member_holding_the_chip_before_it_ever_answered_is_warming_up_not_busy(box):
    """qa F11: VGGT, 16 s into the co-host's boot, is the co-host's device_owner while it warms up; it has not
    answered since the container started, so it is starting, not serving a request. Once it has answered, holding the
    chip is a request: busy."""
    served = json.loads((FIX / "tt-model-ps.json").read_text())["served"]
    for s in served:
        if s["container"] == "tt-model-cohost-vision-p150":
            s["uptime_s"] = 16
    box.ps(served)
    vision_status = "http://127.0.0.1:21004/"
    box.bodies_[vision_status]["device_owner"] = "vggt"
    by = {r.name: r for r in running.running()}
    assert (by["vggt"].health, by["vggt"].why) == ("starting", "warming up on the chip")
    box.bodies_[vision_status]["device_owner"] = None
    assert {r.name: r for r in running.running()}["vggt"].health == "ready"       # it answered: recorded
    box.bodies_[vision_status]["device_owner"] = "vggt"
    assert ({r.name: r for r in running.running()}["vggt"].health) == "busy"


def test_a_timed_out_check_is_busy_after_a_recent_answer_and_down_after_the_grace(box, monkeypatch):
    """677.4 (D4): as models/base.py does, a time-out from a model that answered in the last 120 s is busy."""
    running.running()                                           # every endpoint answered: recorded
    box.answer("http://127.0.0.1:21030/health", "timeout")
    x = {r.name: r for r in running.running()}["xvla-base-p150"]
    assert x.health == "busy" and "timed out" in x.why
    seen = json.loads((config.RUN_DIR / "health.json").read_text())
    seen["http://127.0.0.1:21030/health"]["ok_at"] -= running.BUSY_GRACE_S + 1
    (config.RUN_DIR / "health.json").write_text(json.dumps(seen))
    assert {r.name: r for r in running.running()}["xvla-base-p150"].health == "down"


@pytest.mark.parametrize("result,uptime,ready,expect", [
    ("refused", 60, None, "starting"),        # booting: never answered since its container started
    ("http 503", 60, None, "starting"),
    ("refused", 7200, None, "down"),          # never answered in an hour: not starting any more
    ("ok", 60, False, "starting"),            # answers, but the co-host says the member is not ready yet
    ("ok", 60, True, "ready"),
])
def test_health_rules(result, uptime, ready, expect):
    seen: dict = {}
    assert running.judge(result, key="u", since="t0", uptime_s=uptime, seen=seen, now=1000.0, member_ready=ready)[0] == expect


def test_a_model_that_answered_then_stopped_answering_is_down():
    seen = {"u": {"ok_at": 900.0, "since": "t0"}}
    assert running.judge("refused", key="u", since="t0", uptime_s=50, seen=seen, now=1000.0)[0] == "down"
    # a new container (another start time) is judged afresh: starting
    assert running.judge("refused", key="u", since="t1", uptime_s=50, seen=seen, now=1000.0)[0] == "starting"


def test_status_says_why_a_row_is_not_ready(box):
    box.answer("http://127.0.0.1:21030/health", "refused")
    res = _invoke("status")
    assert res.exit_code == 0
    line = next(ln for ln in res.stdout.splitlines() if ln.startswith("xvla-base-p150"))
    assert " starting " in line and "xvla-base-p150: starting, not answering yet (connection refused)" in res.stderr
    assert "Free chips: none" in res.stderr and "Reference app:" in res.stderr


def test_the_status_table_fits_the_terminal_and_a_file_gets_every_cell(box):
    """Nate's QB2 test, finding 20: the table needed 113 columns and wrapped mid-word at 110 ("vision (r" /
    "eference)"). On a terminal the widest columns give up width, cut with …; a file or a pipe gets every cell."""
    whole = runner.invoke(app, ["status"], env={"COLUMNS": None}).stdout.splitlines()
    assert max(map(len, whole)) > 110 and not any("…" in ln for ln in whole)
    for cols in (110, 100):
        lines = runner.invoke(app, ["status"], env={"COLUMNS": str(cols)}).stdout.splitlines()
        assert max(map(len, lines)) <= cols, cols
        assert [ln.split()[0] for ln in lines] == [ln.split()[0] for ln in whole]      # every row, one line each
        llm = next(ln for ln in lines if ln.startswith("llm "))
        assert "gpt-oss-20b" in llm and "http://127.0.0.1:21020/v1" in llm and llm.rstrip().endswith(" -")
        assert any(ln.rstrip().endswith(" vision") for ln in lines)                  # GROUP whole: MODEL gave first
    res = runner.invoke(app, ["status"], env={"COLUMNS": "110"})
    assert "Started by the reference stack: vision, speech, llm" in res.stderr       # the stack, under the table
    from tt_robotics.cli.run import cut
    assert cut("jashansinghTT/gpt-oss-20b-blackhole-fast", 30) == "gpt-oss-20b-blackhole-fast"
    assert cut("jashansinghTT/gpt-oss-20b-blackhole-fast", 20) == "gpt-oss-20b-blackho…"
    assert cut("Whisper large-v3", 10) == "Whisper l…" and cut("llm", 10) == "llm"


def test_nothing_serving_says_how_to_serve(box):
    box.ps([])
    res = _invoke("status")
    assert res.exit_code == 0 and "Nothing is serving on this box." in res.stderr and "Free chips: 0, 1, 2, 3" in res.stderr


def test_a_chip_a_training_run_holds_is_not_free(box, monkeypatch):
    """Nate's QB2 test, finding 10: with `train g1-walk --chips 2` running, `status` said "Free chips: 2" while
    `serve --dry-run` named the training run as chip 2's holder. Free chips are counted with the preflight's holders."""
    from conftest import FreeBox
    from tt_robotics.robotics import chips, serving

    served = json.loads((FIX / "tt-model-ps.json").read_text())["served"]
    box.ps([s for s in served if s["container"] == "tt-model-xvla-base-p150-default"])     # X-VLA on chip 3
    run = chips.Holder(2, "claim", "tt-robotics train g1-walk (run_1)", pid=4242, ours=True)
    monkeypatch.setattr(serving, "_Box", lambda: FreeBox(held={2: run}))
    out = json.loads(_invoke("status", "--json").stdout)
    assert out["free_chips"] == [0, 1]
    assert out["held"] == [{"chip": 2, "kind": "claim", "by": "tt-robotics train g1-walk (run_1) (a TT-Robotics run, pid 4242)"}]
    res = _invoke("status")
    assert "Free chips: 0, 1" in res.stderr and "Chip 2: held by tt-robotics train g1-walk (run_1)" in res.stderr
    from tt_robotics.cli import first_screen
    assert first_screen.gather()["free_chips"] == [0, 1]                 # the first screen reads the same count


# ------------------------------------------------------------------------------------------- resolve
def test_a_name_can_be_an_instance_a_co_host_a_bundle_id_an_endpoint_or_a_container(box):
    rows = running.running(probe=False)
    assert [r.name for r in running.resolve("whisper", rows)] == ["whisper"]
    assert [r.name for r in running.resolve("speech", rows)] == ["whisper", "s2pro", "music3"]
    assert [r.name for r in running.resolve(XVLA, rows)] == ["xvla-base-p150"]
    assert [r.name for r in running.resolve("http://127.0.0.1:21030/", rows)] == ["xvla-base-p150"]
    assert [r.name for r in running.resolve("http://127.0.0.1:21020", rows)] == ["llm"]
    assert [r.name for r in running.resolve("tt-model-cohost-vision-p150", rows)] == ["hamer", "gaze", "rfdetr", "vggt"]
    with pytest.raises(running.NotRunning):
        running.resolve("gr00t", rows)


def _xvla_twice(box, monkeypatch, *, other: str = "rf-e2e-other", profile: str = "default", user: str = ""):
    """The box of the robotics e2e run on 2026-12-17 (p06t08, evidence 46-50): X-VLA unnamed on chip 0 (port 20000)
    and the same bundle again, `tt model serve … --name rf-e2e-other`, on chip 1 (port 20011). `other=""`: the second
    one is unnamed too, under another profile."""
    fix = next(c for c in json.loads((FIX / "containers.json").read_text()) if c["name"] == "tt-model-xvla-base-p150-default")
    ps = next(s for s in json.loads((FIX / "tt-model-ps.json").read_text())["served"] if s["container"] == fix["name"])
    second = f"tt-model-xvla-base-p150-{profile}" + (f".{other}" if other else "")
    labels = {**fix["labels"], "org.tenstorrent.tt-model.profile": profile} | (
        {"org.tenstorrent.tt-model.instance": other} if other else {})
    containers = [board.Container(**{**fix, "chips": [0], "ports": [20000], "user": user}),
                  board.Container(**{**fix, "name": second, "chips": [1], "ports": [20011], "labels": labels, "user": user,
                                     "started_at": "2026-12-10T18:55:40.000000000Z"})]
    box.ps([{**ps, "port": 20000, "base_url": "http://127.0.0.1:20000/v1"},
            {**ps, "container": second, "port": 20011, "base_url": "http://127.0.0.1:20011/v1", "profile": profile}])
    monkeypatch.setattr(board, "Box", lambda: FakeDocker(containers))
    return containers


def test_each_instance_of_a_bundle_that_runs_twice_has_its_own_name(box, monkeypatch):
    """Robotics e2e run, 2026-12-17 (evidence 37, 48, 49): two X-VLAs, one served with `--name rf-e2e-other`, were both
    `xvla-base-p150` in status, and `stop xvla-base-p150` gave a card that said only "Name one: tt robotics status".
    A `serve --name` instance goes by its instance name, as the reference stack's instances do."""
    _xvla_twice(box, monkeypatch)
    rows = running.running(probe=False)
    assert [(r.name, r.instance, r.chips, r.endpoint) for r in rows] == [
        ("xvla-base-p150", None, [0], "http://127.0.0.1:20000"), ("rf-e2e-other", "rf-e2e-other", [1], "http://127.0.0.1:20011")]
    res = _invoke("status")
    assert [ln.split()[0] for ln in res.stdout.splitlines()[1:]] == ["xvla-base-p150", "rf-e2e-other"]
    out = json.loads(_invoke("status", "--json").stdout)["models"]
    assert [(m["name"], m["instance"], m["commands"]["stop"]) for m in out] == [
        ("xvla-base-p150", None, "tt robotics stop xvla-base-p150"), ("rf-e2e-other", "rf-e2e-other", "tt robotics stop rf-e2e-other")]
    assert [r.name for r in running.resolve("xvla-base-p150", rows)] == ["xvla-base-p150"]
    assert [r.name for r in running.resolve("rf-e2e-other", rows)] == ["rf-e2e-other"]
    assert [r.name for r in running.resolve("http://127.0.0.1:20011", rows)] == ["rf-e2e-other"]
    # the bundle id means both: the card names each one by its status name, where it runs, and the command for it
    n = len(box.calls)
    res = _invoke("stop", XVLA, "--json")
    err = json.loads(res.stdout)["error"]
    assert res.exit_code == 2 and len(box.calls) == n + 1             # only the ps: nothing was stopped
    assert err["cause"] == f"{XVLA} matches 2 running models" and err["consequence"] == "Nothing was stopped."
    assert err["detail"] == "xvla-base-p150: chip 0, http://127.0.0.1:20000\nrf-e2e-other: chip 1, http://127.0.0.1:20011"
    assert [a["label"] for a in err["actions"]] == ["Name one: tt-robotics stop xvla-base-p150",
                                                    "Name one: tt-robotics stop rf-e2e-other"]
    res = _invoke("logs", XVLA)
    assert res.exit_code == 2 and "Name one: tt-robotics logs rf-e2e-other" in res.stderr


def test_two_containers_that_would_share_a_name_each_go_by_their_container_s(box, monkeypatch):
    """The same package unnamed under two profiles (or one instance name in two packages): no name means both."""
    _xvla_twice(box, monkeypatch, other="", profile="p150x2")
    rows = running.running(probe=False)
    assert [r.name for r in rows] == ["xvla-base-p150-default", "xvla-base-p150-p150x2"]
    assert [r.name for r in running.resolve("xvla-base-p150-p150x2", rows)] == ["xvla-base-p150-p150x2"]


# ---------------------------------------------------------------------------------------------- stop
def test_stop_runs_tt_model_stop_for_the_container(box):
    res = _invoke("stop", "xvla-base-p150", "--yes")
    assert res.exit_code == 0, res.stderr
    assert box.calls[-1] == ["model", "stop", XVLA] and f"Running: tt model stop {XVLA}" in res.stderr


def _as_user(uid: int):
    """The recorded containers, as if each ran as `uid` (tt-model's `--user uid:gid`)."""
    return [board.Container(**{**c, "user": f"{uid}:{uid}"}) for c in json.loads((FIX / "containers.json").read_text())]


def test_stop_asks_before_stopping_a_model_tt_robotics_did_not_start_and_says_whose(box, monkeypatch):
    """Nate's QB2 test, finding 19: `stop NAME` stopped whatever tt-model container matched the name, anyone's.
    X-VLA here was served with tt serve, not by TT-Robotics: without a terminal stop refuses, naming whose it is."""
    import pwd
    n = len(box.calls)
    res = _invoke("stop", "xvla-base-p150", "--json")
    err = json.loads(res.stdout)["error"]
    assert res.exit_code == 1 and len(box.calls) == n + 1          # only `tt model ps`: nothing was stopped
    assert err["cause"] == "TT-Robotics did not start xvla-base-p150" and err["consequence"] == "Nothing was stopped."
    assert "with tt serve, 3m 03s ago; it runs on chip 3" in err["detail"]
    assert [a["label"] for a in err["actions"]] == ["Stop it anyway: tt-robotics stop xvla-base-p150 --yes"]
    other = next((u for u in pwd.getpwall() if u.pw_uid not in (0, os.getuid())), None)
    if other is not None:                                           # another person's model: named, and ask them
        monkeypatch.setattr(board, "Box", lambda: FakeDocker(_as_user(other.pw_uid)))
        err = json.loads(_invoke("stop", "xvla-base-p150", "--json").stdout)["error"]
        assert err["detail"].startswith(f"It was started by {other.pw_name}, with tt serve")
        assert err["actions"][0]["label"] == f"Ask {other.pw_name} before you stop it"
    monkeypatch.setattr(board, "Box", lambda: FakeDocker(_as_user(os.getuid())))
    err = json.loads(_invoke("stop", "xvla-base-p150", "--json").stdout)["error"]
    assert f"It was started by you ({pwd.getpwuid(os.getuid()).pw_name}), with tt serve" in err["detail"]


def test_stop_asks_at_a_terminal_and_stops_on_yes(box, monkeypatch):
    from tt_robotics.cli import run
    monkeypatch.setattr(run, "interactive", lambda: True)
    res = runner.invoke(app, ["stop", "xvla-base-p150"], input="n\n", env={"COLUMNS": "200"})
    # a no is not a failure: exit 0, as at demo up's questions and tt's (robotics e2e run, e2e-new-5 d: it was 1)
    assert res.exit_code == 0 and "Stop it anyway?" in res.stderr and "Nothing was stopped." in res.stderr
    assert box.calls[-1][:2] != ["model", "stop"]
    res = runner.invoke(app, ["stop", "xvla-base-p150"], input="y\n", env={"COLUMNS": "200"})
    assert res.exit_code == 0 and box.calls[-1] == ["model", "stop", XVLA]


def test_a_model_this_home_served_stops_without_asking(box):
    """What TT-Robotics started (`serve`, `serve --stack`, `demo up`) is stopped without a question."""
    from tt_robotics.robotics import serving
    xvla = next(board.Container(**c) for c in json.loads((FIX / "containers.json").read_text())
                if c["name"] == "tt-model-xvla-base-p150-default")
    serving.note_served(xvla, XVLA)
    try:
        assert {r.name: r.started_by for r in running.running(probe=False)}["xvla-base-p150"] == "tt-robotics"
        res = _invoke("stop", "xvla-base-p150")
        assert res.exit_code == 0 and box.calls[-1] == ["model", "stop", XVLA], res.stderr
    finally:
        (config.RUN_DIR / "served.json").unlink()


def test_stop_a_co_host_stops_all_its_members_and_a_member_alone_is_refused(box):
    res = _invoke("stop", "speech", "--json")
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)
    assert out["stopped"] == ["whisper", "s2pro", "music3"] and out["name"] == "speech" and out["chips"] == [1]
    assert box.calls[-1] == ["model", "stop", "jashansinghTT/cohost-speech-blackhole", "--json"]
    n = len(box.calls)
    res = _invoke("stop", "whisper")
    assert res.exit_code == 2 and "whisper runs in the co-host speech with s2pro, music3" in res.stderr
    assert "Stop all of them: tt-robotics stop speech" in res.stderr and len(box.calls) == n + 1   # only the ps


def test_a_locally_built_co_host_stops_by_its_manifest_path(box):
    """tt-model stops a local package only by its manifest ("tacit/cohost-vision is not a pulled container package
    (nor a container manifest path)", 2026-12-10 19:17 UTC): the reference stack's vision group uses the one it was
    served from, when this home has it."""
    manifest = config.HOME / "build" / "cohost-vision" / "tt_kernel_manifest.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text("{}")
    try:
        res = _invoke("stop", "vision")
        assert res.exit_code == 0, res.stderr
        assert box.calls[-1] == ["model", "stop", str(manifest)]
    finally:
        manifest.unlink()
    assert {r.name: r for r in running.running(probe=False)}["hamer"].target == "tacit/cohost-vision"   # no manifest here


def test_a_co_host_built_in_another_home_stops_by_that_manifest_if_it_is_this_package(box, tmp_path):
    """Lead 20:58Z: from a home without the build (a checkout, a scratch home) `stop vision` named
    `tacit/cohost-vision`, which tt refuses. Another home's manifest is taken when its name is the container's label."""
    other = tmp_path / "user" / ".tacit" / "build" / "cohost-vision" / "tt_kernel_manifest.json"
    other.parent.mkdir(parents=True, exist_ok=True)
    other.write_text(json.dumps({"name": "someone-else"}))
    assert {r.name: r for r in running.running(probe=False)}["hamer"].target == "tacit/cohost-vision"
    other.write_text(json.dumps({"name": "cohost-vision"}))
    assert {r.name: r for r in running.running(probe=False)}["hamer"].target == str(other)
    res = _invoke("stop", "vision")
    assert res.exit_code == 0, res.stderr
    assert box.calls[-1] == ["model", "stop", str(other)]


def test_stop_something_not_running_is_a_card(box):
    res = _invoke("stop", "gr00t", "--json")
    assert res.exit_code == 1 and json.loads(res.stdout)["error"]["cause"] == "Nothing called gr00t is running"


def _ours_and_theirs(box, monkeypatch):
    """The e2e run's box (evidence 46-50): X-VLA unnamed on chip 0, served by this home's `serve` (Ctrl-C before
    ready), and someone's `tt model serve … --name rf-e2e-other` on chip 1; both containers run as this user."""
    from tt_robotics.robotics import serving
    ours, _ = _xvla_twice(box, monkeypatch, user=f"{os.getuid()}:{os.getgid()}")
    monkeypatch.setattr(serving, "served_here", lambda: {(ours.name, ours.started_at)})
    return f"you ({running.me()}), with tt serve, 3m 03s ago"


def test_stopping_a_serve_name_instance_stops_that_instance_alone(box, monkeypatch):
    """Robotics e2e run, 2026-12-17 (evidence 45): yes to stopping the rf-e2e-open instance on chip 1 ran
    `tt model stop changh95/xvla-base-p150`, and tt-model stopped every instance of the bundle, also ours on chip 0.
    An instance is stopped by its name, with tt's tt-model (tt's own `model stop` takes no --name)."""
    from tt_robotics.cli import run
    who = _ours_and_theirs(box, monkeypatch)
    monkeypatch.setattr(run, "interactive", lambda: True)
    res = runner.invoke(app, ["stop", "http://127.0.0.1:20011"], input="y\n", env={"COLUMNS": "200"})
    assert res.exit_code == 0, res.stderr
    assert box.calls[-1] == ["tt-model", "stop", XVLA, "--name", "rf-e2e-other"]
    assert f"TT-Robotics did not start rf-e2e-other. It was started by {who}; it runs on chip 1." in res.stderr
    assert "Stop it anyway?" in res.stderr and "also stops" not in res.stderr
    assert f"Running: tt-model stop {XVLA} --name rf-e2e-other\n" in res.stderr
    out = json.loads(_invoke("stop", "rf-e2e-other", "--yes", "--json").stdout)    # the web UI's job
    assert box.calls[-1] == ["tt-model", "stop", XVLA, "--name", "rf-e2e-other"]
    assert (out["stopped"], out["command"], out["tt"]) == (["rf-e2e-other"], f"tt-model stop {XVLA} --name rf-e2e-other",
                                                           {"output": "stopped rf-e2e-other\n"})


def test_stopping_the_unnamed_instance_says_which_instances_go_with_it_and_asks(box, monkeypatch):
    """Robotics e2e run, 2026-12-17 (evidence 50): stopping ours on chip 0 by its endpoint also stopped someone's
    rf-e2e-other on chip 1, without a question. tt-model cannot stop the unnamed instance alone, so stop names every
    model the command takes down, whose each one is, and asks; without a terminal it refuses unless --yes."""
    from tt_robotics.cli import run
    who = _ours_and_theirs(box, monkeypatch)
    rows = {m["name"]: m for m in json.loads(_invoke("status", "--json").stdout)["models"]}
    assert (rows["xvla-base-p150"]["also_stops"], rows["rf-e2e-other"]["also_stops"]) == (["rf-e2e-other"], [])
    for name in ("xvla-base-p150", "http://127.0.0.1:20000"):
        n = len(box.calls)
        res = _invoke("stop", name, "--json")
        err = json.loads(res.stdout)["error"]
        assert res.exit_code == 1 and len(box.calls) == n + 1          # only the ps: nothing was stopped
        assert err["cause"] == "Stopping xvla-base-p150 also stops rf-e2e-other"
        assert err["detail"].splitlines() == [
            (f"xvla-base-p150 is the unnamed instance of {XVLA}: tt model stop {XVLA} stops every instance of it, and "
             "tt-model cannot stop that one alone."),
            f"rf-e2e-other: started by {who}, not by TT-Robotics; it runs on chip 1."]
        assert err["consequence"] == "Nothing was stopped."
        assert [a["label"] for a in err["actions"]] == [f"Stop both: tt-robotics stop {name} --yes"]
    monkeypatch.setattr(run, "interactive", lambda: True)
    res = runner.invoke(app, ["stop", "xvla-base-p150"], input="n\n", env={"COLUMNS": "200"})
    assert res.exit_code == 0 and "Stop both?" in res.stderr and "Nothing was stopped." in res.stderr
    assert box.calls[-1][:2] != ["model", "stop"]
    res = runner.invoke(app, ["stop", "xvla-base-p150"], input="y\n", env={"COLUMNS": "200"})
    assert res.exit_code == 0 and box.calls[-1] == ["model", "stop", XVLA]
    assert f"Running: tt model stop {XVLA}  (xvla-base-p150, rf-e2e-other)" in res.stderr
    out = json.loads(_invoke("stop", "xvla-base-p150", "--yes", "--json").stdout)
    assert out["stopped"] == ["xvla-base-p150", "rf-e2e-other"] and box.calls[-1] == ["model", "stop", XVLA, "--json"]


def test_an_instance_stop_without_tt_s_tt_model_says_it_takes_the_others_along(box, monkeypatch):
    who = _ours_and_theirs(box, monkeypatch)
    monkeypatch.setattr(running.tools, "tt_model", lambda: None)
    err = json.loads(_invoke("stop", "rf-e2e-other", "--json").stdout)["error"]
    assert err["cause"] == "Stopping rf-e2e-other also stops xvla-base-p150"
    assert err["detail"].splitlines() == [
        (f"tt's tt-model was not found and tt model stop takes no --name, so tt model stop {XVLA} stops every instance "
         f"of {XVLA}."), f"rf-e2e-other: started by {who}, not by TT-Robotics; it runs on chip 1.",
        "xvla-base-p150: started by TT-Robotics, 3m 03s ago; it runs on chip 0."]


def test_a_profile_keeps_the_stop_to_that_profile(box, monkeypatch):
    """tt-model's stop without --profile also stops the package's unnamed instance under another profile."""
    _xvla_twice(box, monkeypatch, other="", profile="p150x2")
    err = json.loads(_invoke("stop", "xvla-base-p150-p150x2", "--json").stdout)["error"]
    assert err["cause"] == "TT-Robotics did not start xvla-base-p150-p150x2"     # its own question, no other model
    assert _invoke("stop", "xvla-base-p150-p150x2", "--yes").exit_code == 0
    assert box.calls[-1] == ["model", "stop", XVLA, "--profile", "p150x2"]


# ---------------------------------------------------------------------------------------------- logs
def test_logs_of_a_model_is_tt_model_logs_for_its_container_and_a_tail_is_docker_s(box, capfd):
    res = _invoke("logs", "xvla-base-p150")                      # tt writes to this terminal (fd 1) itself
    assert res.exit_code == 0 and capfd.readouterr().out.splitlines() == [f"{XVLA} line {i}" for i in (1, 2, 3)]
    assert box.calls[-1] == ["model", "logs", XVLA]
    res = _invoke("logs", "xvla-base-p150", "--tail", "2")       # tt's bundle logs take no --tail; docker's do
    assert res.exit_code == 0 and capfd.readouterr().out.splitlines() == [
        "tt-model-xvla-base-p150-default line 1", "tt-model-xvla-base-p150-default line 2"]
    assert box.calls[-1] == ["docker", "logs", "--tail", "2", "tt-model-xvla-base-p150-default"]
    out = json.loads(_invoke("logs", "hamer", "--json", "--tail", "1").stdout)
    assert out == {"name": "hamer", "lines": ["tt-model-cohost-vision-p150 line 1"],
                   "command": "docker logs --tail 1 tt-model-cohost-vision-p150"}
    assert "this is the co-host's log" in _invoke("logs", "hamer").stderr
    assert _invoke("logs", "llm", "--follow", "--json").exit_code == 2


def test_logs_of_a_serve_name_instance_are_its_own_container_s(box, monkeypatch, capfd):
    """`tt model logs BUNDLE` takes no --name and shows the unnamed instance's log: an instance's is docker's."""
    _xvla_twice(box, monkeypatch)
    res = _invoke("logs", "rf-e2e-other")
    assert res.exit_code == 0 and "Running: docker logs tt-model-xvla-base-p150-default.rf-e2e-other" in res.stderr
    assert box.calls[-1] == ["docker", "logs", "tt-model-xvla-base-p150-default.rf-e2e-other"]
    assert capfd.readouterr().out.splitlines()[0] == "tt-model-xvla-base-p150-default.rf-e2e-other line 1"
    assert _invoke("logs", "rf-e2e-other", "--follow").exit_code == 0
    assert box.calls[-1] == ["docker", "logs", "--follow", "tt-model-xvla-base-p150-default.rf-e2e-other"]
    assert _invoke("logs", "xvla-base-p150").exit_code == 0 and box.calls[-1] == ["model", "logs", XVLA]


# ----------------------------------------------------------------------------------------------- API
@pytest.fixture()
def api(box):
    a = FastAPI()
    a.include_router(robotics_api.router)
    return TestClient(a)


def test_api_status_is_status_json(api):
    got = api.get("/api/robotics/status").json()
    assert [m["name"] for m in got["models"]] == [m["name"] for m in json.loads(_invoke("status", "--json").stdout)["models"]]
    assert got["command"] == "tt-robotics status"


def test_api_stop_starts_a_job_and_refuses_unknown_names_and_lone_members(api, monkeypatch):
    ran = []

    class Job:
        cli = "tt robotics stop speech"

        def to_dict(self):
            return {"id": "job_1", "kind": "stop", "cli": self.cli}
    monkeypatch.setattr(jobs, "run_command", lambda argv, kind: ran.append((argv, kind)) or Job())
    r = api.post("/api/robotics/stop", json={"name": "speech"})
    assert r.status_code == 200 and r.json()["command"] == "tt robotics stop speech"
    assert ran == [(["tt", "robotics", "stop", "speech", "--json"], "stop")]
    assert api.post("/api/robotics/stop", json={"name": "gr00t"}).status_code == 404
    r = api.post("/api/robotics/stop", json={"name": "whisper"})
    assert r.status_code == 400 and r.json()["error"]["detail"]["next_step"] == "tt robotics stop speech"
    # X-VLA was served with tt serve, not by TT-Robotics: the page asks first, then passes --yes
    r = api.post("/api/robotics/stop", json={"name": "xvla-base-p150"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "confirm_required" and len(ran) == 1
    assert r.json()["error"]["message"].startswith("TT-Robotics did not start xvla-base-p150: It was started by")
    assert r.json()["error"]["detail"]["next_step"] == "tt robotics stop xvla-base-p150 --yes"
    assert api.post("/api/robotics/stop", json={"name": "xvla-base-p150", "yes": True}).status_code == 200
    assert ran[-1] == (["tt", "robotics", "stop", "xvla-base-p150", "--yes", "--json"], "stop")


def test_api_logs_gives_the_last_lines_and_the_command(api):
    got = api.get("/api/robotics/logs/xvla-base-p150", params={"tail": 2}).json()
    assert got["lines"] == ["tt-model-xvla-base-p150-default line 1", "tt-model-xvla-base-p150-default line 2"]
    assert got["command"] == "tt robotics logs xvla-base-p150 --follow"
    assert api.get("/api/robotics/logs/whisper", params={"tail": 1}).json()["lines"] == ["tt-model-cohost-speech-blackhole-p150 line 1"]
    assert api.get("/api/robotics/logs/gr00t").status_code == 404


def test_api_stop_refuses_a_bundle_id_that_runs_twice_and_names_each(api, box, monkeypatch):
    """A bundle id that two containers serve picked the first one in the API (the CLI refused it); each instance's
    own name gets its own log."""
    _xvla_twice(box, monkeypatch)
    r = api.post("/api/robotics/stop", json={"name": XVLA, "yes": True})
    assert r.status_code == 400 and r.json()["error"]["code"] == "ambiguous"
    assert r.json()["error"]["message"] == (f"{XVLA} matches 2 running models: xvla-base-p150: chip 0, http://127.0.0.1:20000; "
                                            "rf-e2e-other: chip 1, http://127.0.0.1:20011.")
    got = api.get("/api/robotics/logs/rf-e2e-other", params={"tail": 1}).json()
    assert got["lines"] == ["tt-model-xvla-base-p150-default.rf-e2e-other line 1"]


def test_api_stop_asks_before_taking_other_instances_along(api, box, monkeypatch):
    """The web UI's Stop: the 409 question names the instances the stop takes along (`also`), as the CLI does."""
    ran = []

    class Job:
        cli = "tt robotics stop xvla-base-p150 --yes"

        def to_dict(self):
            return {"id": "job_1", "kind": "stop", "cli": self.cli}
    monkeypatch.setattr(jobs, "run_command", lambda argv, kind: ran.append((argv, kind)) or Job())
    _ours_and_theirs(box, monkeypatch)
    r = api.post("/api/robotics/stop", json={"name": "xvla-base-p150"})
    err = r.json()["error"]
    assert r.status_code == 409 and err["code"] == "confirm_required" and ran == []
    assert err["message"].startswith("Stopping xvla-base-p150 also stops rf-e2e-other: xvla-base-p150 is the unnamed "
                                     "instance of changh95/xvla-base-p150") and err["message"].endswith(" Stop both?")
    assert err["detail"]["also"] == ["rf-e2e-other"]
    assert api.post("/api/robotics/stop", json={"name": "xvla-base-p150", "yes": True}).status_code == 200
    assert ran[-1] == (["tt", "robotics", "stop", "xvla-base-p150", "--yes", "--json"], "stop")
    r = api.post("/api/robotics/stop", json={"name": "rf-e2e-other"})          # not ours, and alone
    assert r.status_code == 409 and r.json()["error"]["detail"]["also"] == []
    assert r.json()["error"]["message"].startswith("TT-Robotics did not start rf-e2e-other: It was started by you")


def _paragraphs(lines: list[str]) -> list[str]:
    """Printed lines read back as paragraphs: a line hung two spaces in continues the one before."""
    out: list[str] = []
    for ln in lines:
        if out and ln.startswith("  ") and ln[2] != " ":
            out[-1] += " " + ln.strip()
        else:
            out.append(ln)
    return out


@pytest.mark.parametrize("cols", [120, 110, 80])
def test_stop_s_questions_wrap_between_words_and_never_split_the_stop_command(box, monkeypatch, cols):
    """Robotics e2e run, 2026-12-17 (e2e-new-6, evidence 28, 29, 38): the question before a stop that takes another
    instance along was printed as one line wider than the terminal, which broke it mid-word: at 120 columns
    "tt m|odel stop", at 110 "xvla-base-|p150" and "alon|e.". Each of its paragraphs is wrapped like a card's text: no
    line wider than the terminal, the later lines hung two spaces in, the stop command whole on one line, and read back
    the same words. The question before stopping a model TT-Robotics did not start is wrapped the same way."""
    from tt_robotics.cli import run
    who = _ours_and_theirs(box, monkeypatch)
    monkeypatch.setattr(run, "interactive", lambda: True)
    cmd = f"tt model stop {XVLA}"
    for name, question, said in (
            ("xvla-base-p150", "Stop both?",
             [(f"Stopping xvla-base-p150 also stops rf-e2e-other. xvla-base-p150 is the unnamed instance of {XVLA}: {cmd} "
               "stops every instance of it, and tt-model cannot stop that one alone."),
              f"rf-e2e-other: started by {who}, not by TT-Robotics; it runs on chip 1."]),
            ("http://127.0.0.1:20011", "Stop it anyway?",
             [f"TT-Robotics did not start rf-e2e-other. It was started by {who}; it runs on chip 1."])):
        res = runner.invoke(app, ["stop", name], input="n\n", env={"COLUMNS": str(cols)})
        lines = res.stderr.splitlines()
        asked = lines[:next(i for i, ln in enumerate(lines) if ln.startswith(question))]
        assert [ln for ln in asked if len(ln) > cols] == [], name
        assert _paragraphs(asked) == said, name
        if question == "Stop both?":
            assert len(asked) > len(said), "the long paragraph is wrapped"
            assert any(cmd in ln for ln in asked), "the stop command is whole on one line"


@pytest.mark.parametrize("cols", [110, 80])
def test_status_notes_wrap_between_words_and_never_split_a_command(box, monkeypatch, capsys, cols):
    """e2e-new-6 (integration note 2b): the notes under status's table were printed as one line each, so a long one,
    another home's app with the command that replaces it, a row's why, a chip's holder, was broken by the terminal
    mid-word. They wrap like the other notes: no line wider than the terminal, the later lines hung under the text,
    the same words read back, and `tt-robotics ui --replace` whole on one line."""
    from tt_robotics.cli import run
    from tt_robotics.cli.ui import tilde
    monkeypatch.setenv("COLUMNS", str(cols))
    replace = "`tt-robotics ui --replace`"
    out = {"models": [], "free_chips": [0, 1],
           "app": {"running": True, "url": "http://127.0.0.1:8710", "version": "2.0.0b2", "home": "/home/maria/.tacit",
                   "this_home": False, "command": "tt-robotics ui --replace"},
           "held": [{"chip": 2, "kind": "claim", "by": "tt-robotics train g1-walk (run_1) (a TT-Robotics run, pid 4242), "
                                                       "started by maria 2h 10m ago from /home/maria/.tacit"}]}
    run.print_status(out)
    lines = capsys.readouterr().err.splitlines()
    assert [ln for ln in lines if len(ln) > cols] == []
    notes: list[str] = []
    for ln in lines:
        if ln.startswith("   ") and ln[3] != " " and notes and not ln.startswith(("   Reference", "   Free", "   Chip")):
            notes[-1] += " " + ln.strip()
        elif ln.startswith("   "):
            notes.append(ln.strip())
    app_note = next(n for n in notes if n.startswith("Reference app:"))
    assert app_note == ("Reference app: running at http://127.0.0.1:8710: TT-Robotics 2.0.0b2 from /home/maria/.tacit, "
                        f"not this home's ({tilde(config.HOME)}); {replace} replaces it")
    assert any(replace in ln for ln in lines) and len(lines) > len(notes)
    assert notes[-1] == ("Chip 2: held by tt-robotics train g1-walk (run_1) (a TT-Robotics run, pid 4242), started by "
                         "maria 2h 10m ago from /home/maria/.tacit")
