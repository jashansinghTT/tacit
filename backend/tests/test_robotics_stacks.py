# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Stacks (DEVSTACK-674 here, 676.2, 677.3): `serve --stack`, `stop --stack`, `status --stack` and GET /stacks against
a fake tt-model whose `deploy up|down` keep a fake docker's containers, and a fake `tt` whose `model ps` reads them.
The fake keeps tt-model's rules: `deploy up` starts every instance in the file and rolls all of them back when one
fails (`--keep-going` keeps the rest); `deploy down` stops the file's instances."""
from __future__ import annotations

import contextlib
import json
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from tt_robotics import board, config, jobs
from tt_robotics.cli import app
from tt_robotics.robotics import api as robotics_api
from tt_robotics.robotics import running, stacks

runner = CliRunner()
XVLA = "changh95/xvla-base-p150"
CATALOG = Path(__file__).parent / "fixtures" / "tt-model-list-p300x2.json"
REAL_CHIP_HOLDERS = stacks._chip_holders          # the fixture fakes it; the telemetry test runs the real one


@pytest.fixture()
def box(tmp_path, monkeypatch):
    state, log = tmp_path / "docker.json", tmp_path / "argv.jsonl"
    state.write_text("[]")
    common = f"""#!{sys.executable}
import json, sys, time, yaml
from pathlib import Path
STATE = Path({str(state)!r})
open({str(log)!r}, "a").write(json.dumps([Path(sys.argv[0]).name, *sys.argv[1:]]) + "\\n")
a = sys.argv[1:]
cs = json.loads(STATE.read_text())
"""
    tm = tmp_path / "tt-model"
    tm.write_text(common + f"""
fails = set(json.loads(Path({str(tmp_path / 'fails.json')!r}).read_text())) if Path({str(tmp_path / 'fails.json')!r}).exists() else set()
if a[:2] == ["deploy", "--help"]:
    sys.exit(0)
dep = yaml.safe_load(open(a[2]))
if "--print" in a:          # tt-model's placement only: starts nothing
    for i in dep["instances"]:
        print(f"  {{i['name']}}  {{i['model']}}  chips {{i['chips']}}  http://127.0.0.1:{{i['port']}}")
    sys.exit(0)
if a[1] == "down":
    names = {{i["name"] for i in dep["instances"]}}
    STATE.write_text(json.dumps([c for c in cs if c["instance"] not in names])); sys.exit(0)
started, failed = [], []
for i in dep["instances"]:
    print(f"  {{i['name']}}  {{i['model']}}  chips {{i['chips']}}  http://127.0.0.1:{{i['port']}}")
    if i["name"] in fails:
        failed.append(i["name"]); print(f"  ✗ {{i['name']}}: exited (1): boot failed"); continue
    m = i["model"]
    name = json.load(open(m))["name"] if m.endswith(".json") else m.split("/")[-1].lower()
    started.append({{"name": f"tt-model-{{name}}-{{i.get('profile') or 'default'}}.{{i['name']}}", "instance": i["name"], "chips": i["chips"],
                    "port": i["port"], "repo": "tacit/cohost-vision" if m.endswith(".json") else m, "label": name,
                    "started_at": f"2026-12-10T19:{{len(cs) + len(started):02d}}:00Z"}})
if failed and "--keep-going" not in a:
    print(f"error: {{dep['deployment']}}: {{', '.join(failed)}} did not come up; stopped the deployment (pass --keep-going to keep the instances that did)")
    sys.exit(1)
STATE.write_text(json.dumps(cs + started))
if failed:
    print(f"error: {{dep['deployment']}}: {{', '.join(failed)}} did not come up and were stopped; kept the rest (--keep-going)"); sys.exit(1)
""")
    tt = tmp_path / "tt"
    tt.write_text(common + f"""
if a[:2] == ["model", "ps"]:
    print(json.dumps({{"served": [{{"name": c["repo"], "container": c["name"], "port": c["port"], "status": "running",
                                  "backend": "model-manager", "uptime_s": 60}} for c in cs]}}))
if a[:2] == ["model", "list"]:   # this box's recorded catalog: X-VLA and gpt-oss verified, the speech co-host not
    print(open({str(CATALOG)!r}).read())
""")
    monkeypatch.setenv("TT_ROBOTICS_HW", "p300x2")
    for f in (config.RUN_DIR / "cache").glob("tt-model-list-*.json"):
        f.unlink()
    for f in (tm, tt):
        f.chmod(0o755)
    monkeypatch.setenv("TT_ROBOTICS_TT_MODEL", str(tm))
    monkeypatch.setenv("TT_ROBOTICS_TT", str(tt))

    class Docker:
        def containers(self):
            return [board.Container(name=c["name"], running=True, chips=c["chips"], started_at=c["started_at"], ports=[c["port"]],
                                    labels={"org.tenstorrent.tt-model.repo": c["repo"], "org.tenstorrent.tt-model": c["label"]})
                    for c in json.loads(state.read_text())]
    monkeypatch.setattr(board, "Box", Docker)
    answers: dict = {}
    monkeypatch.setattr(running, "_get", lambda url: (answers.get(url, "ok"), None))
    monkeypatch.setenv("HOME", str(tmp_path / "user"))                  # other homes' vision builds: never the real ones
    held: dict = {}                                                      # chip -> Holder beyond docker (claims, processes)
    monkeypatch.setattr(stacks, "_chip_holders", lambda: dict(held))
    from tt_robotics.robotics import chips
    monkeypatch.setattr(chips, "LOCKS", tmp_path)                        # the bring-up lock: never the box's
    monkeypatch.setattr(running, "_recipe", lambda: {"groups": []})
    manifest = config.BUILD_DIR / "cohost-vision" / "tt_kernel_manifest.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps({"name": "cohost-vision"}))
    for d in (config.RUN_DIR / "stacks", config.RUN_DIR / "health.json"):
        if d.is_dir():
            for f in d.iterdir():
                f.unlink()
        elif d.exists():
            d.unlink()

    class B:
        manifest_path = manifest

        def hold(self, chip, holder):
            held[chip] = holder

        def fail(self, *names):
            (tmp_path / "fails.json").write_text(json.dumps(list(names)))

        def run(self, name, chips, model, port, label, instance=None):
            cs = json.loads(state.read_text())
            cs.append({"name": name, "instance": instance or name, "chips": chips, "port": port, "repo": model, "label": label,
                       "started_at": "2026-12-10T18:00:00Z"})
            state.write_text(json.dumps(cs))

        def answer(self, url, result):
            answers[url] = result

        @property
        def containers(self):
            return [c["name"] for c in json.loads(state.read_text())]

        @property
        def calls(self):
            return [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []

        @property
        def deploys(self):
            return [c for c in self.calls if c[0] == "tt-model" and c[1:2] == ["deploy"] and c[2] != "--help"]
    yield B()
    manifest.unlink(missing_ok=True)


@contextlib.contextmanager
def held_by_another_process(label: str):
    """The bring-up lock as another process holds it: its own open file and flock (a flock is per open file, so this
    conflicts with the code under test even in this process) and its label, without this process's re-entry count."""
    import fcntl
    from tt_robotics.robotics import chips
    path = chips.LOCKS / "tt-robotics-stack-up.lock"
    with path.open("a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        f.seek(0)
        f.truncate()
        f.write(json.dumps({"pid": 4242, "label": label, "since": "2026-12-10T21:00:00Z"}))
        f.flush()
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _invoke(*args):
    return runner.invoke(app, list(args), env={"COLUMNS": "200"})


def _rendered(path: str) -> list[dict]:
    import yaml
    return yaml.safe_load(Path(path).read_text())["instances"]


# ------------------------------------------------------------------------------------------------ files
def test_the_shipped_stacks_are_tt_model_deployment_files():
    ref, pp = stacks.load("reference"), stacks.load("policy-perception")
    assert [(i.name, i.chips, i.port) for i in ref.instances] == [("vision", [0], 21000), ("speech", [1], 21010), ("llm", [2], 21020)]
    assert [i.model for i in pp.instances] == [stacks.LOCAL_VISION, XVLA]
    assert not any("gpt-oss" in i.model for i in pp.instances)          # no language model hard-coded (CONTRACT 4)
    assert "non-commercial" in Path(ref.path).read_text() and "non-commercial" in Path(pp.path).read_text()


@pytest.mark.parametrize("body,says", [
    ("instances: []", "non-empty `instances:` list"),
    ("instances: [{name: a}]", "needs `name` and `model`"),
    ("instances: [{name: a, model: x/y, optional: true}]", "unknown key(s) optional"),
    ("instances: [{name: a, model: x/y, chips: 3}]", "`chips` is `auto` or a list"),
    ("instances: [{name: a, model: x/y}, {name: a, model: x/z}]", "used twice"),
])
def test_a_file_tt_model_would_refuse_is_refused_first(tmp_path, body, says):
    f = tmp_path / "s.yaml"
    f.write_text(body)
    res = _invoke("serve", "--stack", str(f))
    assert res.exit_code == 2 and says in res.stderr


def test_an_unknown_stack_names_the_shipped_ones():
    res = _invoke("serve", "--stack", "nope")
    assert res.exit_code == 2 and "No stack file nope" in res.stderr
    assert "--stack policy-perception, --stack reference" in res.stderr and str(config.STACKS_DIR) not in res.stderr


def test_model_and_stack_together_is_a_usage_error():
    assert _invoke("serve", XVLA, "--stack", "reference").exit_code == 2
    assert _invoke("serve").exit_code == 2


def test_serve_with_neither_names_the_built_in_stacks_as_typed(tmp_path, monkeypatch):
    """tacit#8: the hint named stacks/reference.yaml and stacks/policy-perception.yaml, paths that exist only in a
    checkout; an installed tool answered "No stack file stacks/reference.yaml". The names it gives are the ones that
    work from any directory."""
    res = _invoke("serve")
    assert res.exit_code == 2 and "Give MODEL or --stack NAME" in res.stderr
    assert "Stacks: --stack policy-perception, --stack reference, or --stack FILE" in res.stderr
    assert "stacks/" not in res.stderr and ".yaml" not in res.stderr
    monkeypatch.chdir(tmp_path)                                         # not the checkout: the names still resolve
    for name in stacks.builtin_names():
        assert stacks.load(name).name == name


# ------------------------------------------------------------------------------------------------- up
def test_serve_stack_starts_every_absent_instance_with_one_deploy_up(box):
    """674.2: exit 0 only when every endpoint answers; the local co-host goes to tt-model as its manifest path."""
    res = _invoke("serve", "--stack", "policy-perception", "--json")
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)
    assert out["ok"] and out["started"] == ["vision", "policy"] and out["reused"] == []
    (up,) = box.deploys
    assert up[1:3] == ["deploy", "up"]
    assert [(i["name"], i["model"]) for i in _rendered(up[3])] == [("vision", str(box.manifest_path)), ("policy", XVLA)]
    assert {m["container"] for m in out["models"]} == {"tt-model-cohost-vision-p150.vision", "tt-model-xvla-base-p150-default.policy"}
    assert all(m["health"] == "ready" for m in out["models"])


def test_what_already_runs_on_its_chips_is_reused_and_only_the_rest_starts(box):
    box.run("tt-model-cohost-vision-p150", [0], "tacit/cohost-vision", 21000, "cohost-vision")     # the reference stack's
    res = _invoke("serve", "--stack", "policy-perception")
    assert res.exit_code == 0, res.stderr
    assert "vision     chip 0  already running (tt-model-cohost-vision-p150), reused" in res.stderr
    assert [i["name"] for i in _rendered(box.deploys[0][3])] == ["policy"]
    assert "every instance answers" in res.stderr and "started: policy; reused: vision" in res.stderr


def test_an_instance_reused_on_another_port_says_so(box):
    """Lead's 20:41Z finding: X-VLA served by hand on 20000 is reused for a stack that says 21030."""
    box.run("tt-model-xvla-base-p150-default", [3], "changh95/xvla-base-p150", 20000, "xvla-base-p150")
    res = _invoke("serve", "--stack", "policy-perception")
    assert res.exit_code == 0, res.stderr
    assert "policy     chip 3  already running (tt-model-xvla-base-p150-default), reused on port 20000, not 21030" in res.stderr
    st = json.loads(_invoke("status", "--stack", "policy-perception", "--json").stdout)
    policy = next(i for i in st["instances"] if i["name"] == "policy")
    assert (policy["state"], policy["port"], policy["why"]) == ("running", 20000, "reused on port 20000, not 21030")


def test_dry_run_only_plans_and_never_runs_deploy_up_without_print(box):
    """Planner's 21:19Z incident: `serve --stack X --dry-run` ran a real `tt-model deploy up`. A dry run plans, asks
    tt-model for the placement (`deploy up --print`) and starts nothing; no record is written."""
    box.run("tt-model-cohost-vision-p150", [0], "tacit/cohost-vision", 21000, "cohost-vision")
    for extra in ([], ["--json"]):
        res = _invoke("serve", "--stack", "policy-perception", "--dry-run", *extra)
        assert res.exit_code == 0, res.stderr
    assert all("--print" in c for c in box.deploys if c[2] == "up") and box.deploys
    assert box.containers == ["tt-model-cohost-vision-p150"]                       # nothing started
    assert not (config.RUN_DIR / "stacks" / "policy-perception.json").exists()     # no record
    out = json.loads(res.stdout)
    assert (out["dry_run"], out["to_start"], out["reused"]) == (True, ["policy"], ["vision"])
    assert out["command"].endswith("serve --stack policy-perception")
    assert any("policy" in ln and "chips [3]" in ln for ln in out["placement"])


def test_a_dry_run_on_a_held_chip_is_refused_like_the_real_run(box):
    box.run("tt-model-gr00t-n1.7-3b-p150-default", [3], "changh95/GR00T-N1.7-3B-p150", 21030, "gr00t-n1.7-3b-p150")
    res = _invoke("serve", "--stack", "policy-perception", "--dry-run", "--json")
    assert res.exit_code == 1 and box.deploys == []
    out = json.loads(res.stdout)
    assert out["dry_run"] is True and out["error"]["consequence"] == "Nothing was started (dry run)."


@pytest.mark.parametrize("flag", [["--port", "9000"], ["--device-id", "1"], ["--profile", "p150"], ["--detach"],
                                  ["--offline"]])
def test_a_one_model_flag_with_stack_is_refused_not_ignored(box, flag):
    res = _invoke("serve", "--stack", "policy-perception", *flag)
    assert res.exit_code == 2 and box.deploys == [] and box.containers == []
    assert "cannot be used with --stack" in res.stderr and "Nothing was started." in res.stderr


def test_a_second_serve_starts_nothing(box):
    assert _invoke("serve", "--stack", "policy-perception").exit_code == 0
    res = _invoke("serve", "--stack", "policy-perception", "--json")
    assert res.exit_code == 0 and json.loads(res.stdout)["started"] == [] and len(box.deploys) == 1


def test_a_chip_held_by_something_else_is_refused_by_name_before_anything_starts(box):
    box.run("tt-model-gr00t-n1.7-3b-p150-default", [3], "changh95/GR00T-N1.7-3B-p150", 21030, "gr00t-n1.7-3b-p150")
    res = _invoke("serve", "--stack", "policy-perception", "--json")
    assert res.exit_code == 1 and box.deploys == []
    err = json.loads(res.stdout)["error"]
    assert err["cause"] == ("policy: chip 3 is held by tt-model-gr00t-n1.7-3b-p150-default (changh95/GR00T-N1.7-3B-p150)")
    assert err["consequence"] == "Nothing was started." and err["detail"] == ""


def test_a_failed_instance_rolls_the_run_back_with_one_card_naming_it(box):
    """674.3: tt-model stops what this run started; what ran before keeps running."""
    box.run("tt-model-cohost-vision-p150", [0], "tacit/cohost-vision", 21000, "cohost-vision")
    box.fail("policy")
    res = _invoke("serve", "--stack", "policy-perception", "--json")
    assert res.exit_code == 1
    out = json.loads(res.stdout)
    assert out["instance"] == "policy" and out["error"]["cause"] == "policy did not come up"
    assert "did not come up; stopped the deployment" in out["error"]["detail"]
    assert out["error"]["consequence"] == "tt-model stopped what this run started; what ran before keeps running."
    assert box.containers == ["tt-model-cohost-vision-p150"]                        # the reused one is still there
    assert stacks.read_record(stacks.load("policy-perception")) == {}


def test_the_card_names_the_instance_that_failed_not_the_ones_rolled_back_with_it(box):
    """Found in the cold cycle (20:51Z): both instances absent, one fails; the rollback stops the other while it
    still boots. The card names the failed one only."""
    box.fail("policy")
    res = _invoke("serve", "--stack", "policy-perception", "--json")
    assert res.exit_code == 1 and box.containers == []
    out = json.loads(res.stdout)
    assert out["instance"] == "policy" and out["error"]["cause"] == "policy did not come up"


def test_keep_going_keeps_what_came_up(box):
    box.fail("policy")
    res = _invoke("serve", "--stack", "policy-perception", "--keep-going", "--json")
    assert res.exit_code == 1
    assert box.deploys[0][-1] == "--keep-going" and box.containers == ["tt-model-cohost-vision-p150.vision"]
    assert json.loads(res.stdout)["error"]["consequence"].startswith("The instances that came up keep running")
    assert list(stacks.read_record(stacks.load("policy-perception"))["started"]) == ["vision"]


def test_up_is_not_done_until_every_endpoint_answers(box):
    box.answer("http://127.0.0.1:21030/health", "refused")
    res = _invoke("serve", "--stack", "policy-perception", "--json")
    assert res.exit_code == 1 and json.loads(res.stdout)["error"]["cause"] == "xvla-base-p150 does not answer"


def test_a_tt_model_without_deploy_is_said(box, tmp_path, monkeypatch):
    old = tmp_path / "old-tt-model"
    old.write_text("#!/bin/sh\nexit 2\n")
    old.chmod(0o755)
    monkeypatch.setenv("TT_ROBOTICS_TT_MODEL", str(old))
    res = _invoke("serve", "--stack", "policy-perception")
    assert res.exit_code == 7 and "has no `deploy`" in res.stderr


# ------------------------------------------------------------------------------------------- status
def test_status_stack_lists_its_instances_as_json(box):
    """674.4: chips, port, endpoint and health of a deployment's instances."""
    box.run("tt-model-cohost-vision-p150", [0], "tacit/cohost-vision", 21000, "cohost-vision")
    out = json.loads(_invoke("status", "--stack", "policy-perception", "--json").stdout)
    assert [(i["name"], i["state"], i["chips"], i["port"]) for i in out["instances"]] == [
        ("vision", "running", [0], 21000), ("policy", "absent", [3], 21030)]
    assert [(m["container"], m["endpoint"], m["health"]) for m in out["models"]] == [
        ("tt-model-cohost-vision-p150", "http://127.0.0.1:21000", "ready")]


# ------------------------------------------------------------------------------------------------ down
def test_stop_stack_stops_what_it_started_and_nothing_else(box):
    """677.3 / 674.5: a model that ran before the stack keeps running."""
    box.run("tt-model-cohost-vision-p150", [0], "tacit/cohost-vision", 21000, "cohost-vision")
    assert _invoke("serve", "--stack", "policy-perception").exit_code == 0
    res = _invoke("stop", "--stack", "policy-perception", "--json")
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)
    assert out["stopped"] == ["policy"] and out["left_running"] == ["vision"]
    assert [i["name"] for i in _rendered(box.deploys[-1][3])] == ["policy"] and box.deploys[-1][2] == "down"
    assert box.containers == ["tt-model-cohost-vision-p150"]
    res = _invoke("stop", "--stack", "policy-perception")
    assert res.exit_code == 0 and "Nothing to stop" in res.stderr and len(box.deploys) == 2


