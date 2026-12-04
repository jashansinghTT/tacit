# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""A task's episodes over another simulator's physics (tt_robotics_sim.bridge.external), proved on the MuJoCo reference."""

import threading

import numpy as np
import pytest

from tt_robotics_sim import task
from tt_robotics_sim.bridge.env import EpisodeEnv, run_policy
from tt_robotics_sim.bridge.external import ExternalEnv, MujocoBackend, external, scene_of
from tt_robotics_sim.env import SimEnv
from tt_robotics_sim.expert import ScriptedExpert
from tt_robotics_sim.policy import PolicyController
from tt_robotics_sim.randomize import variation


def _short(spec):
    return {**spec, "horizon_s_per_task": 3.0}


@pytest.mark.parametrize("realistic", [False, True])
def test_an_external_episode_on_the_reference_backend_is_tt_robotics_own(sort2, tiny_policy, realistic):
    """Same scene, controller, monitor, observation (with noise and latency when realistic): bit for bit."""
    spec = _short(task.default_spec(sort2) if realistic else task.v1_spec(sort2))
    path = tiny_policy["train"]["policy_path"]
    own = run_policy(EpisodeEnv(spec), PolicyController(path), seed=3_000_002)
    ext = run_policy(EpisodeEnv(spec, make_env=external(MujocoBackend)), PolicyController(path), seed=3_000_002)
    for k in ("obs", "state", "action"):
        assert np.array_equal(own[k], ext[k]), k
    assert own["info"] == ext["info"] and len(own["action"]) > 10


def test_the_scripted_expert_finishes_on_the_reference_backend(sort2):
    spec = task.v1_spec(sort2)
    env = ExternalEnv(spec["program"], 3_000_000, variation(spec, "test_id", 3_000_000),
                      MujocoBackend(spec["program"], 3_000_000, variation(spec, "test_id", 3_000_000)))
    expert = ScriptedExpert(env)
    for _ in range(1800):
        a = expert.act()
        env.step_ee(a.pos, a.yaw, a.grip)
        if env.monitor.phase == "done":
            break
    assert env.success() and env.monitor.completed == [0, 1]


class _NoContacts(MujocoBackend):
    """A backend that cannot report finger contacts (as Isaac without contact sensors)."""

    def read(self) -> dict:
        return {**super().read(), "fingers_touch": None}


def test_without_contacts_a_held_part_is_judged_by_the_gripper(sort2):
    spec = task.v1_spec(sort2)
    var = variation(spec, "test_id", 3_000_000)
    env = ExternalEnv(spec["program"], 3_000_000, var, _NoContacts(spec["program"], 3_000_000, var))
    expert = ScriptedExpert(env)
    for _ in range(1800):
        a = expert.act()
        env.step_ee(a.pos, a.yaw, a.grip)
        if env.monitor.phase == "done":
            break
    assert env.success() and env.monitor.regrasps == 0


def test_the_scene_another_simulator_builds(sort2):
    spec = task.default_spec(sort2)
    var = variation(spec, "test_ood", 4_000_000)
    ref = SimEnv(spec["program"], seed=4_000_000, variation=var)
    s = scene_of(ref)
    assert [o["name"] for o in s["objects"]] == [o.name for o in ref.layout.objects]
    for o in s["objects"]:
        st = ref.object_state(o["name"])
        assert np.allclose(o["pos"], st.pos) and np.allclose(o["quat"], st.quat)
        assert o["size"] == list(ref.spec(o["name"]).size) and o["mass"] > 0 and o["friction"] > 0
    names = [b["name"] for b in s["static_boxes"]]
    assert any("table" in n for n in names)
    for t in ref.layout.targets:            # each bin's walls and floor
        assert sum(n.startswith(t.uid) or t.uid in n for n in names) >= 5, (t.uid, names)
    assert s["qpos9"] == ref.qpos9().tolist() and s["latency_steps"] == ref.latency_steps


def test_an_external_env_serves_over_the_bridge(sort2):
    pytest.importorskip("zmq")
    from tt_robotics_sim.bridge.client import RemoteEnv
    from tt_robotics_sim.bridge.server import BridgeServer

    spec = _short(task.v1_spec(sort2))
    srv = BridgeServer(spec, "tcp://127.0.0.1:0", env=EpisodeEnv(spec, make_env=external(MujocoBackend)))
    th = threading.Thread(target=srv.serve_forever, kwargs={"poll_ms": 50}, daemon=True)
    th.start()
    try:
        remote, own = RemoteEnv(srv.endpoint), EpisodeEnv(spec)
        a, b = remote.reset(3_000_004), own.reset(3_000_004)
        assert all(np.array_equal(x, y) for x, y in zip(a, b))
        act = np.array([0.45, 0.0, 0.2, 0.3, 0.0], dtype=np.float32)
        for _ in range(15):
            x, y = remote.step(act), own.step(act)
            assert np.array_equal(x[0], y[0]) and np.array_equal(x[1], y[1])
        remote.close()
    finally:
        srv.close()
        th.join(timeout=5)


def _script(name):
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)        # Isaac Lab is imported only inside main() and the backend
    return mod


class _LocalPolicyServer:
    """Stands in for PolicyClient: the same chunks the deployed server would return."""

    url = "local"

    def __init__(self, path):
        self.policy = PolicyController(path)

    def predict(self, obs):
        return self.policy.predict(np.asarray(obs, dtype=np.float32))


def test_the_isaac_scripts_episode_loop_and_numbers_on_mujoco(sort2, tiny_policy):
    """isaac_eval_client's loop and statistics, with the reference backend in Isaac's place (Isaac itself: not run)."""
    client_mod = _script("isaac_eval_client")
    server_mod = _script("isaac_env_server")
    assert hasattr(server_mod, "IsaacLabBackend") and {"load", "command", "advance", "read"} <= set(
        vars(server_mod.IsaacLabBackend))
    spec = _short(task.default_spec(sort2))
    envs = {"isaaclab": EpisodeEnv(spec, make_env=external(MujocoBackend)), "mujoco": EpisodeEnv(spec)}
    res = client_mod.evaluate(spec, _LocalPolicyServer(tiny_policy["train"]["policy_path"]), "test_id", 2, envs)
    a, b = res["simulators"]["isaaclab"], res["simulators"]["mujoco"]
    assert a == b and a["n"] == 2
    assert res["paired"]["diff"] == 0 and res["paired"]["table"]["b"] == res["paired"]["table"]["c"] == 0
    assert [r["seed"] for r in res["rows"]["isaaclab"]] == [3_000_000, 3_000_001]
    assert all("success" in r and r["fallbacks"] == 0 for r in res["rows"]["mujoco"])
