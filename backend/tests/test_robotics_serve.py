# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt-robotics serve` (DEVSTACK-676, v3 D6), POST /api/robotics/serve and the command-job runner
`jobs.run_command(argv, kind)` (v3 D11), against a fake `tt` that records what it was asked."""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from tt_robotics import board, config, jobs
from tt_robotics.cli import app
from tt_robotics.robotics import api as robotics_api
from tt_robotics.robotics import catalog, serving

FIXTURE = Path(__file__).parent / "fixtures" / "tt-model-list-p300x2.json"
GR00T = "changh95/GR00T-N1.6-3B-p150"
SPEECH = "jashansinghTT/cohost-speech-blackhole"       # unverified in tt's catalog on this box
runner = CliRunner()


@pytest.fixture()
def tt(tmp_path, monkeypatch):
    """A fake `tt`: `model list` prints the recorded catalog; `serve` records its argv and does what `serve.json`
    says: print `out` on stdout, exit `code`, or `sleep` first (writing its pid)."""
    log = tmp_path / "argv.jsonl"
    exe = tmp_path / "tt"
    exe.write_text(f"""#!{sys.executable}
import json, os, sys, time
open({str(log)!r}, "a").write(json.dumps(sys.argv[1:]) + "\\n")
if sys.argv[1:3] == ["model", "list"]:
    print(open({str(FIXTURE)!r}).read()); sys.exit(0)
how = json.load(open({str(tmp_path / 'serve.json')!r}))
open({str(tmp_path / 'pid')!r}, "w").write(str(os.getpid()))
print("tt serve: booting", file=sys.stderr, flush=True)
time.sleep(how.get("sleep", 0))
if how.get("out") is not None:
    print(json.dumps(how["out"]))