# ------------------------------------------------------------------------------------------------- API
def test_api_lists_the_stacks_and_starts_and_stops_them_as_jobs(box, monkeypatch):
    a = FastAPI()
    a.include_router(robotics_api.router)
    c = TestClient(a)
    box.run("tt-model-cohost-vision-p150", [0], "tacit/cohost-vision", 21000, "cohost-vision")
    got = {s["name"]: s for s in c.get("/api/robotics/stacks").json()["stacks"]}
    assert set(got) == {"reference", "policy-perception"}
    pp = got["policy-perception"]
    # ui's shape (evidence/ui/ia.md): every key it reads is there; instances also say their state and container
    assert {"name", "path", "description", "instances", "state", "commands"} <= set(pp)
    assert all({"name", "model", "chips", "port"} <= set(i) for i in pp["instances"])
    assert pp["state"] == "partial" and [i["state"] for i in pp["instances"]] == ["running", "absent"]
    assert pp["commands"] == {"serve": "tt robotics serve --stack policy-perception",
                              "stop": "tt robotics stop --stack policy-perception",
                              "status": "tt robotics status --stack policy-perception"}
    ran = []

    class Job:
        def __init__(self, argv):
            self.cli = " ".join(a for a in argv if a != "--json")

        def to_dict(self):
            return {"id": "job_1", "cli": self.cli}
    monkeypatch.setattr(jobs, "run_command", lambda argv, kind: ran.append((argv, kind)) or Job(argv))
    assert c.post("/api/robotics/serve", json={"stack": "policy-perception"}).json()["command"] == "tt robotics serve --stack policy-perception"
    assert c.post("/api/robotics/stop", json={"stack": "policy-perception"}).status_code == 200
    assert ran == [(["tt", "robotics", "serve", "--stack", "policy-perception", "--json"], "serve"),
                   (["tt", "robotics", "stop", "--stack", "policy-perception", "--json"], "stop")]
    assert c.post("/api/robotics/serve", json={"stack": "nope"}).status_code == 404


