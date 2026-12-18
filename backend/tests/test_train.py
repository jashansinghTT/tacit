# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`train` (DEVSTACK-680): jobs and plans (CONTRACT 6), the tt_rsl_rl install (v3 D9), and runs through the real
driver.py against a fake rsl_rl, including a real SIGINT through the command line (680.4)."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
import typer
from tt_robotics.cli import train as train_cli
from tt_robotics.cli.ui import Failure, Ui
from tt_robotics.robotics import chips, train
from tt_robotics.robotics.train import container, tool
from typer.testing import CliRunner

FAKE = Path(__file__).parent / "fixtures" / "fake_tt_rsl_rl"
ENTRY = ("import typer\nfrom tt_robotics.cli import train\napp = typer.Typer()\n@app.callback()\ndef _main(): pass\n"
         "train.register(app)\napp()\n")


def _app() -> typer.Typer:
    app = typer.Typer()

    @app.callback()
    def _main() -> None:
        pass

    train_cli.register(app)
    return app


WIDE = {"COLUMNS": "300"}
REAL_ARGV = container.argv
REAL_MESH = container.mesh_descriptor
GROOT_ON_0 = {"Id": "d" * 64, "Name": "/tt-model-gr00t-n1.6-3b-p150-default", "State": {"StartedAt": "2026-12-10T18:00:00Z"},
              "Config": {"Labels": {"org.tenstorrent.tt-model": "gr00t-n1.6-3b-p150", "org.tenstorrent.tt-model.devices": "0"}},
              "HostConfig": {"Devices": [{"PathOnHost": "/dev/tenstorrent/0"}]}}


@pytest.fixture(autouse=True)
def fake_box(tmp_path, monkeypatch):
    """These tests never see the real chips: four fake chip nodes, chip 0 given to a model container, 1-3 free; PCI
    addresses 0000:0<n+1>:00.0; `container.argv` runs the driver directly (its real argv is kept for the asserts)."""
    box = tmp_path / "box"
    for n in range(4):
        (box / "dev").mkdir(parents=True, exist_ok=True)
        (box / "dev" / str(n)).write_text("")
        (box / "kmd" / str(n)).mkdir(parents=True)
        (box / "kmd" / str(n) / "pids").write_text("")
    (box / "locks").mkdir()
    monkeypatch.setattr(chips, "DEV", box / "dev")
    monkeypatch.setattr(chips, "KMD", box / "kmd")
    monkeypatch.setattr(chips, "LOCKS", box / "locks")
    held = [GROOT_ON_0]
    monkeypatch.setattr(chips, "_containers", lambda: list(held))
    monkeypatch.setattr(container, "bdf", lambda c: f"0000:0{c + 1}:00.0")
    monkeypatch.setattr(chips, "facts", lambda c: {"card": "p300c", "firmware": "19.17.1.0", "temp_c": 45.0, "power_w": 30.0})
    monkeypatch.setattr(container, "mesh_descriptor", lambda t, cs, card: box / f"p{len(cs)}_mesh_graph_descriptor.textproto")
    calls: list[dict] = []
    real_argv = container.argv

    def fake_argv(run_id, chip_list, t, out, driver, spec_json, **kw):
        calls.append({"run_id": run_id, "chips": chip_list, "real": real_argv(run_id, chip_list, t, out, driver, spec_json,
                                                                              hugepages=box / "no-hugepages")})
        return [str(t.python), "-I", str(driver), spec_json]

    monkeypatch.setattr(container, "argv", fake_argv)
    return {"dir": box, "argv": calls, "containers": held}


@pytest.fixture()
def home(tmp_path, monkeypatch):
    """A scratch TT_ROBOTICS_HOME whose tt_rsl_rl is "installed": its interpreter runs this Python with the fake rsl_rl."""
    from tt_robotics import config

    monkeypatch.setattr(config, "HOME", tmp_path / "home")
    monkeypatch.setattr(config, "DATA", tmp_path / "home" / "data")
    root = tool.tool_dir()
    (root / "venv" / "bin").mkdir(parents=True)
    py = root / "venv" / "bin" / "python"
    py.write_text(f'#!/bin/sh\n[ "$1" = "-I" ] && shift\nPYTHONPATH="{FAKE}" exec "{sys.executable}" "$@"\n')
    py.chmod(0o755)
    comps = {c: {"pins": tool._pins_key(c), "installed_at": "2026-12-10T00:00:00Z", "seconds": 0} for c in tool.COMPONENTS}
    (root / "install.json").write_text(json.dumps({"commit": tool.COMMIT, "components": comps}))
    return tmp_path / "home"


def _cpu_job(**cfg) -> dict:
    return train.job_from_options("cartpole", backend="cpu", **cfg)


# ------------------------------------------------------------------------------------------------ plans and jobs
def test_a_plan_takes_the_tasks_defaults_and_the_jobs_options():
    p = train.plan(_cpu_job())
    assert (p.task.name, p.num_envs, p.num_steps, p.iterations, p.save_every, p.seed) == ("cartpole", 1024, 24, 100, 25, 0)
    p = train.plan(_cpu_job(iterations=7, envs=64, seed=3))
    assert (p.iterations, p.num_envs, p.seed) == (7, 64, 3)
    assert p.components == {"base"} and p.chips == [] and p.mesh is None
    assert "CPU" in p.where() and "upstream" in p.where()
    assert p.out.parent == train.runs_dir() and p.id.startswith("tr_") and p.id.endswith("-cartpole")


def test_the_g1_task_needs_the_sim_component():
    assert train.plan(train.job_from_options("g1-walk", backend="cpu")).components == {"base", "sim", "g1"}


def test_a_plans_job_reads_back_into_the_same_plan():
    p = train.plan(_cpu_job(iterations=5, seed=2))
    job = p.job("/x/model_4.pt")
    assert job == {"kind": "train", "inputs": {"task": "cartpole", "config": {"backend": "cpu", "iterations": 5, "seed": 2}},
                   "target": "local", "outputs": {"checkpoint": "/x/model_4.pt"}}
    q = train.plan(json.loads(json.dumps(job)))
    assert (q.task, q.backend, q.iterations, q.seed) == (p.task, p.backend, p.iterations, p.seed)


@pytest.mark.parametrize("job, code, words", [
    (train.job_from_options("nope"), 2, "No training task named 'nope'"),
    ({"kind": "train", "inputs": {"task": "cartpole", "config": {"lr": 1}}}, 2, "Unknown training option: lr"),
    ({"kind": "train", "inputs": {"task": "cartpole"}, "target": "cluster"}, 7, "run here only"),
    ({"kind": "finetune", "inputs": {"task": "cartpole"}}, 2, "Not a training job"),
    (train.job_from_options("cartpole", backend="gpu"), 2, "Unknown backend"),
    (train.job_from_options("cartpole", backend="cpu", chips="3"), 2, "--chips needs the tt backend"),
    (train.job_from_options("cartpole", backend="cpu", iterations=0), 2, "iterations must be"),
    (train.job_from_options("cartpole", backend="cpu", chips="x"), 2, "Chips are numbers"),
])
def test_a_bad_job_is_refused_with_the_reason(job, code, words):
    with pytest.raises(Failure) as e:
        train.plan(job)
    assert e.value.code == code
    assert words in e.value.cause


def test_an_output_directory_that_is_not_empty_is_refused(tmp_path):
    (tmp_path / "old.pt").write_text("x")
    with pytest.raises(Failure) as e:
        train.plan(_cpu_job(), out=tmp_path)
    assert e.value.code == 2 and "not empty" in e.value.cause
    assert train.plan(_cpu_job(), out=tmp_path / "new").out == tmp_path / "new"