sys.exit(how.get("code", 0))
""")
    exe.chmod(0o755)
    monkeypatch.setenv("TT_ROBOTICS_TT", str(exe))
    monkeypatch.setenv("TT_ROBOTICS_HW", "p300x2")
    (tmp_path / "box.json").write_text(json.dumps({"ids": [0, 1, 2, 3], "held": {}, "open_ports": []}))
    monkeypatch.setenv("TT_ROBOTICS_PREFLIGHT_BOX", str(tmp_path / "box.json"))   # a serve job's CLI: a free box too
    monkeypatch.setattr(serving, "running_container", lambda model, container=None: None)   # never the real docker
    for f in (config.RUN_DIR / "cache").glob("tt-model-list-*.json"):
        f.unlink()

    class T:
        dir = tmp_path

        def serves(self, **how):
            (tmp_path / "serve.json").write_text(json.dumps(how))

        @property
        def calls(self):
            return [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []

        @property
        def serve_calls(self):
            return [c for c in self.calls if c[:1] == ["serve"]]
    t = T()
    t.serves()
    return t


def _invoke(*args, env=None):
    return runner.invoke(app, list(args), env={"COLUMNS": "200", **(env or {})})


# --------------------------------------------------------------------------------------------- argv
def test_serve_argv_is_tt_serve_with_the_same_flags(monkeypatch):
    monkeypatch.setenv("TT_ROBOTICS_TT", "/x/tt")
    monkeypatch.setenv("TT_ROBOTICS_HW", "p300x2")
    assert serving.serve_argv(GR00T, device_id=3, port=21040, profile="default", yes=True, dry_run=True, detach=True,
                              offline=True, json=True, extra=["--no-weights"]) == [
        "/x/tt", "serve", GR00T, "--device-id", "3", "--port", "21040", "--profile", "default", "--yes", "--dry-run",
        "--detach", "--offline", "--json", "--no-weights"]
    assert serving.serve_argv(GR00T) == ["/x/tt", "serve", GR00T]                 # a bundle never probes: no --device
    # a catalog model would make tt run tt-smi to find the device (v3 D17): tell it instead, unless the user did
    assert serving.serve_argv("whisper-large-v3") == ["/x/tt", "serve", "whisper-large-v3", "--device", "p300x2"]
    assert serving.serve_argv("whisper-large-v3", extra=["--device", "p150"]) == ["/x/tt", "serve", "whisper-large-v3",
                                                                                  "--device", "p150"]


def test_the_cli_hands_tt_serve_exactly_what_was_typed(tt):
    """676.5: the same input reaches `tt serve` unchanged, so tt builds the same tt-model invocation."""
    res = _invoke("serve", GR00T, "--device-id", "3", "--yes", "--detach", "--offline", "--no-weights", "--max-batch", "2")
    assert res.exit_code == 0, res.stderr
    assert tt.serve_calls == [["serve", GR00T, "--device-id", "3", "--yes", "--detach", "--offline", "--no-weights",
                               "--max-batch", "2"]]
    assert f"Running: tt serve {GR00T} --device-id 3 --yes --detach --offline --no-weights --max-batch 2" in res.stderr


def test_tt_s_exit_code_is_the_command_s_and_no_next_steps_follow_a_failure(tt):
    tt.serves(code=3)
    res = _invoke("serve", GR00T)
    assert res.exit_code == 3 and "→ " not in res.stderr


def _docker(monkeypatch, *states):
    """What docker shows for the model on each look: None (not running) or a container started at that time."""
    seq = list(states)

    def look(model, container=None):
        at = seq.pop(0) if len(seq) > 1 else seq[0]
        return None if at is None else board.Container(name="tt-model-x", running=True, chips=[3], started_at=at)
    monkeypatch.setattr(serving, "running_container", look)


def test_after_a_serve_come_the_next_steps_for_a_policy(tt, monkeypatch):
    catalog.list_models()                               # the kept copy says what a policy is
    _docker(monkeypatch, None, "2026-12-10T18:40:00Z")
    res = _invoke("serve", GR00T)
    assert res.exit_code == 0, res.stderr
    have = set(__import__("typer").main.get_command(app).commands)
    assert f"→ Its log: " in res.stderr and f"→ Stop it: " in res.stderr
    for verb in ("spec", "check", "bench"):            # the Integrate verbs, when this install has them
        assert (f"tt-robotics {verb} {GR00T}" in res.stderr) == (verb in have), verb
    assert "→ " not in _invoke("serve", GR00T, "--dry-run").stderr


def test_no_next_steps_when_nothing_started(tt, monkeypatch):
    """tt exits 0 when the user declines an unverified bundle ("Nothing was served."): no next steps then, nor when
    the same container was already running before."""
    _docker(monkeypatch, None, None)
    assert "→ " not in _invoke("serve", SPEECH).stderr
    _docker(monkeypatch, "2026-12-10T01:49:17Z", "2026-12-10T01:49:17Z")
    assert "→ " not in _invoke("serve", SPEECH).stderr


def test_under_tt_no_step_names_the_tt_robotics_binary(tt, monkeypatch):
    _docker(monkeypatch, None, "2026-12-10T18:40:00Z")
    res = _invoke("serve", GR00T, env={"TT_ROBOTICS_FRONTEND": "tt"})
    assert res.exit_code == 0 and "Running: tt serve" in res.stderr and "tt-robotics" not in res.stderr


# --------------------------------------------------------------------------------------------- --json
def test_json_is_one_result_built_from_tt_s_ready_payload(tt, monkeypatch):
    tt.serves(out={"model": GR00T, "backend": "tt-model", "endpoint": "http://127.0.0.1:20000/v1",
                   "container": "tt-model-gr00t-n1.6-3b-p150-default", "ready_seconds": 412.0})
    monkeypatch.setattr(serving, "running_container", lambda model, container=None: board.Container(
        name="tt-model-gr00t-n1.6-3b-p150-default", running=True, chips=[3],
        labels={"org.tenstorrent.tt-model": "gr00t-n1.6-3b-p150"}))
    from tt_robotics.robotics import running
    row = running.RunningModel(name="gr00t-n1.6-3b-p150", model=GR00T, role="policy", group=None, chips=[3],
                               endpoint="http://127.0.0.1:20000", health="ready", why="answers", uptime_s=5,
                               container="tt-model-gr00t-n1.6-3b-p150-default", stack=None, started_by="tt")
    monkeypatch.setattr(running, "running", lambda probe=True: [row])
    res = _invoke("serve", GR00T, "--device-id", "3", "--json")
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)
    # the endpoint is status's: a policy server is not OpenAI, so no /v1 (policy's browser serve, lead 20:41Z)
    assert {k: out[k] for k in ("ok", "name", "model", "chips", "endpoint", "container", "ready")} == {
        "ok": True, "name": "gr00t-n1.6-3b-p150", "model": GR00T, "chips": [3], "endpoint": "http://127.0.0.1:20000",
        "container": "tt-model-gr00t-n1.6-3b-p150-default", "ready": True}
    assert out["command"] == f"tt serve {GR00T} --device-id 3" and out["tt"]["ready_seconds"] == 412.0
    assert tt.serve_calls[-1] == ["serve", GR00T, "--device-id", "3"]       # tt without --json: it shows its progress


@pytest.mark.parametrize("flags", [[], ["--json"]], ids=["at a terminal", "--json (a serve job)"])
def test_the_container_a_serve_starts_is_ours_while_tt_still_runs(tt, monkeypatch, tmp_path, flags):
    """Robotics e2e run, 2026-12-17 (e2e-new-5 c, evidence 12): `status --json` in a second shell, while TT-Robotics'
    own serve of X-VLA booted, said "started_by": "tt": the serve recorded its container only once tt returned, so
    for the whole boot status (and stop) took it for a model served with tt serve. The serve records it as soon as
    docker shows it. Here tt boots until it sees the container in the record (at most 5 s), and says whether it did."""
    served, seen = config.RUN_DIR / "served.json", tmp_path / "seen"
    served.unlink(missing_ok=True)
    exe = tmp_path / "tt-booting"
    exe.write_text(f"""#!{sys.executable}