def test_api_dry_run_runs_the_plan_only_command_and_it_starts_nothing(box, monkeypatch):
    """The API's dry run is `serve --stack X --dry-run --json`; run that command as the job would: nothing starts."""
    a = FastAPI()
    a.include_router(robotics_api.router)
    c = TestClient(a)
    ran = []

    class Job:
        def __init__(self, argv):
            self.cli = " ".join(x for x in argv if x != "--json")

        def to_dict(self):
            return {"id": "job_1", "cli": self.cli}
    monkeypatch.setattr(jobs, "run_command", lambda argv, kind: ran.append(argv) or Job(argv))
    r = c.post("/api/robotics/serve", json={"stack": "policy-perception", "dry_run": True})
    assert r.status_code == 200 and r.json()["command"] == "tt robotics serve --stack policy-perception --dry-run"
    res = _invoke(*ran[0][2:])                       # what the job runs, in-process
    assert res.exit_code == 0 and json.loads(res.stdout)["dry_run"] is True
    assert box.deploys and all("--print" in d for d in box.deploys) and box.containers == []
    for field in ({"port": 9000}, {"device_id": 1}, {"profile": "p150"}, {"offline": True}):
        r = c.post("/api/robotics/serve", json={"stack": "policy-perception", **field})
        assert r.status_code == 400 and "cannot be used with a stack" in r.json()["error"]["message"]
    assert len(ran) == 1


