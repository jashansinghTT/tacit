# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The serve preflight (v3 D39, ACCEPTANCE U3): before `tt serve` starts anything, the chip(s) and port are resolved and
checked against what holds them. A taken one is refused naming the holder and the command that frees it; with nothing
asked for, the first free chip and port are picked (as tt-model picks them) and said; with no free chip every holder is
listed. The same document in `--dry-run`, `--json`, POST /serve (409 `preflight`) and GET /serve/preflight. A fake box
(conftest.FreeBox) and a fake `tt` that records what it was asked: nothing reads the real chips."""
from __future__ import annotations

import json
import sys

import pytest
from conftest import FreeBox
from fastapi import FastAPI
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from tt_robotics import board
from tt_robotics.cli import app
from tt_robotics.robotics import api as robotics_api
from tt_robotics.robotics import catalog, running, serving
from tt_robotics.robotics.chips import Holder

XVLA = "changh95/xvla-base-p150"
RLDX = "changh95/RLDX-1-PT-p150"        # another policy, to serve where X-VLA holds the chip (X-VLA itself serves already)
runner = CliRunner()


def _row(name, model, chips, container, group=None):
    return running.RunningModel(name=name, model=model, role=None, group=group, chips=chips, endpoint="", health="ready",
                                why="", uptime_s=1, container=container, stack=None, started_by="tt", bundle=model)


XVLA_HOLDS_3 = dict(held={3: Holder(3, "model", "tt-model-xvla-base-p150-default", model="xvla-base-p150")},
                    rows=[_row("xvla-base-p150", XVLA, [3], "tt-model-xvla-base-p150-default")])
DEMO_ON_0_2 = dict(held={0: Holder(0, "model", "tt-model-cohost-vision-p150.vision", model="cohost-vision"),
                         1: Holder(1, "model", "tt-model-cohost-speech-blackhole-p150.speech", model="cohost-speech"),
                         2: Holder(2, "model", "tt-model-gpt-oss-20b-blackhole-fast-p150.llm", model="gpt-oss")},
                   rows=[_row("hamer", "HaMeR", [0], "tt-model-cohost-vision-p150.vision", group="vision"),
                         _row("whisper", "Whisper", [1], "tt-model-cohost-speech-blackhole-p150.speech", group="speech"),
                         _row("llm", "gpt-oss", [2], "tt-model-gpt-oss-20b-blackhole-fast-p150.llm")])


def _box(monkeypatch, **kw):
    monkeypatch.setattr(serving, "_Box", lambda: FreeBox(**kw))


def _both(*parts):
    held, rows = {}, []
    for p in parts:
        held.update(p["held"])
        rows += p["rows"]
    return {"held": held, "rows": rows}


@pytest.fixture()
def tt(tmp_path, monkeypatch):
    """A fake `tt` that records every call and serves (exit 0)."""
    log = tmp_path / "argv.jsonl"
    exe = tmp_path / "tt"
    exe.write_text(f"#!{sys.executable}\nimport json, sys\nopen({str(log)!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n")
    exe.chmod(0o755)
    monkeypatch.setenv("TT_ROBOTICS_TT", str(exe))
    monkeypatch.setattr(serving, "running_container", lambda model, container=None: None)
    return lambda: [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []


def _invoke(*args):
    return runner.invoke(app, list(args), env={"COLUMNS": "300"})


# ------------------------------------------------------------------------------------------------ refused
def test_a_requested_chip_that_is_taken_is_refused_before_tt_runs(tt, monkeypatch):
    """D42's first half: X-VLA holds chip 3, so serving onto chip 3 is refused, naming it and its stop command."""
    _box(monkeypatch, **_both(XVLA_HOLDS_3, DEMO_ON_0_2))
    res = _invoke("serve", RLDX, "--device-id", "3")
    assert res.exit_code == 1 and tt() == []                              # tt serve never ran
    assert "Chip 3 is held by xvla-base-p150" in res.stderr and "Nothing was started." in res.stderr
    assert "Free chip 3: tt robotics stop xvla-base-p150" in res.stderr
    assert f"Or let serve pick a free chip: tt robotics serve {RLDX}" in res.stderr