import json, sys, time
if sys.argv[1:3] == ["model", "list"]:                 # the catalog, read after the serve for the next steps
    print(open({str(FIXTURE)!r}).read()); sys.exit(0)
if sys.argv[1:2] != ["serve"]:                         # `model ps` after the serve: not this test's
    sys.exit(1)
for _ in range(100):
    try:
        if "tt-model-xvla-base-p150-default" in json.load(open({str(served)!r})):
            open({str(seen)!r}, "w").write("noted while tt ran")
            break
    except (OSError, ValueError):
        pass
    time.sleep(0.05)
""")
    exe.chmod(0o755)
    monkeypatch.setenv("TT_ROBOTICS_TT", str(exe))
    monkeypatch.setattr(serving, "NOTE_EVERY_S", 0.05)
    looks = []

    def docker(model, container=None):           # nothing before the serve; then the container tt-model started
        looks.append(model)
        return None if len(looks) == 1 else board.Container(name="tt-model-xvla-base-p150-default", running=True,
                                                            chips=[0], started_at="2026-12-17T23:44:40.1Z")
    monkeypatch.setattr(serving, "running_container", docker)
    try:
        res = _invoke("serve", "changh95/xvla-base-p150", *flags)
        assert seen.exists(), res.stderr                                    # recorded during the boot, not after it
        assert ("tt-model-xvla-base-p150-default", "2026-12-17T23:44:40.1Z") in serving.served_here()
    finally:
        served.unlink(missing_ok=True)


def test_a_dry_run_does_not_look_for_a_container_to_record(tt, monkeypatch):
    """A dry run starts nothing: a container docker shows meanwhile is not recorded as this serve's."""
    monkeypatch.setattr(serving, "NOTE_EVERY_S", 0.01)
    monkeypatch.setattr(serving, "running_container", lambda model, container=None: board.Container(
        name="tt-model-x", running=True, chips=[3], started_at="2026-12-17T23:44:40.1Z"))
    (config.RUN_DIR / "served.json").unlink(missing_ok=True)
    tt.serves(sleep=0.2)
    assert _invoke("serve", GR00T, "--dry-run").exit_code == 0
    assert serving.served_here() == set()