# ---------------------------------------------------------------------- refusals (lead 21:25Z, planner's 21:19Z)
def test_a_chip_another_run_has_claimed_is_refused_by_name(box):
    """What docker does not show: train's claim on chips it took (the 21:19Z bring-up ran into one)."""
    from tt_robotics.robotics.chips import Holder
    box.hold(3, Holder(3, "claim", "tt-robotics train cartpole (tr_1)", pid=4242, ours=True))
    res = _invoke("serve", "--stack", "policy-perception", "--json")
    assert res.exit_code == 1 and box.deploys == [] and box.containers == []
    assert json.loads(res.stdout)["error"]["cause"] == ("policy: chip 3 is held by tt-robotics train cartpole (tr_1) "
                                                        "(a TT-Robotics run, pid 4242)")


def test_this_process_s_own_claim_does_not_block_its_own_bring_up(monkeypatch):
    """train --take-chips restores through stacks.up while it holds the chips: its own claim is not a holder."""
    import os
    from tt_robotics.robotics import chips
    mine, other = chips.Holder(0, "claim", "train", pid=os.getpid()), chips.Holder(1, "claim", "train", pid=4242)
    monkeypatch.setattr(chips, "holders", lambda **k: {0: mine, 1: other, 2: None})
    assert stacks._chip_holders() == {1: other}