# ----------------------------------------------------------------------------------------------------- the install
def test_installed_components_follow_the_pins(home):
    assert tool.installed() == set(tool.COMPONENTS)
    m = tool.read_manifest()
    m["components"]["tt"]["pins"] = "old"
    tool.Tool(tool.tool_dir()).manifest_path.write_text(json.dumps(m))
    assert tool.installed() == {"base", "sim", "g1"}
    m["commit"] = "0" * 40
    tool.Tool(tool.tool_dir()).manifest_path.write_text(json.dumps(m))
    assert tool.installed() == set()
    assert tool.status()["components"] == {"base": False, "tt": False, "sim": False, "g1": False}


def _record_steps(monkeypatch) -> list[str]:
    calls: list[str] = []
    for name in ("fetch_source", "make_venv", "install_base", "install_ttnn", "install_sfpi", "build_image", "install_sim", "fetch_g1"):
        monkeypatch.setattr(tool._Installer, name, lambda self, n=name: calls.append(n))
    return calls


def test_ensure_installs_only_what_is_missing_and_records_it(tmp_path, monkeypatch):
    from tt_robotics import config

    monkeypatch.setattr(config, "HOME", tmp_path)
    calls = _record_steps(monkeypatch)
    tool.ensure({"base"}, Ui())
    assert calls == ["fetch_source", "make_venv", "install_base"]
    assert tool.installed() == {"base"}
    calls.clear()
    tool.ensure({"base", "tt"}, Ui())
    assert calls == ["install_ttnn", "install_sfpi", "build_image"]
    calls.clear()
    tool.ensure({"tt"}, Ui())
    assert calls == []
    assert set(tool.read_manifest()["components"]) == {"base", "tt"}


def test_a_new_pin_starts_the_install_from_scratch(tmp_path, monkeypatch):
    from tt_robotics import config

    monkeypatch.setattr(config, "HOME", tmp_path)
    t = tool.Tool(tool.tool_dir())
    (t.src / "keep").mkdir(parents=True)
    (t.venv / "bin").mkdir(parents=True)
    t.manifest_path.write_text(json.dumps({"commit": "0" * 40, "components": {"base": {"pins": "x"}}}))
    calls = _record_steps(monkeypatch)
    tool.ensure({"base"}, Ui())
    assert calls == ["fetch_source", "make_venv", "install_base"]
    assert not t.src.exists() and not t.venv.exists()          # the fakes made nothing; the old ones were removed
    assert tool.read_manifest()["commit"] == tool.COMMIT


def test_a_failed_install_step_is_a_card_with_the_evidence_and_the_log(tmp_path, monkeypatch):
    t = tool.Tool(tmp_path)
    inst = tool._Installer(t, Ui())
    with pytest.raises(Failure) as e:
        inst.run([sys.executable, "-c", "import sys; print('resolving'); print('No solution found'); sys.exit(3)"], "install torch")
    f = e.value
    assert f.cause == "Could not install torch" and f.evidence == "No solution found" and f.log_path == str(t.log)
    assert any("train --setup" in a for a in f.actions)
    assert "No solution found" in t.log.read_text()
    with pytest.raises(Failure) as e:
        inst.run(["/nonexistent/uv", "pip"], "install torch")
    assert "is not installed" in e.value.cause


def test_an_sfpi_download_with_the_wrong_sha256_is_deleted_and_refused(tmp_path, monkeypatch):
    runtime = tmp_path / "ttnn" / "runtime"
    runtime.mkdir(parents=True)
    t = tool.Tool(tmp_path / "tool")
    t.root.mkdir()
    monkeypatch.setattr(tool, "downloads_dir", lambda: tmp_path / "downloads")
    monkeypatch.setattr(tool, "_ttnn_runtime", lambda _t: runtime)
    monkeypatch.setattr(tool, "_download", lambda url, dest, what, log: dest.write_bytes(b"not the toolchain"))
    with pytest.raises(Failure) as e:
        tool._Installer(t, Ui()).install_sfpi()
    assert "does not match its sha256" in e.value.cause
    assert not list((tmp_path / "downloads").glob("*.txz")) and not (runtime / "sfpi").exists()


def test_the_wheels_sfpi_version_is_read_from_its_shell_fragment(tmp_path):
    runtime = tmp_path / "ttnn" / "runtime"
    (tmp_path / "ttnn" / "tt_metal").mkdir(parents=True)
    runtime.mkdir()
    (tmp_path / "ttnn" / "tt_metal" / "sfpi-version").write_text("# sfpi\nsfpi_version='7.89.0'\nsfpi_build='1'\n")
    assert tool._wheel_sfpi_version(runtime) == "7.89.0"


# ------------------------------------------------------------------------------------------------------- runs
def test_a_run_follows_the_driver_to_a_checkpoint_and_records_it(home, tmp_path):
    events = []
    p = train.plan(_cpu_job(iterations=6), out=tmp_path / "run")
    rec = train.run(p, Ui(), on_event=events.append)
    assert rec["state"] == "done" and rec["iteration"] == 6
    assert rec["reward"] == 35.0                                      # upstream's Train/mean_reward: the mean of the episode buffer
    assert rec["checkpoint"] == str(tmp_path / "run" / "model_5.pt") and Path(rec["checkpoint"]).exists()
    assert rec["backend"] == "cpu" and rec["chips"] == [] and rec["framework"] == "tt_rsl_rl" and rec["commit"] == tool.short()
    assert rec["job"]["outputs"]["checkpoint"] == rec["checkpoint"]
    assert rec["machine"]["cpus"] == os.cpu_count() and isinstance(rec["machine"]["load_1m_start"], float)
    assert isinstance(rec["machine"]["load_1m_end"], float)
    kinds = [e["event"] for e in events]
    assert kinds[0] == "start" and kinds[-1] == "done" and kinds.count("iteration") == 6
    assert [e["path"] for e in events if e["event"] == "checkpoint"] == [str(tmp_path / "run" / f"model_{i}.pt") for i in (0, 5)]
    assert json.loads((tmp_path / "run" / "run.json").read_text()) == rec
    assert json.loads((tmp_path / "run" / "job.json").read_text())["inputs"]["config"] == {"backend": "cpu", "iterations": 6}
    assert "fake rsl_rl: iteration 5" in (tmp_path / "run" / "train.log").read_text()   # library output goes to the log


def test_runs_lists_records_newest_first_and_a_dead_run_reads_failed(home):
    root = train.runs_dir()
    for rid, state, pid in (("tr_20261210-100000-cartpole", "done", None), ("tr_20261210-110000-cartpole", "running", 999999999)):
        (root / rid).mkdir(parents=True)
        (root / rid / "run.json").write_text(json.dumps({"id": rid, "state": state, "pid": pid}))
    got = train.runs()
    assert [r["id"] for r in got] == ["tr_20261210-110000-cartpole", "tr_20261210-100000-cartpole"]
    assert got[0]["state"] == "failed" and "process is gone" in got[0]["error"]["message"]