def test_json_passes_tt_s_progress_on_as_it_comes(tt, monkeypatch):
    """A serve job's log is this command's stderr: tt's boot progress must be in it, not only the end."""
    monkeypatch.setattr(serving, "running_container", lambda model, container=None: None)
    res = _invoke("serve", GR00T, "--json")
    assert res.exit_code == 0 and "tt serve: booting" in res.stderr
    assert json.loads(res.stdout)["ok"] is True


def test_json_reads_tt_s_error_panel_when_tt_prints_no_json(tt, tmp_path):
    """Without --json tt draws its error as a panel on stderr; that is the card."""
    exe = tmp_path / "tt"
    exe.write_text(f"""#!{sys.executable}
import sys
print("╭─ error [USAGE] ──────────────────────────────────────────╮", file=sys.stderr)
print("│ Refusing to serve unverified bundle {SPEECH} without confirmation. │", file=sys.stderr)
print("│ stdin is not a terminal, so there is no way to ask.      │", file=sys.stderr)
print("│ → Re-run with --yes to serve it anyway.                  │", file=sys.stderr)
print("╰──────────────────────────────────────────────────────────╯", file=sys.stderr)
sys.exit(2)
""")
    res = _invoke("serve", SPEECH, "--json")
    assert res.exit_code == 2
    err = json.loads(res.stdout)["error"]
    assert err["cause"] == f"Refusing to serve unverified bundle {SPEECH} without confirmation."
    assert err["detail"] == "stdin is not a terminal, so there is no way to ask."
    assert err["actions"] == [{"label": "Re-run with --yes to serve it anyway.", "kind": "command"}]


def test_json_turns_tt_s_refusal_into_a_failure_card_with_tt_s_exit_code(tt):
    """676.3 without a terminal: tt refuses an unverified bundle without --yes; that is the card, and the exit code."""
    tt.serves(code=2, out={"error": {"what": f"Refusing to serve unverified bundle {SPEECH} without confirmation.",
                                     "why": "stdin is not a terminal (or --json/--quiet is in effect), so there is no way to ask.",
                                     "next_step": "Re-run with --yes to serve it anyway.", "exit_code": 2}})
    res = _invoke("serve", SPEECH, "--json")
    assert res.exit_code == 2
    err = json.loads(res.stdout)["error"]
    assert err["cause"].startswith("Refusing to serve unverified bundle") and "no way to ask" in err["detail"]
    assert err["actions"] == [{"label": "Re-run with --yes to serve it anyway.", "kind": "command"}]


def test_json_dry_run_is_tt_s_plan(tt):
    tt.serves(out={"backend": "tt-model (bundle)", "command": "tt-model --verbose serve x --detach"})
    out = json.loads(_invoke("serve", GR00T, "--dry-run", "--json").stdout)
    assert out["ok"] and out["dry_run"] and out["plan"]["backend"] == "tt-model (bundle)"


def test_a_model_dry_run_runs_only_tt_serve_dry_run(tt):
    """Lead 21:25Z: `serve MODEL --dry-run` is tt's own plan: one `tt serve … --dry-run`, nothing else runs."""
    tt.serves(out={"backend": "tt-model (bundle)", "command": "tt-model --verbose serve x --detach"})
    for extra in ([], ["--json"]):
        assert _invoke("serve", GR00T, "--device-id", "3", "--dry-run", *extra).exit_code == 0
    assert tt.serve_calls and all("--dry-run" in c for c in tt.serve_calls)
    assert [c for c in tt.calls if c[:1] != ["serve"] and c[:2] != ["model", "list"]] == []


# ------------------------------------------------------------------------------------------ the API
@pytest.fixture()
def api(tt):
    a = FastAPI()
    a.include_router(robotics_api.router)
    return TestClient(a), None


def test_api_refuses_an_unverified_bundle_until_told_yes(api, monkeypatch):
    c, _ = api
    monkeypatch.setattr(serving, "running_container", lambda model, container=None: None)
    r = c.post("/api/robotics/serve", json={"model": SPEECH})
    assert r.status_code == 409 and r.json()["error"]["code"] == "confirm_required"
    d = r.json()["error"]["detail"]
    assert d["next_step"] == f"tt robotics serve {SPEECH} --yes" and len(d["risks"]) == 2