def test_an_instance_whose_container_name_another_stack_uses_is_refused_naming_both(box, tmp_path):
    """Both shipped files call the co-host `vision`; one on other chips would get the running one's name."""
    box.run("tt-model-cohost-vision-p150.vision", [0], "tacit/cohost-vision", 21000, "cohost-vision", instance="vision")
    f = tmp_path / "moved.yaml"
    f.write_text("deployment: moved\ninstances:\n  - {name: vision, model: tt-robotics/cohost-vision, profile: p150, "
                 "chips: [3], port: 21030}\n")
    res = _invoke("serve", "--stack", str(f), "--json")
    assert res.exit_code == 1 and box.deploys == []
    assert json.loads(res.stdout)["error"]["cause"] == (
        "vision: its container name tt-model-cohost-vision-p150.vision is taken by policy-perception or reference's "
        "vision on chip 0; starting it would replace that one")
    assert box.containers == ["tt-model-cohost-vision-p150.vision"]


def test_one_bring_up_at_a_time(box):
    with held_by_another_process("serve --stack reference"):
        res = _invoke("serve", "--stack", "policy-perception", "--json")
    assert res.exit_code == 1 and box.deploys == []
    cause = json.loads(res.stdout)["error"]["cause"]
    assert cause == "another stack is being brought up: serve --stack reference (pid 4242, since 2026-12-10T21:00:00Z)"
    assert "already running" not in res.stderr and "to start" not in res.stderr        # refused before any plan line
    assert _invoke("serve", "--stack", "policy-perception").exit_code == 0          # free again afterwards


def _fake_driver(tmp_path, monkeypatch, pids_by_chip: dict | None, procs: dict):
    """A fake /dev/tenstorrent, /proc/driver/tenstorrent/N/pids and /proc/PID/{cmdline,cgroup}; no docker container."""
    from tt_robotics.robotics import chips
    dev, kmd, proc = tmp_path / "dev", tmp_path / "kmd", tmp_path / "proc"
    for chip in range(4):
        (dev / str(chip)).parent.mkdir(parents=True, exist_ok=True)
        (dev / str(chip)).touch()
    for chip, pids in (pids_by_chip or {}).items():
        (kmd / str(chip)).mkdir(parents=True, exist_ok=True)
        (kmd / str(chip) / "pids").write_text("".join(f"{p}\n" for p in pids))
    for pid, cmd in procs.items():
        (proc / str(pid)).mkdir(parents=True, exist_ok=True)
        (proc / str(pid) / "cmdline").write_bytes(cmd.replace(" ", "\0").encode() + b"\0")
        (proc / str(pid) / "cgroup").write_text("0::/system.slice/telemetry.service\n")
    monkeypatch.setattr(chips, "DEV", dev)
    monkeypatch.setattr(chips, "KMD", kmd if pids_by_chip is not None else tmp_path / "no-driver-lists")
    monkeypatch.setattr(chips, "PROC", proc)
    monkeypatch.setattr(chips, "_containers", lambda: [])
    monkeypatch.setattr(stacks, "_chip_holders", REAL_CHIP_HOLDERS)