def test_the_refusal_in_json_carries_the_preflight(tt, monkeypatch):
    _box(monkeypatch, **XVLA_HOLDS_3)
    res = _invoke("serve", RLDX, "--device-id", "3", "--json")
    out = json.loads(res.stdout)
    assert res.exit_code == 1 and out["ok"] is False and out["error"]["cause"] == "Chip 3 is held by xvla-base-p150"
    pf = out["preflight"]
    assert pf["ok"] is False and pf["reason"] == "chip_taken" and pf["chips"] == [3]
    assert pf["holders"] == [{"chip": 3, "port": None, "name": "xvla-base-p150", "model": XVLA,
                              "container": "tt-model-xvla-base-p150-default", "kind": "model", "stop": "tt robotics stop xvla-base-p150"}]
    # the actions as failures.action() makes them, in the preflight and in the command's error (lead, 19:32Z)
    free = {"label": "Free chip 3", "kind": "command", "command": "tt robotics stop xvla-base-p150"}
    assert pf["error"]["actions"][0] == free and out["error"]["actions"][0] == free
    assert all("command" in a for a in out["error"]["actions"] if a["kind"] == "command")


def test_a_requested_port_that_is_taken_is_refused_naming_its_holder_and_a_free_port(tt, monkeypatch):
    c = board.Container("tt-model-xvla-base-p150-default", True, [3], {"org.tenstorrent.tt-model": "xvla-base-p150"}, ports=[20000])
    _box(monkeypatch, rows=XVLA_HOLDS_3["rows"], containers=[c], open_ports={20000, 20001, 8710}, listeners={8710: (941394, "python -m tt_robotics.cli demo serve")})
    res = _invoke("serve", "changh95/other-p150", "--port", "20000", "--json")
    pf = json.loads(res.stdout)["preflight"]
    assert res.exit_code == 1 and pf["reason"] == "port_taken" and tt() == []
    assert pf["holders"][0]["name"] == "xvla-base-p150" and pf["holders"][0]["stop"] == "tt robotics stop xvla-base-p150"
    labels = {a["label"]: a["command"] for a in pf["error"]["actions"]}
    assert labels["Or use a free port"] == "tt robotics serve changh95/other-p150 --port 20002"
    res = _invoke("serve", "changh95/other-p150", "--port", "8710", "--json")
    h = json.loads(res.stdout)["preflight"]["holders"][0]
    assert h["kind"] == "process" and h["pid"] == 941394 and h["stop"] is None       # not a model: not TT-Robotics' to stop


def test_with_no_free_chip_every_holder_is_listed_with_its_stop_command(tt, monkeypatch):
    held = {**XVLA_HOLDS_3["held"], **DEMO_ON_0_2["held"]}
    held[1] = Holder(1, "process", "/opt/tt-lab/bin/lab --chip 1", pid=5150)
    _box(monkeypatch, held=held, rows=XVLA_HOLDS_3["rows"] + DEMO_ON_0_2["rows"])
    res = _invoke("serve", RLDX, "--json")
    pf = json.loads(res.stdout)["preflight"]
    assert res.exit_code == 1 and pf["reason"] == "no_free_chip" and pf["chips"] is None
    assert [(h["chip"], h["name"], h["stop"]) for h in pf["holders"]] == [
        (0, "vision", "tt robotics stop vision"), (1, "/opt/tt-lab/bin/lab --chip 1", None),
        (2, "llm", "tt robotics stop llm"), (3, "xvla-base-p150", "tt robotics stop xvla-base-p150")]
    note = pf["error"]["actions"][1]
    assert "not TT-Robotics' to stop" in note["label"] and note["kind"] == "note" and "command" not in note
    assert _invoke("serve", RLDX).stderr.count("Free chip") == 3


def test_a_chip_that_does_not_exist_is_refused(tt, monkeypatch):
    res = _invoke("serve", XVLA, "--device-id", "7", "--json")
    assert res.exit_code == 1 and json.loads(res.stdout)["preflight"]["reason"] == "no_such_chip"
    assert _invoke("serve", XVLA, "--device-id", "three").exit_code == 2


