# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import numpy as np
import pytest

from tt_robotics_sim import task
from tt_robotics_sim.env import SimEnv
from tt_robotics_sim.expert import ScriptedExpert
from tt_robotics_sim.randomize import variation
from tt_robotics_sim.task import TaskError


@pytest.fixture(scope="module")
def kit3_program():
    import json
    from pathlib import Path
    return json.loads((Path(__file__).resolve().parents[1] / "examples" / "kit3.json").read_text())


@pytest.fixture(scope="module")
def spec(sort2):
    return task.default_spec(sort2)


def _run_expert(program, seed, var, steps=1200):
    env = SimEnv(program, seed=seed, variation=var)
    ex = ScriptedExpert(env)
    for _ in range(steps):
        a = ex.act()
        env.step_ee(a.pos, a.yaw, a.grip)
        if env.monitor.phase == "done":
            break
    return env.success()


def test_same_seed_same_variation(spec):
    a = variation(spec, "train", 1_000_123)
    assert a == variation(spec, "train", 1_000_123)
    assert a != variation(spec, "train", 1_000_124)
    # The split is part of the stream: the same number in two splits draws differently.
    assert variation(spec, "val", 5)["size_scale"] != variation(spec, "test_id", 5)["size_scale"]


def test_train_draws_stay_in_the_train_ranges(spec):
    r = spec["randomisation"]["train"]
    for seed in range(200):
        v = variation(spec, "train", seed)
        assert all(r["size_scale"][0] <= s <= r["size_scale"][1] for s in v["size_scale"].values())
        assert all(r["mass_scale"][0] <= s <= r["mass_scale"][1] for s in v["mass_scale"].values())
        assert all(r["friction_scale"][0] <= s <= r["friction_scale"][1] for s in v["friction_scale"].values())
        assert all(abs(o) <= r["bin_jitter_m"] for off in v["bin_offset"].values() for o in off)
        assert v["latency_steps"] in (0, 1) and "spawn_exclude" not in v
        assert v["observation"]["mode"] == "noisy_state"


def test_held_out_lies_outside_train(spec):
    tr = spec["randomisation"]["train"]
    for seed in range(200):
        v = variation(spec, "test_ood", seed)
        for s in v["size_scale"].values():
            assert not tr["size_scale"][0] < s < tr["size_scale"][1]
        assert all(f == 0.5 for f in v["friction_scale"].values())
        assert v["latency_steps"] in (0, 1)                  # latency stays in the train range
        assert v["spawn_exclude"] == spec["scene"]["spawn"]["x"] + spec["scene"]["spawn"]["y"]
        assert v["spawn_x"][0] < spec["scene"]["spawn"]["x"][0] and v["spawn_x"][1] <= 0.52


def test_a_spec_without_held_out_variation_has_no_test_ood(sort2):
    with pytest.raises(TaskError, match="held-out"):
        variation(task.v1_spec(sort2), "test_ood", 1)


def test_env_applies_and_restores_physics(sort2, spec):
    v = variation(spec, "train", 3)
    env = SimEnv(sort2, seed=3)
    g = env._nominal["objects"]["bracket"]["geoms"]
    size0 = env.model.geom_size[g].copy()
    mass0 = float(env.model.body_mass[env.ids.object_body["bracket"]])
    bin0 = env.layout.target("left bin").pos
    env.variation = v
    env.reset(3)
    s = v["size_scale"]["bracket"]
    assert np.allclose(env.model.geom_size[g], size0 * s)
    assert env.spec("bracket").size[0] == pytest.approx(0.02 * s)
    assert float(env.model.body_mass[env.ids.object_body["bracket"]]) == pytest.approx(mass0 * v["mass_scale"]["bracket"])
    off = v["bin_offset"]["left bin"]
    assert env.layout.target("left bin").pos == pytest.approx((bin0[0] + off[0], bin0[1] + off[1]))
    # Back to the nominal scene when the variation goes (the dataset workers reuse one env).
    env.variation = {}
    env.reset(3)
    assert np.allclose(env.model.geom_size[g], size0)
    assert env.layout.target("left bin").pos == pytest.approx(bin0)
    assert env.spec("bracket").size[0] == pytest.approx(0.02)


def test_no_variation_is_v1(sort2):
    a, b = SimEnv(sort2, seed=11), SimEnv(sort2, seed=11, variation={})
    for env in (a, b):
        for _ in range(40):
            env.step_ee(env.tcp_pos() + np.array([0.003, 0.0, -0.002]), env.gripper_yaw(), 0.0)
    assert np.array_equal(a.data.qpos, b.data.qpos)


def test_latency_delays_actuation(sort2):
    env = SimEnv(sort2, seed=2, variation={"latency_steps": 2})
    applied = []
    cmds = []
    for k in range(6):
        q = env.q_cmd + 0.01 * (k + 1)
        env.step_joints(q, 0.0)
        cmds.append(env.q_cmd.copy())
        applied.append(env.data.ctrl[env.ids.arm_act].copy())
    for k in range(2, 6):
        assert np.allclose(applied[k], cmds[k - 2])


def test_ring_spawn_is_outside_the_train_region(sort2, spec):
    for seed in range(4_000_000, 4_000_020):
        v = variation(spec, "test_ood", seed)
        env = SimEnv(sort2, seed=seed, variation=v)
        x0, x1, y0, y1 = v["spawn_exclude"]
        for name in ("bracket", "bolt"):
            p = env.object_state(name).pos
            assert not (x0 <= p[0] <= x1 and y0 <= p[1] <= y1), (seed, name, p)


def test_expert_still_succeeds_under_train_variation(sort2, spec):
    ok = [_run_expert(sort2, s, variation(spec, "train", s)) for s in range(1_000_000, 1_000_010)]
    assert sum(ok) >= 9


def test_ring_spawn_holds_for_three_parts(kit3_program):
    spec = task.default_spec(kit3_program)
    for seed in range(4_000_000, 4_000_100):
        v = variation(spec, "test_ood", seed)
        env = SimEnv(kit3_program, seed=seed, variation=v)
        x0, x1, y0, y1 = v["spawn_exclude"]
        for o in env.layout.objects:
            p = env.object_state(o.name).pos
            assert not (x0 <= p[0] <= x1 and y0 <= p[1] <= y1), (seed, o.name, p)