def test_the_telemetry_reader_that_keeps_every_chip_open_is_not_a_holder(box, tmp_path, monkeypatch):
    """Lead 21:31Z: tt_telemetry_server (a root pod) has all four chips open; it must not block a bring-up."""
    _fake_driver(tmp_path, monkeypatch, {c: [111] for c in range(4)}, {111: "/usr/bin/tt_telemetry_server --port 8080"})
    assert stacks._chip_holders() == {}
    res = _invoke("serve", "--stack", "reference", "--dry-run", "--json")
    assert res.exit_code == 0, res.stdout
    assert json.loads(res.stdout)["to_start"] == ["vision", "speech", "llm"]


def test_a_process_with_a_chip_open_blocks_and_a_driver_without_lists_falls_back_to_docker(box, tmp_path, monkeypatch):
    _fake_driver(tmp_path, monkeypatch, {0: [111, 222], 1: [111]}, {111: "/usr/bin/tt_telemetry_server",
                                                                    222: "/usr/bin/python3 tt-lab run --device 0"})
    held = stacks._chip_holders()
    assert list(held) == [0] and held[0].kind == "process" and held[0].pid == 222
    res = _invoke("serve", "--stack", "reference", "--dry-run", "--json")
    assert res.exit_code == 1 and json.loads(res.stdout)["error"]["cause"].startswith(
        "vision: chip 0 is held by /usr/bin/python3 tt-lab run --device 0 (pid 222)")
    _fake_driver(tmp_path / "b", monkeypatch, None, {})                 # no /proc/driver lists: "unknown" is not held
    assert stacks._chip_holders() == {}


def test_the_vision_manifest_is_found_in_another_home_and_the_card_says_where_it_looked(box, tmp_path):
    """qa F9: from a home that did not build vision, `serve --stack reference` said only "not built"."""
    box.manifest_path.unlink()
    res = _invoke("serve", "--stack", "reference", "--dry-run", "--json")
    err = json.loads(res.stdout)["error"]
    assert res.exit_code == 1 and err["cause"] == "vision: the vision co-host is not built on this box"
    assert str(config.BUILD_DIR) in err["detail"] and str(tmp_path / "user" / ".tacit" / "build") in err["detail"]
    assert "demo vision build" in err["detail"] and "the home that built it" in err["detail"]
    other = tmp_path / "user" / ".tacit" / "build" / "cohost-vision" / "tt_kernel_manifest.json"
    other.parent.mkdir(parents=True, exist_ok=True)
    other.write_text(json.dumps({"name": "cohost-vision"}))
    assert stacks.local_manifest(stacks.LOCAL_VISION) == other
    assert _invoke("serve", "--stack", "reference", "--yes").exit_code == 0      # --yes: its speech co-host is unverified
    assert _rendered(box.deploys[-1][3])[0]["model"] == str(other)


def test_the_manifest_that_built_the_running_image_comes_first(box, tmp_path):
    box.manifest_path.unlink()
    paths = {}
    for home, tag in ((".tt-robotics", "tt-model/cohost-vision:new"), (".tacit", "tt-model/cohost-vision:old")):
        p = tmp_path / "user" / home / "build" / "cohost-vision" / "tt_kernel_manifest.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"name": "cohost-vision", "container": {"image": {"tag": tag}}}))
        paths[tag] = p
    assert stacks.vision_manifest("cohost-vision", "tt-model/cohost-vision:old") == paths["tt-model/cohost-vision:old"]
    assert stacks.vision_manifest("cohost-vision", "tt-model/cohost-vision:new") == paths["tt-model/cohost-vision:new"]
    assert stacks.vision_manifest("another-package") is None
    # exact (train's restore): only a build of the image that ran, else None, never another image
    assert stacks.vision_manifest("cohost-vision", "tt-model/cohost-vision:old", exact=True) == paths["tt-model/cohost-vision:old"]
    assert stacks.vision_manifest("cohost-vision", "tt-model/cohost-vision:gone", exact=True) is None
    assert stacks.manifest_image(paths["tt-model/cohost-vision:new"]) == "tt-model/cohost-vision:new"


def test_a_restore_from_another_home_takes_the_latest_build_and_says_so(box, tmp_path):
    """Lead 21:55Z: from a home without the build, ~/.tacit's older build was taken; the latest build any home made
    (`demo vision build` notes it) comes first, and the bring-up says which one it serves."""
    box.manifest_path.unlink()
    old = tmp_path / "user" / ".tacit" / "build" / "cohost-vision" / "tt_kernel_manifest.json"
    new = tmp_path / "demo-home" / "build" / "cohost-vision" / "tt_kernel_manifest.json"
    for p, tag in ((old, "tt-model/cohost-vision:old"), (new, "tt-model/cohost-vision:new")):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"name": "cohost-vision", "container": {"image": {"tag": tag}}}))
    assert stacks.local_manifest(stacks.LOCAL_VISION) == old                 # nothing noted: the other homes
    stacks.note_vision_build(new, "tt-model/cohost-vision:new")
    assert stacks.vision_manifests() == [new, old] and stacks.local_manifest(stacks.LOCAL_VISION) == new
    res = _invoke("serve", "--stack", "reference", "--yes")
    assert res.exit_code == 0, res.stderr
    assert f"vision: this home has no co-host build; using {new} (image tt-model/cohost-vision:new)" in res.stderr
    assert _rendered(box.deploys[-1][3])[0]["model"] == str(new)