def test_a_failing_trainer_is_a_failed_run_with_its_error(home, tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_RSL_RL_FAIL_AT", "2")
    rec = train.run(train.plan(_cpu_job(iterations=6, save_every=1), out=tmp_path / "run"), Ui())
    assert rec["state"] == "failed" and rec["iteration"] == 2
    assert "fake failure at iteration 2" in rec["error"]["message"] and rec["error"]["exit_code"] == 1
    assert rec["error"]["message"].endswith("what went wrong")         # tt-metal's backtrace stays in the log only
    assert rec["checkpoint"].endswith("model_1.pt")                     # the last periodic checkpoint stays


# ------------------------------------------------------------------------------------------- the command line
def _cli(home: Path, *args: str, **env: str) -> subprocess.Popen:
    e = {**os.environ, "TT_ROBOTICS_HOME": str(home), "TT_ROBOTICS_DATA": str(home / "data"), "COLUMNS": "200", **env}
    return subprocess.Popen([sys.executable, "-c", ENTRY, "train", *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                            env=e)


def _wait_for_iteration(run_json: Path, n: int, timeout: float = 30.0) -> dict:
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try:
            rec = json.loads(run_json.read_text())
            if rec.get("iteration", 0) >= n:
                return rec
        except (OSError, ValueError):
            pass
        time.sleep(0.05)
    raise AssertionError(f"{run_json} never reached iteration {n}")


def test_ctrl_c_stops_after_the_iteration_with_a_checkpoint_and_frees_the_trainer(home, tmp_path):
    out = tmp_path / "run"
    proc = _cli(home, "cartpole", "--backend", "cpu", "--iterations", "200", "--out", str(out), "--json", FAKE_RSL_RL_DELAY="0.1")
    rec = _wait_for_iteration(out / "run.json", 3)
    trainer = rec["pid"]
    proc.send_signal(signal.SIGINT)
    stdout, stderr = proc.communicate(timeout=30)
    assert proc.returncode == 130, stderr
    final = json.loads(stdout)
    assert final["state"] == "stopped" and 3 <= final["iteration"] < 200
    assert final["checkpoint"] == str(out / f"model_{final['iteration'] - 1}.pt") and Path(final["checkpoint"]).exists()
    assert json.loads((out / "run.json").read_text())["state"] == "stopped"
    assert "Stopping after this iteration" in stderr and "Stopped cartpole" in stderr
    with pytest.raises(ProcessLookupError):
        os.kill(trainer, 0)                                              # the trainer is gone, nothing holds on


def test_a_second_ctrl_c_stops_at_once_and_keeps_the_last_saved_checkpoint(home, tmp_path):
    out = tmp_path / "run"
    proc = _cli(home, "cartpole", "--backend", "cpu", "--iterations", "200", "--out", str(out), "--json", FAKE_RSL_RL_DELAY="1.0")
    _wait_for_iteration(out / "run.json", 1)
    proc.send_signal(signal.SIGINT)
    time.sleep(0.2)
    proc.send_signal(signal.SIGINT)
    stdout, stderr = proc.communicate(timeout=30)
    assert proc.returncode == 130, stderr
    final = json.loads(stdout)
    assert final["state"] == "interrupted" and final["checkpoint"] == str(out / "model_0.pt")


def test_the_command_line_reports_a_failed_run_with_a_card_and_exit_1(home, tmp_path):
    proc = _cli(home, "cartpole", "--backend", "cpu", "--iterations", "5", "--out", str(tmp_path / "run"), "--json",
                FAKE_RSL_RL_FAIL_AT="1")
    stdout, stderr = proc.communicate(timeout=60)
    assert proc.returncode == 1
    assert json.loads(stdout)["state"] == "failed"
    assert "Training cartpole failed" in stderr and "fake failure at iteration 1" in stderr


def test_list_json_names_every_task_and_what_is_installed(home):
    r = CliRunner().invoke(_app(), ["train", "--list", "--json"])
    assert r.exit_code == 0, r.output
    data = json.loads(r.stdout)
    assert [t["name"] for t in data["tasks"]] == ["cartpole", "pendulum", "tracking12", "g1-walk", "remote"]
    assert data["tool"]["commit"] == tool.COMMIT and data["tool"]["components"]["base"] is True


@pytest.mark.parametrize("args, code, words", [
    ([], 2, "Name a task to train"),
    (["walk"], 2, "No training task named 'walk'"),
    (["cartpole", "--envs", "100"], 2, "--envs must be a multiple of 32"),
    (["cartpole", "--chips", "7"], 2, "No chip 7 on this machine"),
    (["cartpole", "--chips", "0"], 1, "Chip 0 is in use"),
])
def test_usage_errors_are_cards_and_json_errors(home, args, code, words):
    r = CliRunner().invoke(_app(), ["train", *args, "--json"], env={"COLUMNS": "300"})
    assert r.exit_code == code
    assert json.loads(r.stdout)["ok"] is False
    assert words in r.stderr


def test_a_job_file_runs_and_options_override_it(home, tmp_path):
    job = tmp_path / "job.json"
    job.write_text(json.dumps({"kind": "train", "inputs": {"task": "pendulum", "config": {"backend": "cpu", "iterations": 9}},
                               "target": "local"}))
    r = CliRunner().invoke(_app(), ["train", "--job", str(job), "--iterations", "3", "--out", str(tmp_path / "run"), "--json"])
    assert r.exit_code == 0, r.stderr
    rec = json.loads(r.stdout)
    assert (rec["task"], rec["iterations"], rec["state"]) == ("pendulum", 3, "done")
    assert rec["job"]["inputs"]["config"] == {"backend": "cpu", "iterations": 3}
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    r = CliRunner().invoke(_app(), ["train", "--job", str(bad)], env={"COLUMNS": "300"})
    assert r.exit_code == 2 and "is not JSON" in r.stderr


# ------------------------------------------------------------------------------------------------ chip runs (680.3)
def test_a_chip_run_claims_its_chip_and_points_the_guard_at_it(home, tmp_path, fake_box):
    r = CliRunner().invoke(_app(), ["train", "cartpole", "--chips", "3", "--iterations", "4", "--out", str(tmp_path / "run"), "--json"],
                           env=WIDE)
    assert r.exit_code == 0, r.stderr
    rec = json.loads(r.stdout)
    assert (rec["backend"], rec["chips"], rec["mesh"], rec["state"]) == ("tt", [3], "1x1", "done")
    assert "1 Blackhole chip (3" in rec["where"] and rec["container"] == container.name(rec["id"])
    ckpt = json.loads(Path(rec["checkpoint"]).read_text())
    assert ckpt["algorithm"]["class_name"] == "rsl_rl_tt.ppo:TTPPO" and ckpt["algorithm"]["tt_cfg"]["mesh_shape"] == [1, 1]
    # the driver set what tt_rsl_rl's guard checks, from the description of the claimed chip only
    assert ckpt["tt_env"] == {"TT_VISIBLE_DEVICES": "0000:04:00.0", "TT_TRAY_CHIPS": "3", "TT_TRAY_ID": "0", "RSL_RL_TT_LOCK_HELD": "0"}
    tray = (tmp_path / "run" / "tray_env.sh").read_text()
    assert 'TT_TRAY_NODE_BDFS="3=0000:04:00.0"' in tray and 'export TT_MESH_GRAPH_DESC_PATH="' in tray
    real = fake_box["argv"][0]["real"]
    assert [real[i + 1] for i, a in enumerate(real) if a == "--device"] == ["/dev/tenstorrent/3"]
    assert chips.holders()[3] is None                                     # the claim ended with the run


def test_four_chips_of_a_quietbox_2_are_a_2x2_mesh_with_their_physical_groupings(home, tmp_path, fake_box):
    fake_box["containers"].clear()
    r = CliRunner().invoke(_app(), ["train", "cartpole", "--chips", "0,1,2,3", "--iterations", "2", "--out", str(tmp_path / "run"),
                                    "--json"], env=WIDE)
    assert r.exit_code == 0, r.stderr
    rec = json.loads(r.stdout)
    assert rec["mesh"] == "2x2" and rec["where"] == "4 Blackhole chips (0, 1, 2, 3; tt_rsl_rl TTPPO, mesh 2x2)"
    ckpt = json.loads(Path(rec["checkpoint"]).read_text())
    assert ckpt["algorithm"]["tt_cfg"]["mesh_shape"] == [2, 2]
    groupings = tmp_path / "run" / "physical_groupings.textproto"
    assert ckpt["groupings"] == str(groupings)                          # the trainer saw it (the wheel ships none)
    text = groupings.read_text()
    assert 'name: "2x2_Mesh"' in text and "dims: [2, 2]" in text and text.count("ASIC_LOCATION_UNSPECIFIED") == 4
    r = CliRunner().invoke(_app(), ["train", "cartpole", "--chips", "3", "--iterations", "2", "--out", str(tmp_path / "one"),
                                    "--json"], env=WIDE)
    assert json.loads(Path(json.loads(r.stdout)["checkpoint"]).read_text())["groupings"] is None   # one chip: no fabric


def test_without_chips_a_run_takes_the_first_free_chip(home, tmp_path, fake_box):
    r = CliRunner().invoke(_app(), ["train", "cartpole", "--iterations", "2", "--out", str(tmp_path / "run"), "--json"], env=WIDE)
    assert r.exit_code == 0, r.stderr
    assert json.loads(r.stdout)["chips"] == [1] and fake_box["argv"][0]["chips"] == [1]


def test_a_held_chip_is_refused_naming_the_holder_and_nothing_starts(home, tmp_path, fake_box):
    r = CliRunner().invoke(_app(), ["train", "cartpole", "--chips", "0", "--out", str(tmp_path / "run")], env=WIDE)
    assert r.exit_code == 1
    assert "Chip 0 is in use" in r.stderr and "tt-model-gr00t-n1.6-3b-p150-default" in r.stderr and "--backend cpu" in r.stderr
    assert not (tmp_path / "run").exists() and fake_box["argv"] == []
    with chips.claim([2], "tt-robotics train pendulum (tr_x)"):
        r = CliRunner().invoke(_app(), ["train", "cartpole", "--chips", "2", "--out", str(tmp_path / "run")], env=WIDE)
    assert r.exit_code == 1 and "tt-robotics train pendulum (tr_x)" in r.stderr and fake_box["argv"] == []


def test_with_every_chip_held_a_run_names_them_all(home, tmp_path, fake_box):
    for n in (1, 2, 3):
        fake_box["containers"].append({**GROOT_ON_0, "Id": str(n) * 64, "Name": f"/model-{n}",
                                       "HostConfig": {"Devices": [{"PathOnHost": f"/dev/tenstorrent/{n}"}]}, "Config": {"Labels": {}}})
    r = CliRunner().invoke(_app(), ["train", "cartpole"], env=WIDE)
    assert r.exit_code == 1 and "Chips 0, 1, 2, 3 are in use" in r.stderr and "model-3" in r.stderr


def test_a_machine_without_chips_says_so(home, fake_box, monkeypatch):
    monkeypatch.setattr(chips, "DEV", fake_box["dir"] / "nothing")
    r = CliRunner().invoke(_app(), ["train", "cartpole"], env=WIDE)
    assert r.exit_code == 7 and "no Tenstorrent chips" in r.stderr


def test_the_container_sees_only_its_chips_and_writes_only_the_run(tmp_path):
    t = tool.Tool(tmp_path / "tool")
    (t.venv / "bin").mkdir(parents=True)
    py, named = tmp_path / "uv" / "cpython-3.12.14-linux", tmp_path / "uv" / "cpython-3.12-linux"   # uv's layout
    (py / "bin").mkdir(parents=True)
    (py / "bin" / "python3.12").write_text("")
    named.symlink_to(py)
    t.python.symlink_to(named / "bin" / "python3.12")
    (t.venv / "pyvenv.cfg").write_text(f"home = {named / 'bin'}\nversion_info = 3.12.14\n")
    hp = tmp_path / "hugepages-1G"
    hp.mkdir()
    out, driver = tmp_path / "run", tmp_path / "pkg" / "driver.py"
    a = REAL_ARGV("tr_20261210-180000-cartpole", [2, 3], t, out, driver, '{"x": 1}', uid=1002, gid=1003, hugepages=hp)
    assert a[:4] == ["docker", "run", "--rm", "-i"]
    assert [a[i + 1] for i, x in enumerate(a) if x == "--device"] == ["/dev/tenstorrent/2", "/dev/tenstorrent/3"]
    mounts = [a[i + 1] for i, x in enumerate(a) if x == "-v"]
    cache = t.root / "cache" / "chips-2-3"
    assert mounts == [f"{hp}:{hp}", f"{t.venv}:{t.venv}:ro", f"{t.src}:{t.src}:ro", f"{py}:{py}:ro", f"{py}:{named}:ro",
                      f"{driver.parent}:{driver.parent}:ro", f"{out}:{out}:rw", f"{cache}:{cache}:rw"]
    assert a[a.index("--user") + 1] == "1002:1003" and a[a.index("--name") + 1] == "tt-robotics-train-20261210-180000-cartpole"
    assert "--privileged" not in a and not any(m.startswith("/dev/tenstorrent:") for m in mounts)
    assert a[a.index("--network") + 1] == "host"           # the env bridge reaches the host's (or a GPU host's) address
    assert a[-6:] == [container.IMAGE, str(t.python), "-I", "-u", str(driver), '{"x": 1}'] and container.IMAGE == tool.RUN_IMAGE
    assert tool.RUN_DOCKERFILE.startswith(f"FROM {tool.BASE_IMAGE}\n") and "@sha256:" in tool.BASE_IMAGE


def test_the_tray_description_names_only_the_claimed_chips(tmp_path):
    sys.path.insert(0, str(FAKE))
    try:
        from rsl_rl_tt import device as fake_device
    finally:
        sys.path.remove(str(FAKE))
    f = tmp_path / "tray_env.sh"
    f.write_text(container.tray_env([2, 3], {2: "0000:03:00.0", 3: "0000:04:00.0"}))
    env = fake_device.load_expected_env(None, tray_env=f)
    assert env["TT_TRAY_CHIPS"] == "2 3" and env["TT_VISIBLE_DEVICES"] == "0000:03:00.0,0000:04:00.0"
    assert env["TT_ALLOWED_DEV_NODES"] == "/dev/tenstorrent/2 /dev/tenstorrent/3" and env["TT_METAL_VISIBLE_DEVICES"] is None
    assert fake_device.load_expected_env("3", tray_env=f)["TT_VISIBLE_DEVICES"] == "0000:04:00.0"
    with pytest.raises(fake_device.TrayGuardError, match="chip '1' was not claimed"):
        fake_device.load_expected_env("1", tray_env=f)


def test_a_chip_open_that_does_not_return_is_abandoned_with_a_card(home, tmp_path, fake_box, monkeypatch):
    monkeypatch.setattr(train, "OPEN_TIMEOUT_S", 1.0)
    monkeypatch.setattr(container, "name", lambda run_id: None)          # no container here: the fake trainer is killed
    monkeypatch.setenv("FAKE_TT_OPEN_DELAY", "60")
    t0 = time.monotonic()
    r = CliRunner().invoke(_app(), ["train", "cartpole", "--chips", "3", "--out", str(tmp_path / "run"), "--json"], env=WIDE)
    assert time.monotonic() - t0 < 20
    assert r.exit_code == 1
    rec = json.loads(r.stdout)
    assert rec["state"] == "failed" and rec["error"]["type"] == "OpenTimeout" and rec["checkpoint"] is None
    assert "Chip 3 did not open within 1 s" in rec["error"]["message"] and "did not open" in r.stderr
    assert chips.holders()[3] is None                                     # our claim is released; the stuck process was ours


def test_a_stopped_install_command_says_which_signal(tmp_path):
    with pytest.raises(Failure) as e:
        tool._Installer(tool.Tool(tmp_path), Ui()).run(
            [sys.executable, "-c", "import os, signal; os.kill(os.getpid(), signal.SIGTERM)"], "install x")
    assert "was stopped by signal 15" in e.value.detail


def test_the_train_api_lists_tasks_and_runs(home, tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from tt_robotics.robotics.train import api

    app = FastAPI()
    app.include_router(api.router)
    c = TestClient(app)
    tasks = c.get("/api/robotics/train/tasks").json()
    assert [t["name"] for t in tasks["tasks"]] == ["cartpole", "pendulum", "tracking12", "g1-walk", "remote"]
    assert tasks["tasks"][3]["needs"] == ["base", "sim", "g1"]
    assert tasks["tool"]["components"] == {"base": True, "tt": True, "sim": True, "g1": True}
    assert c.get("/api/robotics/train/runs").json() == {"runs": []}
    rec = train.run(train.plan(_cpu_job(iterations=2)), Ui())
    runs = c.get("/api/robotics/train/runs").json()["runs"]
    assert [r["id"] for r in runs] == [rec["id"]] and runs[0]["state"] == "done" and runs[0]["checkpoint"] == rec["checkpoint"]
    assert {"/api/robotics/train/tasks", "/api/robotics/train/runs"} <= set(app.openapi()["paths"])


def test_post_train_checks_first_then_runs_the_command_it_shows(home, fake_box, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from tt_robotics import jobs
    from tt_robotics.robotics.train import api

    app = FastAPI()
    app.include_router(api.router)
    c = TestClient(app)
    monkeypatch.delattr(jobs, "run_command", raising=False)                  # a build without core's runner: 501
    r = c.post("/api/robotics/train", json={"task": "cartpole", "backend": "cpu"})
    assert r.status_code == 501 and r.json()["error"]["detail"]["command"] == "tt robotics train cartpole --backend cpu --json"
    started = []
    monkeypatch.setattr(jobs, "run_command", lambda argv, kind: started.append((argv, kind)) or {"id": "job_1", "cli": argv},
                        raising=False)
    r = c.post("/api/robotics/train", json={"task": "cartpole"})                      # tt: the first free chip, written into the command
    assert r.status_code == 200 and r.json()["job"]["id"] == "job_1"
    assert started[-1] == (["tt", "robotics", "train", "cartpole", "--chips", "1", "--json"], "train")   # not `demo train`
    assert c.post("/api/robotics/train", json={"task": "walk"}).json()["error"]["code"] == "bad_request"
    r = c.post("/api/robotics/train", json={"task": "cartpole", "chips": [0]})
    assert r.status_code == 409 and "tt-model-gr00t" in r.json()["error"]["detail"]["detail"]
    assert len(started) == 1


@pytest.fixture()
def file_server():
    """A local HTTP server for one file that honours Range requests (as GitHub's release downloads do); it records them."""
    import http.server
    import threading

    body = bytes(range(256)) * 400
    seen: list[str | None] = []
    fail = {"n": 0}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            seen.append(self.headers.get("Range"))
            if fail["n"]:
                fail["n"] -= 1
                self.send_response(500)
                self.end_headers()
                return
            start = int(self.headers["Range"].split("=")[1].rstrip("-")) if self.headers.get("Range") else 0
            if start >= len(body):
                self.send_response(416)
                self.end_headers()
                return
            self.send_response(206 if start else 200)
            self.send_header("Content-Length", str(len(body) - start))
            self.end_headers()
            self.wfile.write(body[start:])

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield {"url": f"http://127.0.0.1:{srv.server_port}/sfpi.txz", "body": body, "seen": seen, "fail": fail}
    srv.shutdown()


def test_a_download_continues_where_an_earlier_one_stopped(tmp_path, file_server, monkeypatch):
    monkeypatch.setattr(tool.time, "sleep", lambda s: None)
    dest, log = tmp_path / "sfpi.txz", tmp_path / "install.log"
    (tmp_path / "sfpi.txz.part").write_bytes(file_server["body"][:30000])
    file_server["fail"]["n"] = 1                                            # one server error first: retried
    tool._download(file_server["url"], dest, "download sfpi", log)
    assert dest.read_bytes() == file_server["body"] and not (tmp_path / "sfpi.txz.part").exists()
    assert file_server["seen"] == ["bytes=30000-", "bytes=30000-"] and "attempt 1, from byte 30000" in log.read_text()
    (tmp_path / "again.txz.part").write_bytes(file_server["body"])          # already complete: 416, kept as is
    tool._download(file_server["url"], tmp_path / "again.txz", "download sfpi", log)
    assert (tmp_path / "again.txz").read_bytes() == file_server["body"]


def test_a_download_that_keeps_failing_is_a_card_and_keeps_what_it_has(tmp_path, file_server, monkeypatch):
    monkeypatch.setattr(tool.time, "sleep", lambda s: None)
    (tmp_path / "sfpi.txz.part").write_bytes(file_server["body"][:100])
    file_server["fail"]["n"] = 99
    with pytest.raises(Failure) as e:
        tool._download(file_server["url"], tmp_path / "sfpi.txz", "download sfpi", tmp_path / "install.log", attempts=3)
    assert e.value.cause == "Could not download sfpi" and "continues where it stopped" in e.value.actions[0]
    assert (tmp_path / "sfpi.txz.part").stat().st_size == 100 and len(file_server["seen"]) == 3


def test_the_sfpi_version_comes_from_its_compiler(tmp_path):
    gcc = tmp_path / "sfpi" / "compiler" / "bin" / "riscv-tt-elf-gcc"
    gcc.parent.mkdir(parents=True)
    gcc.write_text("#!/bin/sh\necho 'riscv-tt-elf-gcc (tenstorrent/sfpi:7.89.0[1102]) 15.1.0'\n")
    gcc.chmod(0o755)
    assert tool._sfpi_version(tmp_path / "sfpi") == "7.89.0"
    assert tool._sfpi_version(tmp_path / "none") is None


def test_train_env_trains_an_environment_served_over_the_bridge(home, tmp_path):
    r = CliRunner().invoke(_app(), ["train", "--env", "tcp://127.0.0.1:21050", "--backend", "cpu", "--iterations", "3",
                                    "--out", str(tmp_path / "run"), "--json"], env=WIDE)
    assert r.exit_code == 0, r.stderr
    rec = json.loads(r.stdout)
    assert (rec["task"], rec["state"], rec["iteration"]) == ("remote", "done", 3)
    assert rec["job"]["inputs"] == {"task": "remote", "config": {"backend": "cpu", "iterations": 3, "env": "tcp://127.0.0.1:21050"}}
    assert "the environment at tcp://127.0.0.1:21050" in r.stderr
    r = CliRunner().invoke(_app(), ["train", "--env", "tcp://127.0.0.1:21050/nocfg", "--backend", "cpu", "--iterations", "3",
                                    "--out", str(tmp_path / "run2"), "--json"], env=WIDE)
    assert r.exit_code == 1 and "sent no rsl_rl 5.x training configuration" in json.loads(r.stdout)["error"]["message"]


@pytest.mark.parametrize("args, words", [
    (["remote", "--backend", "cpu"], "needs the environment's address"),
    (["cartpole", "--env", "tcp://h:1", "--backend", "cpu"], "--env is for the remote task"),
    (["--env", "gpu-host:5555", "--backend", "cpu"], "Not a bridge address"),
])
def test_the_remote_task_needs_a_bridge_address_and_only_it_takes_one(home, args, words):
    r = CliRunner().invoke(_app(), ["train", *args], env=WIDE)
    assert r.exit_code == 2 and words in r.stderr


def test_the_sfpi_toolchain_is_unpacked_whole_into_the_ttnn_runtime(tmp_path, monkeypatch):
    import hashlib
    import tarfile

    src = tmp_path / "src" / "sfpi" / "compiler" / "bin"
    src.mkdir(parents=True)
    (src / "riscv-tt-elf-gcc").write_text("#!/bin/sh\necho 'riscv-tt-elf-gcc (tenstorrent/sfpi:7.89.0[1102]) 15.1.0'\n")
    (src / "riscv-tt-elf-gcc").chmod(0o755)
    t = tool.Tool(tmp_path / "tool")
    t.root.mkdir()
    monkeypatch.setattr(tool, "downloads_dir", lambda: tmp_path / "downloads")
    (tmp_path / "downloads").mkdir()
    archive = tmp_path / "downloads" / f"sfpi_{tool.SFPI_VERSION}_x86_64_debian.txz"
    with tarfile.open(archive, "w:xz") as tar:
        tar.add(tmp_path / "src" / "sfpi", arcname="sfpi")
    runtime = tmp_path / "ttnn" / "runtime"
    (runtime / "sfpi" / "old").mkdir(parents=True)                       # an older toolchain is replaced
    monkeypatch.setattr(tool, "_ttnn_runtime", lambda _t: runtime)
    monkeypatch.setattr(tool, "SFPI_SHA256", hashlib.sha256(archive.read_bytes()).hexdigest())
    tool._Installer(t, Ui()).install_sfpi()
    assert tool._sfpi_version(runtime / "sfpi") == "7.89.0" and not (runtime / "sfpi" / "old").exists()
    assert archive.exists() and not (runtime / ".sfpi-unpacking").exists()      # kept for the next home: no second download


def test_the_app_serves_the_train_sim_and_chips_endpoints():
    from tt_robotics.app import app

    paths = app.openapi()["paths"]
    assert {"/api/robotics/chips", "/api/robotics/train", "/api/robotics/train/tasks", "/api/robotics/train/runs",
            "/api/robotics/sim"} <= set(paths)
    assert "post" in paths["/api/robotics/train"] and "post" in paths["/api/robotics/sim"]


def test_the_mesh_descriptor_matches_the_board_and_the_chip_count(tmp_path):
    t = tool.Tool(tmp_path / "tool")
    d = t.venv / "lib" / "python3.12" / "site-packages" / "ttnn" / "tt_metal" / "fabric" / "mesh_graph_descriptors"
    d.mkdir(parents=True)
    for name in ("p150", "p300", "p300_x2", "p150_x2"):
        (d / f"{name}_mesh_graph_descriptor.textproto").write_text("")
    assert REAL_MESH(t, [3], "p300c").name == "p150_mesh_graph_descriptor.textproto"      # one chip of a p300c card
    assert REAL_MESH(t, [2, 3], "p300c").name == "p300_mesh_graph_descriptor.textproto"
    assert REAL_MESH(t, [0, 1, 2, 3], "p300c").name == "p300_x2_mesh_graph_descriptor.textproto"
    assert REAL_MESH(t, [0, 1], "p150a").name == "p150_x2_mesh_graph_descriptor.textproto"
    assert REAL_MESH(t, [0, 1, 2], "p300c") is None and REAL_MESH(t, [0], "n300") is None
    env = container.tray_env([3], {3: "0000:04:00.0"}, d / "p150_mesh_graph_descriptor.textproto")
    assert env.rstrip().endswith(f'export TT_MESH_GRAPH_DESC_PATH="{d}/p150_mesh_graph_descriptor.textproto"')
    assert container.tray_env([3], {3: "0000:04:00.0"}).rstrip().endswith("unset TT_MESH_GRAPH_DESC_PATH")


def test_a_chip_count_without_a_mesh_is_refused(home, tmp_path, fake_box, monkeypatch):
    monkeypatch.setattr(container, "mesh_descriptor", lambda t, cs, card: None)
    r = CliRunner().invoke(_app(), ["train", "cartpole", "--chips", "1,2,3", "--envs", "1056", "--out", str(tmp_path / "run")],
                           env=WIDE)
    assert r.exit_code == 2 and "No mesh for 3 chips of a p300c board" in r.stderr and fake_box["argv"] == []


def test_a_runs_metrics_are_its_curve_from_iteration_1(home):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from tt_robotics.robotics.train import api

    d = train.runs_dir() / "tr_20261210-180000-cartpole"
    d.mkdir(parents=True)
    (d / "run.json").write_text("{}")
    (d / "metrics.csv").write_text("iteration,wall_s,Loss/value,Train/mean_reward,Train/mean_episode_length\n"
                                   "0,0.5,1.0,,\n1,0.8,0.9,22.5,22.5\n2,1.1,0.8,30.0,30.0\n")
    app = FastAPI()
    app.include_router(api.router)
    c = TestClient(app)
    assert c.get("/api/robotics/train/runs/tr_20261210-180000-cartpole/metrics").json() == {"rows": [
        {"iteration": 2, "wall_s": 0.8, "reward": 22.5, "episode_length": 22.5},
        {"iteration": 3, "wall_s": 1.1, "reward": 30.0, "episode_length": 30.0}]}       # no reward yet in iteration 1
    assert c.get("/api/robotics/train/runs/tr_nope/metrics").status_code == 404
    assert c.get("/api/robotics/train/runs/..%2Fetc/metrics").status_code == 404
    (d / "metrics.csv").unlink()
    assert c.get("/api/robotics/train/runs/tr_20261210-180000-cartpole/metrics").json() == {"rows": []}


# ------------------------------------------------------------------------------------------- --take-chips (680.3, 680.4)
SPEECH = {"name": "jashansinghTT/cohost-speech-blackhole", "container": "tt-model-cohost-speech-blackhole-p150", "chips": [1],
          "port": 21010, "profile": "p150"}                       # the reference stack's speech instance (stacks/reference.yaml)
XVLA = {"name": "changh95/xvla-base-p150", "container": "tt-model-xvla-base-p150-default", "chips": [2], "port": 20000,
        "profile": "default"}                                     # served alone with `tt serve`


@pytest.fixture()
def served(tmp_path, monkeypatch, fake_box):
    """Two models served through a fake tt on chips 1 and 2 (chip 0: a model container tt does not list; chip 3 free).
    `tt model ps|stop`, `tt serve` and `tt-model deploy up` keep one fake docker, which the chips' holders and the
    board read; `refuse` holds what the fake refuses (a model's name for `model stop`, or `serve`); every call is logged."""
    from tt_robotics import board
    from tt_robotics.robotics import running

    state, log, refuse = tmp_path / "docker.json", tmp_path / "tt-calls.jsonl", tmp_path / "refuse"
    state.write_text(json.dumps([SPEECH, XVLA]))
    head = f"""#!{sys.executable}
import json, sys
from pathlib import Path
S, R = Path({str(state)!r}), Path({str(refuse)!r})
open({str(log)!r}, "a").write(json.dumps([Path(sys.argv[0]).name, *sys.argv[1:]]) + "\\n")
a, cs = sys.argv[1:], json.loads(S.read_text())
no = R.read_text() if R.exists() else ""
def add(name, chips, port, profile):
    S.write_text(json.dumps(cs + [{{"name": name, "container": f"tt-model-{{name.split('/')[-1]}}-{{profile}}", "chips": chips,
                                   "port": port, "profile": profile}}]))
"""
    tt = tmp_path / "tt"
    tt.write_text(head + """
if a[:2] == ["model", "ps"]:
    print(json.dumps({"served": [{"name": c["name"], "container": c["container"], "port": c["port"], "profile": c["profile"],
                                  "devices": c["chips"], "status": "running", "backend": "model-manager"} for c in cs]}))
elif a[:2] == ["model", "stop"]:
    if no == a[2]:
        print("Refused: this model was started by another user's session"); sys.exit(3)
    S.write_text(json.dumps([c for c in cs if c["name"] != a[2]]))
elif a[0] == "serve":
    if no == "serve":
        print("✗ device  chip 2 is busy"); sys.exit(1)
    o = {k: v for k, v in zip(a, a[1:]) if k.startswith("--")}
    add(a[1], [int(x) for x in o["--device-id"].split(",")], int(o["--port"]), o["--profile"])
    if no == "serve-late":     # the container started, but tt gave up waiting for it to be ready
        print("✗ changh95/xvla-base-p150 stopped before the server was ready"); sys.exit(5)
""")
    tm = tmp_path / "tt-model"
    tm.write_text(head + """
import yaml
if a[:2] == ["deploy", "--help"]:
    sys.exit(0)
for i in yaml.safe_load(open(a[2]))["instances"]:
    add(i["model"], i["chips"], i["port"], i["profile"]); cs = json.loads(S.read_text())
""")
    for f in (tt, tm):
        f.chmod(0o755)
    monkeypatch.setenv("TT_ROBOTICS_TT", str(tt))
    monkeypatch.setenv("TT_ROBOTICS_TT_MODEL", str(tm))

    def docker() -> list[dict]:
        return [{"Id": c["container"].ljust(64, "0"), "Name": "/" + c["container"], "State": {"StartedAt": "2026-12-10T19:00:00Z"},
                 "Config": {"Image": c.get("image", ""),
                            "Labels": {"org.tenstorrent.tt-model": c["name"].split("/")[-1], "org.tenstorrent.tt-model.repo": c["name"],
                                       "org.tenstorrent.tt-model.devices": ",".join(map(str, c["chips"]))}},
                 "HostConfig": {"Devices": [{"PathOnHost": f"/dev/tenstorrent/{n}"} for n in c["chips"]]}}
                for c in json.loads(state.read_text())]

    monkeypatch.setattr(chips, "_containers", lambda: fake_box["containers"] + docker())

    class Box:
        def containers(self):
            return [board.Container(name=c["Name"][1:], running=True, chips=chips._container_chips(c), labels=c["Config"]["Labels"],
                                    started_at=c["State"]["StartedAt"], image=c["Config"].get("Image", "")) for c in docker()]

    monkeypatch.setattr(board, "Box", Box)
    monkeypatch.setattr(running, "_recipe", lambda: {"groups": []})

    class S:
        def models(self):
            return {c["container"]: (c["chips"], c["port"], c["profile"]) for c in json.loads(state.read_text())}

        def calls(self, tool="tt"):
            return [c[1:] for c in map(json.loads, log.read_text().splitlines()) if c[0] == tool] if log.exists() else []

        def refuse(self, what):
            refuse.write_text(what)

        def allow(self):
            refuse.unlink(missing_ok=True)
    yield S()
    from tt_robotics import config
    (config.RUN_DIR / "served.json").unlink(missing_ok=True)     # what a restore recorded as served by TT-Robotics


def _take(tmp_path, *more, chips_="1,2"):
    return CliRunner().invoke(_app(), ["train", "cartpole", "--chips", chips_, "--take-chips", "--iterations", "2",
                                       "--out", str(tmp_path / "run"), *more], env=WIDE)


def test_take_chips_stops_the_models_trains_then_serves_exactly_them_again(home, tmp_path, fake_box, served, monkeypatch):
    before = served.models()
    seen = []
    record = train._record

    def at_start(plan, **over):                # what holds the chips when the trainer starts
        if over.get("started_at"):
            seen.append({c: h and h.name for c, h in chips.holders(include_claims=False).items()})
        return record(plan, **over)

    monkeypatch.setattr(train, "_record", at_start)
    r = _take(tmp_path, "--json")
    assert r.exit_code == 0, r.stderr
    rec = json.loads(r.stdout)
    assert rec["state"] == "done" and rec["chips"] == [1, 2] and seen[0][1] is None and seen[0][2] is None
    assert [m["state"] for m in rec["taken"]] == ["restored", "restored"]
    assert served.models() == before                                     # same model, profile, chips, port
    stops = [c for c in served.calls() if c[:2] == ["model", "stop"]]
    assert stops == [["model", "stop", SPEECH["name"]], ["model", "stop", XVLA["name"]]]
    assert ["serve", XVLA["name"], "--device-id", "2", "--port", "20000", "--profile", "default", "--yes"] in served.calls()
    deploy = served.calls("tt-model")[-1]                                # speech: its stack's deploy up, that instance alone
    assert deploy[:2] == ["deploy", "up"] and deploy[-1] == "--keep-going"
    assert "Stopped jashansinghTT/cohost-speech-blackhole" in r.stderr and "Served speech again" in r.stderr
    taken = json.loads((train.runs_dir() / "take-chips" / f"{rec['id']}.json").read_text())
    assert taken["state"] == "restored" and taken["models"][0]["stack"].endswith("reference.yaml")
    assert chips.holders()[1].name == SPEECH["container"]                # the claim ended, the model holds its chip again
    from tt_robotics.robotics import serving                              # X-VLA came back by TT-Robotics' own tt serve
    assert XVLA["container"] in {c for c, _ in serving.served_here()}


def test_take_chips_needs_the_chips_named_and_only_takes_what_tt_serves(home, tmp_path, fake_box, served):
    r = CliRunner().invoke(_app(), ["train", "cartpole", "--take-chips"], env=WIDE)
    assert r.exit_code == 2 and "--take-chips needs the chips named" in r.stderr
    r = CliRunner().invoke(_app(), ["train", "cartpole", "--chips", "2"], env=WIDE)        # held by a model: the card says how
    assert r.exit_code == 1 and "--chips 2 --take-chips" in r.stderr
    r = _take(tmp_path, chips_="0,1")                                    # chip 0: a model container tt does not list
    assert r.exit_code == 1 and "tt-model-gr00t-n1.6-3b-p150-default holds a chip this run needs" in r.stderr
    assert not [c for c in served.calls() if c[:2] == ["model", "stop"]] and not (tmp_path / "run" / "run.json").exists()


def test_take_chips_never_takes_another_person_s_model(home, tmp_path, fake_box, served, monkeypatch):
    """Nate's QB2 test, finding 19: --take-chips stopped whatever served on the named chips. A model whose container
    runs as another user is refused by name before anything stops."""
    import pwd

    from tt_robotics import board
    other = next((u for u in pwd.getpwall() if u.pw_uid not in (0, os.getuid())), None)
    if other is None:
        pytest.skip("this machine has no other user")
    real = board.Box

    class Theirs(real):
        def containers(self):
            return [board.Container(**{**c.__dict__, "user": f"{other.pw_uid}:{other.pw_uid}"}) for c in real().containers()]

    monkeypatch.setattr(board, "Box", Theirs)
    r = _take(tmp_path)
    assert r.exit_code == 1 and f"is {other.pw_name}'s" in r.stderr and f"Ask {other.pw_name} to free chip" in r.stderr
    assert not [c for c in served.calls() if c[:2] == ["model", "stop"]] and not (tmp_path / "run" / "run.json").exists()


def test_a_refused_stop_is_a_card_and_what_was_stopped_is_served_again(home, tmp_path, fake_box, served):
    before = served.models()
    served.refuse(XVLA["name"])
    r = _take(tmp_path)
    assert r.exit_code == 1 and "tt did not stop changh95/xvla-base-p150" in r.stderr and "another user's session" in r.stderr
    assert "Served speech again" in r.stderr and served.models() == before
    assert not (tmp_path / "run" / "run.json").exists()                  # the trainer never started


def test_after_a_failed_run_the_models_are_served_again(home, tmp_path, fake_box, served, monkeypatch):
    monkeypatch.setenv("FAKE_RSL_RL_FAIL_AT", "1")
    before = served.models()
    r = _take(tmp_path, "--json")
    rec = json.loads(r.stdout)
    assert r.exit_code == 1 and rec["state"] == "failed" and [m["state"] for m in rec["taken"]] == ["restored", "restored"]
    assert served.models() == before


def test_after_a_ctrl_c_the_models_are_served_again(home, tmp_path, fake_box, served, monkeypatch):
    monkeypatch.setenv("FAKE_RSL_RL_DELAY", "0.3")
    before = served.models()
    p = train.plan(train.job_from_options("cartpole", chips="1,2", take_chips=True, iterations=50), out=tmp_path / "run")

    def ctrl_c(ev):
        if ev.get("event") == "iteration" and ev["iteration"] == 1:
            os.kill(os.getpid(), signal.SIGINT)

    rec = train.run(p, Ui(), on_event=ctrl_c)
    assert rec["state"] == "stopped" and rec["iteration"] < 50 and rec["checkpoint"]
    assert [m["state"] for m in rec["taken"]] == ["restored", "restored"] and served.models() == before


def test_a_model_that_does_not_come_back_is_a_card_and_train_restore_finishes_it(home, tmp_path, fake_box, served):
    before = served.models()
    served.refuse("serve")
    r = _take(tmp_path, "--json")
    rec = json.loads(r.stdout)
    assert r.exit_code == 1 and rec["state"] == "done"                   # trained; a model it stopped is not back
    assert {m["name"]: m["state"] for m in rec["taken"]} == {SPEECH["name"]: "restored", XVLA["name"]: "failed"}
    assert "changh95/xvla-base-p150 was not served again" in r.stderr and "train --restore" in r.stderr
    assert "chip 2 is busy" in r.stderr
    served.allow()
    r = CliRunner().invoke(_app(), ["train", "--restore", "--json"], env=WIDE)
    assert r.exit_code == 0, r.stderr
    out = json.loads(r.stdout)
    assert out["restored"] == [rec["id"]] and out["pending"] == [] and served.models() == before
    r = CliRunner().invoke(_app(), ["train", "--restore"], env=WIDE)
    assert r.exit_code == 0 and "Nothing to restore" in r.stderr


def test_a_model_served_again_that_never_got_ready_still_counts_as_started_by_tt_robotics(home, tmp_path, fake_box, served):
    """Nate's QB2 test, finding 19: a restore whose `tt serve` exits non-zero but leaves the container running (not
    ready in time) started that container all the same: `stop` stops it without asking."""
    from tt_robotics.robotics import serving
    served.refuse("serve-late")
    r = _take(tmp_path, "--json")
    rec = json.loads(r.stdout)
    assert r.exit_code == 1 and {m["name"]: m["state"] for m in rec["taken"]}[XVLA["name"]] == "failed"
    assert XVLA["container"] in {c for c, _ in serving.served_here()}


def test_train_restore_finishes_what_a_killed_run_took_and_leaves_a_live_run_alone(home, tmp_path, fake_box, served):
    from tt_robotics.robotics.train import take

    before = served.models()
    rec = take.new_record("tr_killed-cartpole", [1, 2], take.plan([1, 2]))
    take.stop(rec, Ui())                                                 # ... and then the run was killed
    assert served.models() == {}
    r = CliRunner().invoke(_app(), ["train", "--restore"], env=WIDE)     # its process still runs: leave it alone
    assert r.exit_code == 0 and "still running" in r.stderr and served.models() == {}
    dead = subprocess.Popen(["true"])
    dead.wait()
    rec["pid"] = dead.pid
    take.write(rec)
    r = CliRunner().invoke(_app(), ["train", "--restore"], env=WIDE)
    assert r.exit_code == 0, r.stderr
    assert "ended before it served its models again" in r.stderr and "every model it stopped is served again" in r.stderr
    assert served.models() == before and take.pending() == []


def test_a_stack_instance_that_could_not_be_served_again_is_refused_before_anything_stops(home, tmp_path, fake_box, served,
                                                                                         monkeypatch):
    from tt_robotics.robotics import stacks

    vision = {"name": "tacit/cohost-vision", "container": "tt-model-cohost-vision-p150", "chips": [0], "port": 21000,
              "profile": "p150"}                                  # the reference stack's vision: a co-host built in a home
    monkeypatch.setattr(stacks, "vision_manifests", lambda: [], raising=False)   # no home on this machine has its build
    fake_box["containers"].clear()
    state = tmp_path / "docker.json"
    state.write_text(json.dumps([vision, SPEECH, XVLA]))
    r = _take(tmp_path, chips_="0,1")
    assert r.exit_code == 1 and "vision could not be served again as it runs" in r.stderr and "not built" in r.stderr
    assert "Nothing was stopped" in r.stderr and not [c for c in served.calls() if c[:2] == ["model", "stop"]]


def test_of_two_stack_files_with_the_same_instance_the_one_that_runs_it_brings_it_back(home, tmp_path, fake_box, served,
                                                                                        monkeypatch):
    from tt_robotics import config
    from tt_robotics.robotics import running, stacks
    from tt_robotics.robotics.train import take

    (config.RUN_DIR / "stacks").mkdir(parents=True, exist_ok=True)
    for f in (config.RUN_DIR / "stacks").glob("*.json"):                # no stack's record says it started speech
        f.unlink()
    ref = stacks.load("reference")
    (tmp_path / "aaa-first.yaml").write_text("deployment: aaa-first\ninstances:\n  - {name: speech, model: "
                                             f"{SPEECH['name']}, profile: p150, chips: [1], port: 21010}}\n")
    other = stacks.load(str(tmp_path / "aaa-first.yaml"))               # sorts first, holds speech as well
    monkeypatch.setattr(stacks, "all_stacks", lambda: [other, ref])
    assert take.plan([1])[0].stack == other.path                         # nothing tells them apart: the first
    monkeypatch.setattr(running, "_recipe", lambda: {"groups": [{"name": "speech", "container": SPEECH["container"]}]})
    m = take.plan([1])[0]                                                # the status row names the reference stack
    assert (m.stack, m.instance, m.commands["restore"]) == (ref.path, "speech", "tt-robotics serve --stack reference")
    monkeypatch.setattr(running, "_recipe", lambda: {"groups": []})
    (config.RUN_DIR / "stacks" / "reference.json").write_text(json.dumps({"started": {"speech": {"container": SPEECH["container"]}}}))
    assert take.plan([1])[0].stack == ref.path                           # the reference stack's record says it started it


def test_train_restore_serves_what_it_can_and_names_who_holds_the_rest(home, tmp_path, fake_box, served):
    from tt_robotics.robotics.train import take

    before = served.models()
    rec = take.new_record("tr_grabbed-cartpole", [1, 2], take.plan([1, 2]))
    take.stop(rec, Ui())
    rec["pid"] = 1 << 22                                                 # the run is gone (no such pid)
    take.write(rec)
    other = subprocess.Popen(["sleep", "30"])                            # something outside opened chip 2 meanwhile
    (fake_box["dir"] / "kmd" / "2" / "pids").write_text(f"{other.pid}\n")
    try:
        r = CliRunner().invoke(_app(), ["train", "--restore"], env=WIDE)
        assert r.exit_code == 1 and "Served speech again" in r.stderr
        assert "changh95/xvla-base-p150 not served again yet" in r.stderr and f"pid {other.pid}" in r.stderr
        assert set(served.models()) == {SPEECH["container"]} and [p["run"] for p in take.pending()] == ["tr_grabbed-cartpole"]
    finally:
        other.kill()
        other.wait()
    (fake_box["dir"] / "kmd" / "2" / "pids").write_text("")
    r = CliRunner().invoke(_app(), ["train", "--restore"], env=WIDE)
    assert r.exit_code == 0, r.stderr
    assert served.models() == before and take.pending() == []


def test_a_co_host_comes_back_only_as_the_build_that_runs(home, tmp_path, fake_box, served, monkeypatch):
    from tt_robotics.robotics import stacks
    from tt_robotics.robotics.train import take

    vision = {"name": "tacit/cohost-vision", "container": "tt-model-cohost-vision-p150.vision", "chips": [0], "port": 21000,
              "profile": "p150", "image": "tt-model/cohost-vision:636db399fab6"}
    fake_box["containers"].clear()
    (tmp_path / "docker.json").write_text(json.dumps([vision, SPEECH, XVLA]))

    def build(where: str, image: str) -> Path:
        p = tmp_path / where / "tt_kernel_manifest.json"
        p.parent.mkdir()
        p.write_text(json.dumps({"name": "cohost-vision", "container": {"image": {"tag": image}}}))
        return p

    older = build("this-home", "tt-model/cohost-vision:47e832b6b3ef")     # the only build: of an older image
    monkeypatch.setattr(stacks, "vision_manifests", lambda: [older])
    with pytest.raises(Failure) as e:
        take.plan([0])
    assert "vision: no build of tt-model/cohost-vision:636db399fab6 (the image that ran)" in e.value.cause
    assert e.value.consequence == "Nothing was stopped." and not [c for c in served.calls() if c[:2] == ["model", "stop"]]
    same = build("demo-home", vision["image"])                            # another home has the build that runs
    monkeypatch.setattr(stacks, "vision_manifests", lambda: [older, same])
    m = take.plan([0])[0]
    assert (m.instance, m.image, m.stack) == ("vision", vision["image"], str(stacks.find("reference")))
    seen = {}
    monkeypatch.setattr(stacks, "up", lambda st, **kw: seen.update(kw, names=[i.name for i in st.instances]) or {})
    assert take._stack_up(m.stack, [m], tmp_path / "restore.log") == {"vision": None}
    assert seen["names"] == ["vision"] and seen["images"] == {"vision": vision["image"]}   # the restore serves that build