# ------------------------------------------------------------------------------------------------ picked
def test_with_nothing_asked_it_picks_the_free_chip_and_port_and_hands_tt_what_was_typed(tt, monkeypatch):
    """D42's second half: chip 3 free (X-VLA stopped), the demo stack on 0-2: chip 3 and port 20000 are picked and said;
    tt serve gets exactly what was typed (676.5), because tt-model picks the same way."""
    _box(monkeypatch, **DEMO_ON_0_2)
    res = _invoke("serve", XVLA, "--yes")
    assert res.exit_code == 0, res.stderr
    assert "preflight  tt serves it on chip 3, port 20000 (picked: the first free chip and port)" in res.stderr
    assert tt() == [["serve", XVLA, "--yes"]]


def test_chips_is_device_id_so_the_preflight_and_tt_model_name_the_same_chip(tt, monkeypatch):
    """Robotics e2e run, 2026-12-17 (e2e-new-5 b, evidence 08): `serve X --chips 3 --dry-run`, train's name for the
    flag, said "tt serves it on chip 0 (picked …)" and passed `--chips 3` on as typed, to the policy server's command,
    while tt-model picked chip 0 itself. --chips is --device-id: the preflight checks chip 3, and tt gets --device-id."""
    _box(monkeypatch)                                              # every chip free: without it, chip 0 is picked
    res = _invoke("serve", XVLA, "--chips", "3", "--dry-run")
    assert res.exit_code == 0, res.stderr
    assert "preflight  tt serves it on chip 3 (as asked), port 20000" in res.stderr
    assert tt()[-1] == ["serve", XVLA, "--device-id", "3", "--dry-run"] and "--chips" not in res.stderr
    out = json.loads(_invoke("serve", XVLA, "--chips", "3", "--dry-run", "--json").stdout)
    assert out["preflight"]["chips"] == [3] and out["preflight"]["summary"].startswith("tt serves it on chip 3 (as asked)")
    assert out["command"] == f"tt serve {XVLA} --device-id 3 --dry-run --json"
    _box(monkeypatch, **XVLA_HOLDS_3)                              # a held chip is refused under either name
    res = _invoke("serve", RLDX, "--chips", "3")
    assert res.exit_code == 1 and "Chip 3 is held by xvla-base-p150" in res.stderr


def test_a_busy_default_port_moves_the_pick_up(tt, monkeypatch):
    _box(monkeypatch, open_ports={20000, 20001})
    pf = serving.preflight(XVLA)
    assert pf["ok"] and pf["picked"] and pf["chips"] == [0] and pf["port"] == 20002


def test_the_pick_is_passed_on_only_when_a_process_outside_docker_holds_tt_models_choice(tt, monkeypatch):
    """tt-model picks the lowest chip no container holds; a process outside docker on it would collide."""
    _box(monkeypatch, held={0: Holder(0, "process", "/opt/tt-lab/bin/lab", pid=5150)})
    res = _invoke("serve", XVLA)
    assert res.exit_code == 0 and tt() == [["serve", XVLA, "--device-id", "1"]]
    assert "a process outside docker holds the one tt-model would take, so --device-id 1 is passed" in res.stderr


def test_a_two_chip_bundle_takes_a_whole_board_and_a_co_host_a_run_of_ports(tt, monkeypatch):
    monkeypatch.setattr(serving, "plan", lambda model, **kw: {"bundle": {"device_count": 2, "members": []}})
    _box(monkeypatch, held={1: Holder(1, "model", "c1", model="m")})
    pf = serving.preflight("changh95/gr00t-p300x2")
    assert pf["chips"] == [2, 3] and pf["need"] == {"chips": 2, "ports": 1}
    monkeypatch.setattr(serving, "plan", lambda model, **kw: {"bundle": {"device_count": 1, "members": ["a", "b", "c"]}})
    _box(monkeypatch, open_ports={20002})
    pf = serving.preflight("jashansinghTT/cohost-speech-blackhole")
    assert pf["port"] == 20003 and pf["need"]["ports"] == 3