def test_a_restore_serves_the_build_of_the_image_that_ran_from_any_home_or_refuses(box, tmp_path):
    """train 22:30Z: from a home without the build, render() served the first build found (~/.tacit's older image)
    even when the restore knew which image had run. With images={instance: image} it serves only that build; and a
    build served from any home is noted by image, so the demo home's is found from elsewhere."""
    box.manifest_path.unlink()
    old = tmp_path / "user" / ".tacit" / "build" / "cohost-vision" / "tt_kernel_manifest.json"
    demo = tmp_path / "demo-home" / "build" / "cohost-vision" / "tt_kernel_manifest.json"
    for p, tag in ((old, "tt-model/cohost-vision:old"), (demo, "tt-model/cohost-vision:ran")):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"name": "cohost-vision", "container": {"image": {"tag": tag}}}))
    st = stacks.load("reference")
    with pytest.raises(stacks.StackError) as e:                              # nobody noted the demo home's build yet
        stacks.up(st, images={"vision": "tt-model/cohost-vision:ran"})
    assert e.value.args[0] == "vision: no build of tt-model/cohost-vision:ran (the image that ran) on this box"
    assert box.deploys == [] and box.containers == []
    stacks.note_vision_build(demo, "tt-model/cohost-vision:ran")             # e.g. served once from the demo home
    stacks.note_vision_build(old, "tt-model/cohost-vision:old")              # then the latest is another build
    assert stacks.vision_manifest(image="tt-model/cohost-vision:ran", exact=True) == demo
    out = stacks.up(st, images={"vision": "tt-model/cohost-vision:ran"})
    assert _rendered(box.deploys[-1][3])[0]["model"] == str(demo) and "vision" in out["started"]
    assert "using " + str(demo) in out["vision_manifest_note"]
    noted = json.loads(stacks.last_vision_build().read_text())
    assert set(noted["builds"]) == {"tt-model/cohost-vision:ran", "tt-model/cohost-vision:old"}
    assert noted["manifest"] == str(demo)                                     # what it served is the latest now
    assert noted["home"] == str(tmp_path / "demo-home")                     # the home that built it, not the caller's


# ----------------------------------------------------------------------------- unverified bundles (Nate #11)
SPEECH = "jashansinghTT/cohost-speech-blackhole"        # unverified in this box's catalog


def _asks(monkeypatch, can: bool = True):
    """A terminal to ask in (CliRunner's stdin is not one)."""
    from tt_robotics.cli import run
    monkeypatch.setattr(run, "_can_ask", lambda: can)


def test_a_stack_with_an_unverified_bundle_is_refused_without_a_terminal_and_names_yes(box):
    """Nate #11: `serve --stack reference` (and `demo up`) served the unverified speech co-host without a word, where a
    single `serve` of it warns and asks. Without a terminal there is no way to ask: refused, as tt refuses, exit 2."""
    res = _invoke("serve", "--stack", "reference")
    said = " ".join(res.stderr.split())
    assert res.exit_code == 2 and box.deploys == [] and box.containers == []
    assert f"◉ speech chip 1 to start: {SPEECH} (unverified)" in said
    assert f"Refusing to serve an unverified bundle without confirmation: speech ({SPEECH})" in said
    assert "Serve it anyway: tt-robotics serve --stack reference --yes" in said and "Nothing was started." in said
    out = json.loads(_invoke("serve", "--stack", "reference", "--json").stdout)
    assert out["ok"] is False and out["unverified"] == ["speech"] and "--json is in effect" in out["error"]["detail"]
    assert box.deploys == []


def test_yes_serves_it_and_says_which_were_not_verified(box):
    res = _invoke("serve", "--stack", "reference", "--yes")
    assert res.exit_code == 0, res.stderr
    assert f"Not verified by Tenstorrent, served as asked (--yes): speech ({SPEECH})" in " ".join(res.stderr.split())
    assert [i["name"] for i in _rendered(box.deploys[0][3])] == ["vision", "speech", "llm"]


def test_in_a_terminal_it_asks_once_for_all_of_them(box, monkeypatch):
    _asks(monkeypatch)
    res = runner.invoke(app, ["serve", "--stack", "reference"], input="n\n", env={"COLUMNS": "200"})
    assert res.exit_code == 0 and box.deploys == [] and "Nothing was served." in res.stderr
    assert "Serve this unverified bundle? [y/N]" in res.stderr and "Untested: Tenstorrent has not run it" in res.stderr
    res = runner.invoke(app, ["serve", "--stack", "reference"], input="y\n", env={"COLUMNS": "200"})
    assert res.exit_code == 0, res.stderr
    assert len(box.deploys) == 1 and res.stderr.count("Serve this unverified bundle?") == 1


def test_only_what_would_start_is_asked_about(box, monkeypatch):
    """The speech co-host that already runs is reused, not served: nothing to ask. A verified stack asks nothing."""
    box.run("tt-model-cohost-speech-blackhole-p150.speech", [1], SPEECH, 21010, "cohost-speech-blackhole", "speech")
    res = _invoke("serve", "--stack", "reference")
    assert res.exit_code == 0, res.stderr
    assert "unverified" not in res.stderr and [i["name"] for i in _rendered(box.deploys[0][3])] == ["vision", "llm"]
    assert _invoke("serve", "--stack", "policy-perception").exit_code == 0     # vision is a local build, X-VLA verified


