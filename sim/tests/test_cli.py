# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import json

import pytest

from tt_robotics_sim.cli import main


def run(capsys, *argv):
    code = main([str(a) for a in argv])
    out, err = capsys.readouterr()
    return code, out, err


def test_task_init_and_check(tmp_path, capsys):
    code, out, _ = run(capsys, "task", "init", "sort2", "--out", tmp_path / "task.json", "--json")
    assert code == 0
    body = json.loads(out)                       # --json: stdout is only JSON
    assert body["tasks"] == ["bracket -> left bin", "bolt -> right bin"]
    code, out, err = run(capsys, "task", "check", tmp_path / "task.json", "--episodes", 2, "--workers", 2)
    assert code == 0 and "train" in out and "95% CI" in out and "OK" in out


@pytest.mark.slow
def test_dataset_train_eval_export_chain(tmp_path, capsys, sort2):
    from tt_robotics_sim import task

    # DECISIONS 36: privileged and nominal, and 8 demonstrations (DART keeps about 5) so training's 2 never hang on luck.
    task.save(task.v1_spec(sort2), tmp_path / "task.json")
    code, out, _ = run(capsys, "dataset", "build", tmp_path / "task.json", "--out", tmp_path / "ds",
                       "--episodes", 8, "--workers", 2, "--json")
    assert code == 0 and json.loads(out)["lerobot_validated"]
    code, out, _ = run(capsys, "dataset", "inspect", tmp_path / "ds", "--validate")
    assert code == 0 and "valid" in out
    code, out, _ = run(capsys, "train", tmp_path / "ds", "--out", tmp_path / "run", "--steps", 20, "--seeds", 1,
                       "--batch", 64, "--val-every", 10, "--sim-val-every", 10, "--sim-val-episodes", 1,
                       "--sim-val-workers", 1, "--threads", 1)
    assert code == 0 and "Best     seed 0 @ step" in out and (tmp_path / "run" / "best.pt").exists()
    code, out, _ = run(capsys, "eval", tmp_path / "run", "--task", tmp_path / "task.json", "--split", "test-id",
                       "--episodes", 2, "--workers", 2, "--baseline", "scripted", "--out", tmp_path / "ev")
    assert code == 0 and "test-id" in out and "McNemar p" in out and (tmp_path / "ev" / "eval.json").exists()
    code, out, _ = run(capsys, "export", tmp_path / "ds", "--format", "lerobot-v21", "--out", tmp_path / "v21", "--json")
    assert code == 0 and json.loads(out)["validation"]["ok"]


def test_exit_codes(tmp_path, capsys):
    run(capsys, "task", "init", "sort2", "--out", tmp_path / "task.json")
    code, _, err = run(capsys, "export", tmp_path, "--format", "gr00t", "--out", tmp_path / "x")
    assert code == 7 and "Next:" in err
    code, _, err = run(capsys, "train", tmp_path, "--out", tmp_path / "r", "--device", "tt:0")
    assert code == 7 and "Next:" in err
    import json as _json

    from tt_robotics_sim import task as _task
    v1 = _task.save(_task.v1_spec(_json.loads((tmp_path / "task.json").read_text())["program"]), tmp_path / "v1.json")
    code, _, err = run(capsys, "eval", "scripted", "--task", v1, "--split", "test-ood")
    assert code == 1 and "held-out" in err          # a spec without held-out variation has no test_ood
    code, _, err = run(capsys, "task", "init", "no-such-program", "--out", tmp_path / "t.json")
    assert code == 2
    code, _, _ = run(capsys, "frobnicate")
    assert code == 2


def test_sim_check(capsys, sort2):
    pytest.importorskip("zmq")
    import threading

    from tt_robotics_sim import task
    from tt_robotics_sim.bridge.server import BridgeServer

    srv = BridgeServer(task.v1_spec(sort2), "tcp://127.0.0.1:0")
    th = threading.Thread(target=srv.serve_forever, kwargs={"poll_ms": 50}, daemon=True)
    th.start()
    try:
        code, out, _ = run(capsys, "sim", "check", "--endpoint", srv.endpoint, "--steps", 5)
        assert code == 0 and "obs float32[25]" in out and "OK" in out
    finally:
        srv.close()
        th.join(timeout=5)
    code, _, err = run(capsys, "sim", "check", "--endpoint", "tcp://127.0.0.1:9", "--timeout", 0.3)
    assert code == 1 and "no reply" in err