def test_dry_run_says_the_same(tt, monkeypatch):
    _box(monkeypatch, **XVLA_HOLDS_3)
    res = _invoke("serve", RLDX, "--device-id", "3", "--dry-run")
    assert res.exit_code == 1 and "Chip 3 is held by xvla-base-p150" in res.stderr and tt() == []
    _box(monkeypatch, **DEMO_ON_0_2)
    res = _invoke("serve", XVLA, "--dry-run", "--json")
    out = json.loads(res.stdout)
    assert res.exit_code == 0 and out["dry_run"] is True and out["preflight"]["chips"] == [3] and out["preflight"]["ok"]


# ------------------------------------------------------------------------------------------------ the API
@pytest.fixture()
def client(tt, monkeypatch):
    monkeypatch.setattr(catalog, "list_models", lambda **kw: catalog.Listing(
        models=[catalog.ModelRow(id=m, name=m, role="policy", hardware=["p150"], runs_here=True, cached=True,
                                 verified=True, source="HuggingFace", size_gb=None, command=f"tt robotics serve {m}")
                for m in (XVLA, RLDX)],
        device="p300x2", argv=["tt", "model", "list"], fetched_at=0.0))
    a = FastAPI()
    a.include_router(robotics_api.router)
    return TestClient(a)


def test_get_serve_preflight_is_the_document(client, monkeypatch):
    _box(monkeypatch, **_both(XVLA_HOLDS_3, DEMO_ON_0_2))
    r = client.get("/api/robotics/serve/preflight", params={"model": RLDX, "chips": "3"})
    assert r.status_code == 200 and r.json()["reason"] == "chip_taken" and r.json()["command"] == f"tt robotics serve {RLDX} --device-id 3"
    r = client.get("/api/robotics/serve/preflight", params={"model": RLDX})
    assert r.json()["reason"] == "no_free_chip" and len(r.json()["holders"]) == 4
    _box(monkeypatch, **DEMO_ON_0_2)
    r = client.get("/api/robotics/serve/preflight", params={"model": XVLA})
    assert r.json()["ok"] and r.json()["chips"] == [3] and r.json()["port"] == 20000 and r.json()["picked"] is True


def test_post_serve_refuses_with_409_preflight_before_any_job(client, monkeypatch):
    from tt_robotics import jobs
    monkeypatch.setattr(jobs, "run_command", lambda *a, **k: pytest.fail("a job started"))
    _box(monkeypatch, **XVLA_HOLDS_3)
    r = client.post("/api/robotics/serve", json={"model": RLDX, "device_id": 3})
    assert r.status_code == 409
    e = r.json()["error"]
    assert e["code"] == "preflight" and e["message"] == "Chip 3 is held by xvla-base-p150" and e["detail"]["reason"] == "chip_taken"


def test_a_taken_chip_and_a_taken_port_name_both_holders_and_suggest_no_taken_port(tt, monkeypatch):
    """qa, 19:45Z: `--device-id 0 --port 20000` with both taken named only chip 0's holder and suggested
    `serve … --port 20000` again. Now both holders, each with its stop command, and a suggestion without that port."""
    x = board.Container("tt-model-xvla-base-p150-default", True, [3], {"org.tenstorrent.tt-model": "xvla-base-p150"}, ports=[20000])
    _box(monkeypatch, **_both(XVLA_HOLDS_3, DEMO_ON_0_2), containers=[x], open_ports={20000})
    res = _invoke("serve", "changh95/other-p150", "--device-id", "0", "--port", "20000", "--json")
    out = json.loads(res.stdout)
    pf = out["preflight"]
    assert res.exit_code == 1 and pf["reason"] == "chip_taken" and tt() == []
    assert pf["error"]["cause"] == "Chip 0 is held by vision, port 20000 by xvla-base-p150"
    assert [(h["chip"], h["port"], h["name"], h["stop"]) for h in pf["holders"]] == [
        (0, None, "vision", "tt robotics stop vision"), (3, 20000, "xvla-base-p150", "tt robotics stop xvla-base-p150")]
    assert pf["error"]["actions"] == [
        {"label": "Free chip 0", "kind": "command", "command": "tt robotics stop vision"},
        {"label": "Free chip 3 and port 20000", "kind": "command", "command": "tt robotics stop xvla-base-p150"},
        {"label": "Or let serve pick a free chip and port", "kind": "command", "command": "tt robotics serve changh95/other-p150"}]
    assert "20000" not in pf["error"]["actions"][-1]["command"] and out["error"]["actions"] == pf["error"]["actions"]
    printed = _invoke("serve", "changh95/other-p150", "--device-id", "0", "--port", "20000").stderr
    assert "Free chip 0: tt robotics stop vision" in printed and "Free chip 3 and port 20000: tt robotics stop xvla-base-p150" in printed