def test_the_dry_run_marks_them_and_asks_nothing(box, monkeypatch):
    _asks(monkeypatch)
    res = _invoke("serve", "--stack", "reference", "--dry-run")
    assert res.exit_code == 0 and "(unverified)" in res.stderr and "[y/N]" not in res.stderr
    assert "Not verified by Tenstorrent: speech. The real run asks first (--yes skips it)." in res.stderr
    assert json.loads(_invoke("serve", "--stack", "reference", "--dry-run", "--json").stdout)["unverified"] == ["speech"]


def test_when_tt_s_catalog_cannot_be_read_every_bundle_counts_as_unverified(box, monkeypatch):
    """tt fails closed the same way: an unreadable catalog verifies nothing."""
    from tt_robotics.robotics import catalog
    monkeypatch.setattr(catalog, "verified_ids", lambda: None)
    out = json.loads(_invoke("serve", "--stack", "policy-perception", "--json").stdout)
    assert out["ok"] is False and out["unverified"] == ["policy"] and box.deploys == []


def test_the_api_asks_for_a_stack_s_unverified_bundles_like_for_a_model(box, monkeypatch):
    a = FastAPI()
    a.include_router(robotics_api.router)
    c = TestClient(a)
    ran = []

    class Job:
        def __init__(self, argv):
            self.cli = " ".join(x for x in argv if x != "--json")

        def to_dict(self):
            return {"id": "job_1", "cli": self.cli}
    monkeypatch.setattr(jobs, "run_command", lambda argv, kind: ran.append(argv) or Job(argv))
    r = c.post("/api/robotics/serve", json={"stack": "reference"})
    assert r.status_code == 409 and ran == []
    e = r.json()["error"]
    assert e["code"] == "confirm_required" and e["detail"]["members"] == [{"name": "speech", "model": SPEECH}]
    assert e["detail"]["next_step"] == "tt robotics serve --stack reference --yes" and len(e["detail"]["risks"]) == 2
    r = c.post("/api/robotics/serve", json={"stack": "reference", "yes": True})
    assert r.status_code == 200 and ran == [["tt", "robotics", "serve", "--stack", "reference", "--yes", "--json"]]
    assert c.post("/api/robotics/serve", json={"stack": "reference", "dry_run": True}).status_code == 200   # plans only
    listed = {s["name"]: s["unverified"] for s in c.get("/api/robotics/stacks").json()["stacks"]}
    assert listed == {"reference": [{"name": "speech", "model": SPEECH}], "policy-perception": []}


def test_demo_up_asks_before_anything_is_pulled_built_or_served(box, monkeypatch):
    """Nate #11's first case: `tt robotics demo up` served the unverified speech co-host without asking."""
    from tt_robotics import stack as lifecycle
    called = []
    monkeypatch.setattr(lifecycle, "up", lambda recipe, ui, **kw: called.append(kw) or {"url": "http://127.0.0.1:8710"})
    res = _invoke("demo", "up")
    said = " ".join(res.stderr.split())
    assert res.exit_code == 2 and called == [] and box.deploys == []
    assert f"Refusing to serve an unverified bundle without confirmation: speech ({SPEECH})" in said
    assert "Serve it anyway: tt-robotics demo up --yes" in said
    assert "tt-robotics demo up --with-optional --yes" in " ".join(_invoke("demo", "up", "--with-optional").stderr.split())
    res = _invoke("demo", "up", "--json")      # never asked with --json: refused, one document (the e2e 679.3 adds --yes)
    assert res.exit_code == 2 and json.loads(res.stdout)["ok"] is False and called == []
    _asks(monkeypatch)
    res = runner.invoke(app, ["demo", "up"], input="n\n", env={"COLUMNS": "200"})
    assert res.exit_code == 0 and called == [] and "Nothing was served." in res.stderr
    assert _invoke("demo", "up", "--yes").exit_code == 0 and len(called) == 1
    assert _invoke("demo", "up", "--yes", "--json").exit_code == 0 and len(called) == 2
    box.run("tt-model-cohost-speech-blackhole-p150.speech", [1], SPEECH, 21010, "cohost-speech-blackhole", "speech")
    assert _invoke("demo", "up").exit_code == 0 and len(called) == 3           # it runs already: reused, nothing to ask


def test_a_held_chip_is_refused_before_any_question_and_nothing_is_looked_up_for_nothing(box, monkeypatch):
    """A bring-up a held chip refuses would ask for nothing: the refusal comes first. And with nothing to start,
    tt's catalog is not read at all."""
    from tt_robotics.robotics import catalog
    box.run("tt-model-other-p150", [2], "someone/other-p150", 21099, "other-p150")       # holds the llm's chip
    _asks(monkeypatch)
    res = runner.invoke(app, ["serve", "--stack", "reference"], input="y\n", env={"COLUMNS": "200"})
    assert res.exit_code == 1 and "[y/N]" not in res.stderr and "llm: chip 2 is held by tt-model-other-p150" in res.stderr
    monkeypatch.setattr(catalog, "verified_ids", lambda: pytest.fail("tt's catalog was read"))
    assert stacks.unverified(stacks.load("reference"), []) == []
    assert stacks.unverified(stacks.load("reference"), ["vision"]) == []                  # a local build only