def test_api_refuses_what_already_serves_and_what_list_does_not_show(api, monkeypatch):
    c, _ = api
    monkeypatch.setattr(serving, "running_container", lambda model, container=None: board.Container(
        name="tt-model-gr00t-n1.6-3b-p150-default", running=True, chips=[3]))
    r = c.post("/api/robotics/serve", json={"model": GR00T})
    assert r.status_code == 409 and r.json()["error"]["code"] == "already_running" and r.json()["error"]["detail"]["chips"] == [3]
    r = c.post("/api/robotics/serve", json={"model": "someone/not-a-robot-p150"})
    assert r.status_code == 404 and r.json()["error"]["detail"]["next_step"] == "tt robotics list"
    assert c.post("/api/robotics/serve", json={}).status_code == 400
    assert c.post("/api/robotics/serve", json={"stack": "nope"}).status_code == 404       # stacks: test_robotics_stacks.py


def test_api_starts_the_serve_command_as_a_job(api, monkeypatch):
    c, _ = api
    monkeypatch.setattr(serving, "running_container", lambda model, container=None: None)
    ran = []

    class Job:
        cli = f"tt robotics serve {GR00T} --device-id 3"

        def to_dict(self):
            return {"id": "job_1", "kind": "serve", "cli": self.cli}
    monkeypatch.setattr(jobs, "run_command", lambda argv, kind: ran.append((argv, kind)) or Job())
    r = c.post("/api/robotics/serve", json={"model": GR00T, "device_id": 3})
    assert r.status_code == 200 and r.json()["command"] == f"tt robotics serve {GR00T} --device-id 3"
    assert ran == [(["tt", "robotics", "serve", GR00T, "--device-id", "3", "--json"], "serve")]
    r = c.post("/api/robotics/serve", json={"model": GR00T, "dry_run": True})
    assert r.status_code == 200 and ran[-1] == (["tt", "robotics", "serve", GR00T, "--dry-run", "--json"], "serve")


# ---------------------------------------------------------------------------------- the job runner
async def _done(job, timeout=60.0):
    t0 = time.monotonic()
    while not job.done and time.monotonic() - t0 < timeout:
        await asyncio.sleep(0.05)
    return job.to_dict()


def _db():
    from tt_robotics.db import init_db
    init_db()


async def test_a_command_job_logs_stderr_keeps_the_json_and_shows_the_command_without_json(tt):
    _db()
    job = jobs.run_command(["tt", "robotics", "list", "--json"], "list")
    assert job.cli == "tt robotics list" and job.argv == ["tt", "robotics", "list"]
    snap = await _done(job)
    assert snap["status"] == "done", snap
    assert [m["id"] for m in snap["result"]["models"]][:1] == ["changh95/GR00T-N1.5-3B-p150"]
    lines = [ln["text"] for ln in jobs.read_log(job.id)[0]]
    assert any("tt's model catalog" in ln for ln in lines) and lines[-1] == "Done"


async def test_a_failed_command_fails_the_job_with_the_command_s_own_card(tt):
    _db()
    tt.serves(code=2, out={"error": {"what": f"Refusing to serve unverified bundle {SPEECH} without confirmation.",
                                     "why": "no way to ask", "next_step": "Re-run with --yes to serve it anyway."}})
    snap = await _done(jobs.run_command(["tt", "robotics", "serve", SPEECH, "--json"], "serve"))
    assert snap["status"] == "failed"
    e = snap["error"]
    assert e["cause"] == f"Refusing to serve unverified bundle {SPEECH} without confirmation."
    assert [a["label"] for a in e["actions"]][:1] == ["Re-run with --yes to serve it anyway."]
    assert {a["kind"] for a in e["actions"]} >= {"retry", "log"} and e["actions"][-2]["command"] == f"tt robotics serve {SPEECH}"
    # the command's own --json result is kept, not {} (policy's and data's ask; qa F2: a failed check showed nothing)
    assert snap["result"]["ok"] is False and snap["result"]["error"]["cause"] == e["cause"]
    # the preflight it passed (v3 D39): the chip and port tt-model was going to take
    assert snap["result"]["preflight"]["ok"] is True and snap["result"]["preflight"]["chips"] == [0]


