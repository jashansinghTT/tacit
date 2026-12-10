# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The closed loop with a served policy on the contract (DEVSTACK-685.1, 685.3): built from the server's `inputs`,
against the reference server and a fake DROID server; what the scene cannot give is refused; failed queries hold, then
give up; the asynchronous loop never waits; GR00T's controller keeps its wire format."""
from __future__ import annotations

import threading
import time

import httpx
import numpy as np
import pytest
from tt_robotics_sim.droid import DROID_HOME
from tt_robotics_sim.env import SimEnv
from tt_robotics_sim.gr00t import (
    DROID_INPUTS,
    ContractController,
    Gr00tClient,
    Gr00tController,
    Gr00tError,
    Unsupported,
    problems,
    served_episode,
)
from tt_robotics_sim.render import Cameras
from tt_robotics_sim.serve import make_server


@pytest.fixture()
def reference(tiny_policy):
    """The CPU reference server on the contract, serving the tiny sort2 policy."""
    srv = make_server(tiny_policy["train"]["policy_path"], port=0)
    th = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    th.start()
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    http = httpx.Client(base_url=url, timeout=5)

    def predict(body):
        r = http.post("/predict", json=body)
        r.raise_for_status()
        return r.json()

    yield http.get("/info").json(), predict
    http.close()
    srv.shutdown()
    srv.server_close()


def test_the_reference_server_drives_the_scene_through_the_contract(reference, sort2):
    info, predict = reference
    assert problems(info["inputs"]) == []
    ep = served_episode(info.get("program") or sort2, info["inputs"], predict, seed=0, seconds=3.0)
    assert ep["error"] is None and ep["steps"] == ep["of"] == 90
    assert ep["answered"] >= 5 and ep["failed"] == 0 and ep["holds"] == 0       # re-queried all along (every 5 actions at most)
    assert ep["latency_ms"]["client"]["p50"] > 0 and ep["latency_ms"]["server"]["p50"] is not None
    assert ep["success"] is None and "tasks" not in ep                          # a smoke test: no task success


def test_with_a_task_check_the_episode_says_whether_the_tasks_were_done(reference, sort2):
    info, predict = reference
    ep = served_episode(info.get("program") or sort2, info["inputs"], predict, seed=0, seconds=1.0, task_check=True)
    assert ep["success"] in (True, False) and ep["tasks"]["of"] == 2 and 0 <= ep["tasks"]["done"] <= 2


def _droid_server(calls: list, delay: float = 0.0):
    """A fake GR00T: records each body, answers 40 joint targets a little off DROID's home."""
    def predict(body):
        calls.append(body)
        time.sleep(delay)
        q = (DROID_HOME + 0.05).tolist()
        return {"actions": {"joint_position": [q] * 40, "gripper_position": [[1.0]] * 40, "eef_9d": [[0.0] * 9] * 40},
                "action_horizon": 40, "timing_ms": {"total": 12.0, "device": 9.0}}
    return predict


def test_a_droid_policy_gets_its_cameras_history_and_state_and_moves_the_joints(sort2):
    calls: list = []
    env = SimEnv(sort2, seed=0)
    ContractController.start_pose(env)
    with Cameras(env.model) as cams:
        ctrl = ContractController(env, DROID_INPUTS, _droid_server(calls), cams, requery=8,
                                  instruction_fn=lambda: "put the bracket in the left bin " * 10)
        for _ in range(40):
            ctrl.step()
        ctrl.close()
    assert len(calls) == 3                                    # steps 0, 16, 32: every 8 actions of 2 control steps
    body = calls[-1]
    assert set(body["images"]) == {"exterior_image_1_left", "wrist_image_left"}
    assert all(len(v) == 2 for v in body["images"].values())  # two frames, one second apart
    assert {g: len(v) for g, v in body["state"].items()} == {"eef_9d": 9, "gripper_position": 1, "joint_position": 7}
    assert len(body["instruction"].split()) == 30             # 51 tokens -> 30 words, as the GR00T bundles need
    assert np.abs(env.q_cmd - (DROID_HOME + 0.05)).max() < 1e-6 and env.grip_cmd == 1.0
    assert ctrl.calls[0]["server_ms"] == 12.0 and ctrl.calls[0]["device_ms"] == 9.0


def test_what_the_scene_cannot_give_is_refused_before_anything_runs(sort2):
    bad = {"cameras": [], "state_groups": {"proprio": 20}, "action_groups": {"ee_pose": 7}, "action_horizon": 8}
    assert len(problems(bad)) == 2
    with pytest.raises(Unsupported, match="state group 'proprio' of width 20"):
        ContractController(SimEnv(sort2, seed=0), bad, lambda body: {})
    with pytest.raises(Unsupported, match="no renderer"):
        ContractController(SimEnv(sort2, seed=0), DROID_INPUTS, lambda body: {})


def test_failed_queries_hold_the_arm_then_give_up(reference, sort2):
    info, _ = reference

    def down(body):
        raise httpx.ConnectError("connection refused")

    ep = served_episode(info.get("program") or sort2, info["inputs"], down, seed=0, seconds=2.0, asynchronous=False)
    assert ep["error"] and "5 queries in a row failed" in ep["error"] and "ConnectError" in ep["error"]
    assert ep["steps"] < ep["of"] and ep["holds"] == ep["steps"] and ep["answered"] == 0


def test_the_asynchronous_loop_keeps_moving_while_a_query_is_in_flight(sort2):
    calls: list = []
    env = SimEnv(sort2, seed=0)
    ContractController.start_pose(env)
    with Cameras(env.model) as cams:
        ctrl = ContractController(env, DROID_INPUTS, _droid_server(calls, delay=0.2), cams, requery=4, asynchronous=True)
        for _ in range(3000):                          # until three answers came back, however fast the machine is
            ctrl.step()
            if len(ctrl.calls) >= 3:
                break
        ctrl.close()
    assert len(ctrl.calls) >= 3
    later = [c for c in ctrl.calls[1:] if c["applied_at"] > c["step"]]
    assert later, "a later chunk joins at the step its observation was taken, after the loop moved on"
    assert ctrl.pipelined > 0 and ctrl.counters()["pipelined"] == ctrl.pipelined   # it moved while the server thought


def test_gr00t_controller_keeps_its_wire_format_and_its_errors(sort2):
    env = SimEnv(sort2, seed=0)
    Gr00tController.start_pose(env)
    client = Gr00tClient("http://127.0.0.1:9")
    sent: list = []
    client.predict_body = _droid_server(sent)
    with Cameras(env.model) as cams:
        gr = Gr00tController(env, client, cams, requery=8, seed=42)
        info = gr.step()
        assert info["step"] == 0 and info["ms"] >= 0 and sent[0]["seed"] == 42
        assert set(gr.frame(0)) == {"exterior", "wrist"}
        client.predict_body = lambda body: (_ for _ in ()).throw(Gr00tError("GR00T at x failed: HTTP 500"))
        for _ in range(15):
            gr.step()
        with pytest.raises(Gr00tError, match="HTTP 500"):
            gr.step()                                          # step 16: due again; the failure is the caller's
        gr.close()
    client.close()