def test_one_holder_of_both_the_chip_and_the_port_is_named_once(tt, monkeypatch):
    x = board.Container("tt-model-xvla-base-p150-default", True, [3], {"org.tenstorrent.tt-model": "xvla-base-p150"}, ports=[20000])
    _box(monkeypatch, **XVLA_HOLDS_3, containers=[x], open_ports={20000})
    pf = serving.preflight(RLDX, device_id=3, port=20000)
    assert pf["error"]["cause"] == "Chip 3 and port 20000 are held by xvla-base-p150" and len(pf["holders"]) == 1
    assert pf["error"]["actions"][0] == {"label": "Free chip 3 and port 20000", "kind": "command", "command": "tt robotics stop xvla-base-p150"}
    assert pf["error"]["actions"][-1]["command"] == f"tt robotics serve {RLDX}"
    pf = serving.preflight(RLDX, device_id=3, port=20005)                # a free port is kept in the suggestion
    assert pf["error"]["actions"][-1] == {"label": "Or let serve pick a free chip", "kind": "command",
                                          "command": f"tt robotics serve {RLDX} --port 20005"}


# ---------------------------------------------------------------------------------------- known issues (tacit#6)
def test_a_bundle_that_never_becomes_ready_here_is_said_before_tt_runs(tt, monkeypatch):
    """tacit#6, Nate #3: GR00T N1.6 never finishes loading on a QuietBox 2. Serving it is not refused (it may be fixed
    since), but the line before tt runs says so and names a policy that does become ready; X-VLA gets no such line."""
    monkeypatch.setenv("TT_ROBOTICS_HW", "p300x2")
    _box(monkeypatch)
    gr00t = "changh95/GR00T-N1.6-3B-p150"
    assert serving.preflight(gr00t)["known_issue"] == "stalls while loading and never reports ready"
    assert serving.preflight(XVLA)["known_issue"] is None
    res = _invoke("serve", gr00t, "--dry-run")
    said = " ".join(res.stderr.split())
    assert res.exit_code == 0 and tt() == [["serve", gr00t, "--dry-run"]]
    assert (f"! {gr00t} stalls while loading and never reports ready on this box (p300x2) so far. "
            f"A policy that does: tt-robotics serve {XVLA}") in said
    assert said.index("✓ preflight") < said.index(f"! {gr00t}") < said.index("Running: tt serve")
    assert "never reports ready" not in _invoke("serve", XVLA, "--dry-run").stderr
    monkeypatch.setenv("TT_ROBOTICS_HW", "p150")                          # another board: nothing to say
    assert serving.preflight(gr00t)["known_issue"] is None