async def test_a_serve_job_refused_by_the_preflight_names_the_freeing_command(tt):
    """v3 D39: a job's card is the command's own; each action carries its command (lead, 19:32Z)."""
    _db()
    (tt.dir / "box.json").write_text(json.dumps({"ids": [0, 1, 2, 3], "held": {
        "3": {"kind": "model", "name": "tt-model-xvla-base-p150-default", "model": "xvla-base-p150"}}}))
    snap = await _done(jobs.run_command(["tt", "robotics", "serve", GR00T, "--device-id", "3", "--json"], "serve"))
    assert snap["status"] == "failed" and snap["error"]["cause"] == "Chip 3 is held by xvla-base-p150"
    assert {"label": "Free chip 3", "kind": "command", "command": "tt robotics stop xvla-base-p150"} in snap["error"]["actions"]
    assert snap["result"]["preflight"]["reason"] == "chip_taken" and tt.serve_calls == []


async def test_cancelling_a_command_job_stops_its_process_group(tt, monkeypatch):
    _db()
    monkeypatch.setattr(jobs, "STOP_GRACE_S", 2.0)
    tt.serves(sleep=60)
    job = jobs.run_command(["tt", "robotics", "serve", GR00T, "--json"], "serve")
    pid_file = tt.dir / "pid"
    t0 = time.monotonic()
    while not pid_file.exists() and time.monotonic() - t0 < 30:
        await asyncio.sleep(0.05)
    pid = int(pid_file.read_text())
    jobs.cancel(job.id)
    snap = await _done(job, timeout=30)
    assert snap["status"] == "cancelled"
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)                                  # the fake `tt serve` under the command is gone too


def test_a_sync_endpoint_starts_a_command_job_on_the_app_s_loop(tt):
    """policy's and train's endpoints are plain `def` (FastAPI runs them in a worker thread) and call
    `jobs.run_command(cmd["argv"], kind)` with the renderer's argv; the job runs on the app's event loop."""
    from tt_robotics import commands
    _db()
    a = FastAPI()

    @a.post("/go")
    def go():
        job = jobs.run_command(commands.render_robotics("list", json=True)["argv"], "list")
        return {"job": job.to_dict()}

    with TestClient(a) as c:
        job_id = c.post("/go").json()["job"]["id"]
        t0 = time.monotonic()
        while jobs.get(job_id)["status"] not in jobs.TERMINAL and time.monotonic() - t0 < 60:
            time.sleep(0.05)
    snap = jobs.get(job_id)
    assert snap["status"] == "done" and snap["cli"] == "tt robotics list" and snap["result"]["models"]


# ------------------------------------------------------------------------------------------- serve, then stop
XVLA = "changh95/xvla-base-p150"


