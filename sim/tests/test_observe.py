# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import numpy as np
import pytest

from tt_robotics_sim.env import SimEnv
from tt_robotics_sim.expert import ScriptedExpert
from tt_robotics_sim.features import PHASES, observe
from tt_robotics_sim.observe import Observer

EXACT = {"pos_sigma_m": 0.0, "yaw_sigma_rad": 0.0, "latency_steps": 0, "dropout": 0.0}
PHASE = slice(14, 14 + len(PHASES))


def _episode(program, seed, observer, steps=None):
    env = SimEnv(program, seed=seed)
    observer.reset(env, seed)
    expert = ScriptedExpert(env)
    out = []
    for _ in range(steps or 1200):
        out.append((observer(env), observe(env), env.monitor.phase, env))
        a = expert.act()
        env.step_ee(a.pos, a.yaw, a.grip)
        if env.monitor.phase == "done":
            break
    return out


def test_privileged_is_v1_observe(sort2):
    for got, want, _, _ in _episode(sort2, 3_000_001, Observer("privileged"), steps=200):
        assert np.array_equal(got, want)


def test_exact_perception_tracks_the_monitor(sort2):
    rows = _episode(sort2, 3_000_000, Observer("noisy_state", EXACT))
    agree = [np.argmax(o[PHASE]) == PHASES.index(ph) for o, _, ph, _ in rows]
    assert np.mean(agree) > 0.97
    # Where the estimated phase agrees, the observation is the privileged one.
    for (o, w, ph, _), ok in zip(rows, agree):
        if ok:
            assert np.allclose(o, w, atol=1e-5)


def test_noise_latency_and_dropout(sort2):
    env = SimEnv(sort2, seed=5)
    obs = Observer("noisy_state", {"pos_sigma_m": 0.005, "yaw_sigma_rad": 0.0, "latency_steps": 0, "dropout": 0.0})
    obs.reset(env, 5)
    errs = []
    for _ in range(400):
        obs(env)
        errs.append(obs.percepts["bracket"].pos - env.object_state("bracket").pos)
        env.step_ee(env.tcp_pos(), env.gripper_yaw(), 0.0)
    assert np.std(np.array(errs), axis=0) == pytest.approx([0.005] * 3, rel=0.15)

    env = SimEnv(sort2, seed=5)
    obs = Observer("noisy_state", {**EXACT, "latency_steps": 2})
    obs.reset(env, 5)
    truth = []
    for _ in range(30):
        truth.append(env.object_state("bracket").pos.copy())
        obs(env)
        if len(truth) >= 3:
            assert np.allclose(obs.percepts["bracket"].pos, truth[-3])
        env.step_ee(env.tcp_pos() + np.array([0.0, 0.0, 0.002]), env.gripper_yaw(), 0.0)

    env = SimEnv(sort2, seed=5)
    obs = Observer("noisy_state", {**EXACT, "dropout": 1.0})
    obs.reset(env, 5)
    first = obs.percepts["bracket"].pos.copy()
    for _ in range(5):
        obs(env)
        assert np.array_equal(obs.percepts["bracket"].pos, first)


def test_same_seed_same_observations(sort2):
    a = [o for o, *_ in _episode(sort2, 7, Observer("noisy_state"), steps=60)]
    b = [o for o, *_ in _episode(sort2, 7, Observer("noisy_state"), steps=60)]
    c = [o for o, *_ in _episode(sort2, 8, Observer("noisy_state"), steps=60)]
    assert all(np.array_equal(x, y) for x, y in zip(a, b))
    assert not all(np.array_equal(x, y) for x, y in zip(a, c))


def test_unknown_mode():
    with pytest.raises(ValueError):
        Observer("pixels")