@pytest.mark.parametrize("cols", [110, 100, 80])
def test_the_never_ready_line_before_tt_runs_wraps_between_words(tt, monkeypatch, cols):
    """e2e-new-4: GR00T's warning was one line wider than the terminal, broken mid-word at 110 columns ("A poli|cy").
    It wraps like a card's text: no line wider than the terminal, the later lines two spaces in, every word whole, and
    the command it names on one line. (The preflight row above it is a row: rows are never wrapped.)"""
    monkeypatch.setenv("TT_ROBOTICS_HW", "p300x2")
    _box(monkeypatch)
    gr00t = "changh95/GR00T-N1.6-3B-p150"
    res = runner.invoke(app, ["serve", gr00t, "--dry-run"], env={"COLUMNS": str(cols)})
    assert res.exit_code == 0, res.stderr
    lines = res.stderr.splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith(f"! {gr00t} "))
    end = next(i for i, ln in enumerate(lines) if ln.lstrip().startswith("Running: tt serve"))
    assert end - start > 1 and all(ln.startswith("  ") and ln[2] != " " for ln in lines[start + 1:end])
    assert [ln for ln in lines[start:end] if len(ln) > cols] == []
    assert any(ln.strip().endswith(f"tt-robotics serve {XVLA}") for ln in lines[start:end])
    assert " ".join(ln.strip() for ln in lines[start:end]) == (
        f"! {gr00t} stalls while loading and never reports ready on this box (p300x2) so far. "
        f"A policy that does: tt-robotics serve {XVLA}")


def test_the_serve_and_finetune_help_name_a_policy_that_becomes_ready_on_a_quietbox_2():
    """tacit#6: the help's examples were GR00T N1.6 (serve's MODEL and finetune's)."""
    for verb in ("serve", "finetune"):
        res = runner.invoke(app, [verb, "--help"], env={"COLUMNS": "300"})
        assert res.exit_code == 0 and "changh95/xvla-base-p150" in res.stdout and "GR00T" not in res.stdout, verb


# ------------------------------------------------------------------------- what tt serve would refuse anyway (#176)
CATALOG = {XVLA, RLDX, "changh95/GR00T-N1.6-3B-p150", "jashansinghTT/cohost-speech-blackhole", "whisper-large-v3"}
TYPO = "changh95/xvla-base-p15O"                         # a letter O for the zero (Nate #12)


def test_a_mistyped_bundle_is_refused_before_any_tick_with_the_name_it_meant(tt, monkeypatch):
    """Nate #12: `serve changh95/xvla-base-p15O --yes` got "✓ preflight tt serves it on chip 1, port 20001", then the
    unverified-bundle warning and "Invalid username or password" from the Hub, exit 5. Now the name is checked first."""
    monkeypatch.setenv("TT_ROBOTICS_HW", "p300x2")
    _box(monkeypatch, catalog=CATALOG, hub={TYPO: False})
    res = _invoke("serve", TYPO, "--yes")
    said = " ".join(res.stderr.split())
    assert res.exit_code == 1 and tt() == [] and "✓ preflight" not in said
    assert f"No bundle named {TYPO}" in said and "Nothing was started." in said
    assert f"Did you mean {XVLA}?" in said and f"Serve that one: tt robotics serve {XVLA}" in said
    out = json.loads(_invoke("serve", TYPO, "--dry-run", "--json").stdout)
    pf = out["preflight"]
    assert out["ok"] is False and pf["reason"] == "no_such_model" and pf["chips"] is None and tt() == []
    assert pf["error"]["detail"] == ("Not in tt's catalog for this box (p300x2), and the Hugging Face Hub has no repository "
                                     f"by that name. Did you mean {XVLA}?")
    assert pf["error"]["actions"][0] == {"label": "Serve that one", "kind": "command", "command": f"tt robotics serve {XVLA}"}
    assert pf["error"]["actions"][-1]["command"] == "tt robotics list"


def test_a_bundle_tt_s_catalog_does_not_list_but_the_hub_has_still_serves(tt, monkeypatch):
    """Not every bundle is in tt's catalog (a new one, someone's own): when the Hub has it, tt serves it as an unverified
    bundle, as before. A catalog match in another case is the same bundle."""
    mine = "someone/my-policy-p150"
    _box(monkeypatch, catalog=CATALOG, hub={mine: True})
    res = _invoke("serve", mine, "--dry-run")
    assert res.exit_code == 0 and "✓ preflight" in res.stderr and tt() == [["serve", mine, "--dry-run"]]
    assert serving.preflight("changh95/XVLA-base-p150")["ok"]