@pytest.fixture()
def box_life(tmp_path, monkeypatch):
    """One fake box for `serve` and then `stop`: a fake `tt` whose `serve` starts a container (docker shows it from
    then on) and then exits with the code the test names, as tt does on Ctrl-C (5) or a readiness timeout; `model ps`
    lists that container while it runs; `model stop` stops it. Docker reads the same container, so `serve`'s record
    and `stop`'s check meet the way they do on a box (no `running_container` stub)."""
    log, started = tmp_path / "argv.jsonl", tmp_path / "started.json"
    exe = tmp_path / "tt"
    exe.write_text(f"""#!{sys.executable}
import json, os, sys
open({str(log)!r}, "a").write(json.dumps(sys.argv[1:]) + "\\n")
a = sys.argv[1:]
c = {{"name": "changh95/xvla-base-p150", "backend": "model-manager", "container": "tt-model-xvla-base-p150-default",
     "port": 20000, "base_url": "http://127.0.0.1:20000/v1", "status": "running", "started_at": "2026-12-17T11:00:00Z"}}
if a[:2] == ["model", "list"]:
    print(open({str(FIXTURE)!r}).read()); sys.exit(0)
if a[:2] == ["model", "ps"]:
    print(json.dumps({{"served": [c] if os.path.exists({str(started)!r}) else [], "probed": False}})); sys.exit(0)
if a[:2] == ["model", "stop"]:
    os.remove({str(started)!r}); print(json.dumps({{"stopped": [a[2]]}}) if "--json" in a else f"Stopped {{a[2]}}"); sys.exit(0)
how = json.load(open({str(tmp_path / 'serve.json')!r}))
if "--dry-run" not in a:
    open({str(started)!r}, "w").write("2026-12-17T11:00:00Z")    # the container keeps running whatever tt exits with
print("tt serve: booting", file=sys.stderr, flush=True)
sys.exit(how.get("code", 0))
""")
    exe.chmod(0o755)
    monkeypatch.setenv("TT_ROBOTICS_TT", str(exe))
    monkeypatch.setenv("TT_ROBOTICS_HW", "p300x2")
    monkeypatch.setenv("HOME", str(tmp_path / "user"))
    (tmp_path / "box.json").write_text(json.dumps({"ids": [0, 1, 2, 3], "held": {}, "open_ports": []}))
    monkeypatch.setenv("TT_ROBOTICS_PREFLIGHT_BOX", str(tmp_path / "box.json"))

    class Docker:
        def containers(self):
            return [board.Container(name="tt-model-xvla-base-p150-default", running=True, chips=[3], ports=[20000],
                                    started_at=started.read_text(), user=f"{os.getuid()}:{os.getgid()}",
                                    labels={"org.tenstorrent.tt-model": "xvla-base-p150",
                                            "org.tenstorrent.tt-model.repo": XVLA})] if started.exists() else []

        def port_open(self, host, port):
            return False
    monkeypatch.setattr(board, "Box", Docker)
    for f in (config.RUN_DIR / "cache").glob("tt-model-list-*.json"):
        f.unlink()
    (config.RUN_DIR / "served.json").unlink(missing_ok=True)

    class L:
        def serves(self, **how):
            (tmp_path / "serve.json").write_text(json.dumps(how))

        @property
        def stops(self):
            return [c for c in (json.loads(x) for x in log.read_text().splitlines()) if c[:2] == ["model", "stop"]]
    yield L()
    (config.RUN_DIR / "served.json").unlink(missing_ok=True)


@pytest.mark.parametrize("code", [0, 5, 7])
@pytest.mark.parametrize("json_out", [False, True])
def test_stop_after_serve_stops_without_asking_whatever_tt_serve_exited_with(box_life, monkeypatch, code, json_out):
    """Nate's QB2 test, finding 19 with finding 8: `serve` started the container, so `stop` stops it without a
    question, also when tt exited non-zero and left it running (Ctrl-C while it boots: 5; never ready in time),
    which is when people stop a model most. The web Serve job (--json) records it the same way."""
    from tt_robotics.cli import run
    box_life.serves(code=code)
    res = _invoke("serve", XVLA, *(["--json"] if json_out else []))
    assert res.exit_code == code, res.stderr
    assert ("→ Stop it:" in res.stderr) == (code == 0 and not json_out)   # next steps follow only a serve that worked
    monkeypatch.setattr(run, "interactive", lambda: True)                   # a terminal: it would ask, if it asked
    res = runner.invoke(app, ["stop", "xvla-base-p150"], input="", env={"COLUMNS": "200"})
    assert res.exit_code == 0, res.stderr
    assert "Stop it anyway?" not in res.stderr and "did not start" not in res.stderr
    assert box_life.stops == [["model", "stop", XVLA]]


def test_a_dry_run_records_nothing(box_life):
    box_life.serves(code=0)
    assert _invoke("serve", XVLA, "--dry-run").exit_code == 0
    assert not (config.RUN_DIR / "served.json").exists()