def test_without_the_hub_a_name_is_refused_only_when_it_is_close_to_one_tt_lists(tt, monkeypatch):
    _box(monkeypatch, catalog=CATALOG, hub={})                           # the Hub did not answer, or --offline
    assert serving.preflight("someone/other-p150")["ok"]                 # cannot tell: tt says what it finds
    pf = serving.preflight(TYPO, offline=True)
    assert pf["reason"] == "no_such_model" and "(--offline)" in pf["error"]["detail"] and XVLA in pf["error"]["detail"]
    _box(monkeypatch, catalog=None, hub={TYPO: False})                    # tt's catalog unreadable: the Hub decides
    pf = serving.preflight(TYPO)
    assert pf["reason"] == "no_such_model" and "Did you mean" not in pf["error"]["detail"]
    _box(monkeypatch, catalog=None, hub={})
    assert serving.preflight(TYPO)["ok"]                                  # neither can tell: not refused


def test_catalog_names_are_left_to_tt_and_a_missing_manifest_is_refused(tt, monkeypatch, tmp_path):
    _box(monkeypatch, catalog=CATALOG, hub={})
    assert serving.preflight("whisper-large-v3x")["ok"]                  # tt refuses an unknown catalog name at once itself
    missing = tmp_path / "nope" / "tt_kernel_manifest.json"
    pf = serving.preflight(str(missing))
    assert pf["reason"] == "no_such_model" and pf["error"]["cause"] == f"No package manifest at {missing}"
    missing.parent.mkdir()
    missing.write_text("{}")
    assert serving.preflight(str(missing))["ok"]


def _serving_xvla(monkeypatch, health="ready", **more):
    row = running.RunningModel(name="xvla-base-p150", model=XVLA, role="policy", group=None, chips=[3],
                               endpoint="http://127.0.0.1:20000", health=health, why="answers" if health == "ready" else
                               "not answering yet (connection refused)", uptime_s=40,
                               container="tt-model-xvla-base-p150-default", stack=None, started_by="tt", bundle=XVLA)
    c = board.Container("tt-model-xvla-base-p150-default", True, [3], {"org.tenstorrent.tt-model": "xvla-base-p150",
                                                                       "org.tenstorrent.tt-model.repo": XVLA,
                                                                       "org.tenstorrent.tt-model.profile": "default"},
                        ports=[20000])
    _box(monkeypatch, held=XVLA_HOLDS_3["held"], rows=[row], containers=[c], open_ports={20000}, **more)
    monkeypatch.setattr(running, "running", lambda probe=True: [row])
    return row


def test_serving_what_already_serves_says_where_and_exits_0(tt, monkeypatch):
    """tt-cli#176, Nate #12: a second `serve changh95/xvla-base-p150` got a green preflight on chip 1, port 20001, then
    tt-model's "already running. Stop it first: tt-model stop …", exit 5. Now: where it serves and how it is, before
    any chip is picked, exit 0, and tt serve is never run."""
    _serving_xvla(monkeypatch)
    res = _invoke("serve", XVLA)
    said = " ".join(res.stderr.split())
    def served():
        return [c for c in tt() if c[:1] == ["serve"]]
    assert res.exit_code == 0 and served() == [] and "✓ preflight" not in said and "error" not in said.lower()
    assert "○ xvla-base-p150 is already serving on chip 3: http://127.0.0.1:20000 (ready)" in said
    assert "Nothing was started: it serves already." in said
    assert "→ What it takes and returns: tt-robotics spec xvla-base-p150" in said
    assert "→ Stop it: tt-robotics stop xvla-base-p150" in said
    dry = _invoke("serve", XVLA, "--dry-run")
    assert dry.exit_code == 0 and "Nothing was started (dry run)." in dry.stderr and served() == []
    out = json.loads(_invoke("serve", XVLA, "--json").stdout)
    assert {k: out[k] for k in ("ok", "already_serving", "name", "chips", "endpoint", "container", "ready")} == {
        "ok": True, "already_serving": True, "name": "xvla-base-p150", "chips": [3], "endpoint": "http://127.0.0.1:20000",
        "container": "tt-model-xvla-base-p150-default", "ready": True}
    assert out["preflight"]["reason"] == "already_serving" and out["preflight"]["port"] == 20000 and served() == []


def test_one_still_starting_says_so(tt, monkeypatch):
    _serving_xvla(monkeypatch, health="starting")
    said = " ".join(_invoke("serve", XVLA).stderr.split())
    assert "already serving on chip 3: http://127.0.0.1:20000 (starting)" in said
    assert "xvla-base-p150: starting, not answering yet (connection refused)" in said


def test_another_profile_or_a_named_instance_is_not_the_one_that_serves(tt, monkeypatch):
    _serving_xvla(monkeypatch)
    pf = serving.preflight(XVLA, profile="fast")                          # another container: the chips decide
    assert pf["reason"] == "no_free_chip" or pf["ok"]
    assert serving.preflight(XVLA, extra=("--name", "second"))["reason"] != "already_serving"
    assert serving.preflight(XVLA, profile="default")["reason"] == "already_serving"


def test_get_serve_preflight_says_it_already_serves(client, monkeypatch):
    _serving_xvla(monkeypatch)
    d = client.get("/api/robotics/serve/preflight", params={"model": XVLA}).json()
    assert d["ok"] is False and d["reason"] == "already_serving" and d["holders"] == []
    assert d["serving"] == {"name": "xvla-base-p150", "model": XVLA, "chips": [3], "endpoint": "http://127.0.0.1:20000",
                            "container": "tt-model-xvla-base-p150-default", "members": []}
    assert d["error"]["cause"] == "xvla-base-p150 is already serving on chip 3"


def test_the_hub_check_reads_the_status_tt_model_would_get(monkeypatch):
    import httpx
    import respx
    monkeypatch.setenv("HF_TOKEN", "hf_test")
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    monkeypatch.delenv("HF_ENDPOINT", raising=False)
    with respx.mock(assert_all_called=False) as hub:
        route = hub.get("https://huggingface.co/api/models/changh95/xvla-base-p150").respond(200, json={})
        hub.get("https://huggingface.co/api/models/changh95/xvla-base-p15O").respond(401)
        hub.get("https://huggingface.co/api/models/gone/x").respond(404)
        hub.get("https://huggingface.co/api/models/slow/x").mock(side_effect=httpx.ConnectTimeout("t"))
        hub.get("https://huggingface.co/api/models/busy/x").respond(503)
        assert serving.on_hub(XVLA) is True and route.calls[0].request.headers["authorization"] == "Bearer hf_test"
        assert serving.on_hub(TYPO) is False and serving.on_hub("gone/x") is False
        assert serving.on_hub("slow/x") is None and serving.on_hub("busy/x") is None
        monkeypatch.setenv("HF_HUB_OFFLINE", "1")
        calls = len(hub.calls)
        assert serving.on_hub(XVLA) is None and len(hub.calls) == calls


def test_the_catalog_ids_come_from_the_kept_copy_and_tt_is_asked_only_for_a_name_it_lacks(tmp_path, monkeypatch):
    log = tmp_path / "argv"
    exe = tmp_path / "tt"
    exe.write_text(f"#!{sys.executable}\nimport json, sys\nopen({str(log)!r}, 'a').write('x\\n')\n"
                   "print(json.dumps({'device': 'p300x2', 'models': [{'name': 'changh95/xvla-base-p150'}, {'name': 'a/b'}]}))\n")
    exe.chmod(0o755)
    monkeypatch.setenv("TT_ROBOTICS_TT", str(exe))
    monkeypatch.setenv("TT_ROBOTICS_HW", "p300x2")
    for f in catalog._cache_dir().glob("tt-model-list-*.json"):
        f.unlink()
    assert catalog.ids(XVLA) == {XVLA, "a/b"} and len(log.read_text().split()) == 1
    assert catalog.ids(XVLA) == {XVLA, "a/b"} and len(log.read_text().split()) == 1     # the kept copy
    assert XVLA in catalog.ids(TYPO) and len(log.read_text().split()) == 1              # the copy is fresh: not asked again
    catalog.invalidate()
    catalog.ids(TYPO)
    assert len(log.read_text().split()) == 2                                            # a name it lacks: asked once now
