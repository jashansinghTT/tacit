# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Observation models: what the policy sees, as opposed to what the simulator knows.

- `privileged` (v1, the oracle): exact object poses, and the phase and task index read from the
  simulator's own task monitor. An upper bound; no real robot has it.
- `noisy_state` (the default from v2 on): what a robot with a perception stack and encoders has.
  Joint, TCP and gripper readings stay exact (encoders are good); object poses go through a
  perception model: Gaussian position and yaw error, a fixed latency in control steps, and dropouts
  that hold the last delivered pose. The phase and task index are *estimated* from those perceived
  poses and the gripper (closed on something near the TCP and lifted: carrying; released inside the
  target bin: the task is done), never read from the simulator's monitor.

Both produce the same `OBS_DIM` layout as `features.observe`, so the network, the labels and the
trainer are unchanged; only where the numbers come from differs. The scripted expert that labels the
demonstrations still reads the true state (a privileged teacher, a realistic student).
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass

import numpy as np

from .env import BIN_FLOOR, HOME_TCP, LIFT_DETECT, SimEnv
from .features import MAX_TASKS, OBS_DIM, PHASES, observe as privileged_observe
from .ik import wrap_period

MODES = ("privileged", "noisy_state")
NOISE_DEFAULTS = {"pos_sigma_m": 0.005, "yaw_sigma_rad": 0.09, "latency_steps": 2, "dropout": 0.02}
HELD_RADIUS = 0.05      # perceived object centre within this of the TCP, gripper closed on something: held


@dataclass
class Percept:
    pos: np.ndarray          # perceived centre, world frame
    grasp_yaw: float | None  # perceived grasp axis yaw (None: any yaw, an upright cylinder)
    period: float            # grasp symmetry (pi, pi/2; 0 = any)
    half_z: float
    half_width: float


class PerceptionModel:
    """Noisy, delayed object poses with dropouts, one draw per control step."""

    def __init__(self, noise: dict, rng: np.random.Generator):
        self.n = {**NOISE_DEFAULTS, **(noise or {})}
        self.rng = rng
        self.buf: dict[str, deque] = {}
        self.last: dict[str, Percept] = {}

    def reset(self, env: SimEnv) -> None:
        lat = max(0, int(self.n["latency_steps"]))
        self.buf = {}
        self.last = {}
        for o in env.layout.objects:
            m = self._measure(env, o.name)
            self.buf[o.name] = deque([m] * (lat + 1), maxlen=lat + 1)
            self.last[o.name] = m

    def _measure(self, env: SimEnv, name: str) -> Percept:
        s = env.object_state(name)
        g = env.grasp_info(name)
        pos = s.pos + self.rng.normal(0.0, self.n["pos_sigma_m"], 3)
        dyaw = float(self.rng.normal(0.0, self.n["yaw_sigma_rad"]))
        return Percept(pos, None if g.yaw is None else g.yaw + dyaw, g.period, g.half_z, g.half_width)

    def step(self, env: SimEnv) -> dict[str, Percept]:
        """Measure now; deliver what was measured `latency_steps` ago (or hold on a dropout)."""
        out = {}
        for name, buf in self.buf.items():
            buf.append(self._measure(env, name))
            if self.rng.random() >= self.n["dropout"]:
                self.last[name] = buf[0]
            out[name] = self.last[name]
        return out


class TaskEstimator:
    """Which task the robot is on and whether it carries the part, from perceived poses and the gripper."""

    def __init__(self, env: SimEnv):
        self.env = env
        self.reset()

    def reset(self) -> None:
        self.index = 0
        self.phase = "pick" if self.env.layout.tasks else "done"

    @property
    def task(self):
        tasks = self.env.layout.tasks
        return tasks[self.index] if self.index < len(tasks) else None

    def _held(self, p: Percept) -> bool:
        env = self.env
        return (env.grip_cmd > 0.5 and env.finger_width() > 0.004
                and float(np.linalg.norm(p.pos - env.tcp_pos())) < HELD_RADIUS)

    def _in_target(self, task, p: Percept) -> bool:
        env = self.env
        if task.target is None:
            xy = env._start_xy[task.object]
            return float(np.linalg.norm(p.pos[:2] - xy)) < 0.04 and p.pos[2] < p.half_z + 0.015
        tgt = env.layout.target(task.target)
        inside = bool(np.all(np.abs(p.pos[:2] - np.array(tgt.pos)) < tgt.inner_half))
        return inside and p.pos[2] - p.half_z < BIN_FLOOR + tgt.wall_height

    def update(self, percepts: dict[str, Percept]) -> None:
        t = self.task
        if t is None:
            self.phase = "done"
            return
        p = percepts[t.object]
        held = self._held(p)
        if self.phase == "pick":
            if held and p.pos[2] > p.half_z + LIFT_DETECT:
                self.phase = "place"
        elif self.phase == "place" and not held and self.env.grip_cmd < 0.5:
            if self._in_target(t, p):
                self.index += 1
                self.phase = "pick" if self.task is not None else "done"
            elif p.pos[2] < p.half_z + 0.02:
                self.phase = "pick"           # dropped on the way, resting on the table: pick it up again


class Observer:
    """`observe(env)` for one episode in a given mode. Call `reset(env, seed)` at the episode start."""

    def __init__(self, mode: str = "privileged", noise: dict | None = None):
        if mode not in MODES:
            raise ValueError(f"observation mode must be one of {', '.join(MODES)}, got {mode!r}")
        self.mode = mode
        self.noise = {**NOISE_DEFAULTS, **(noise or {})}
        self.perception: PerceptionModel | None = None
        self.estimator: TaskEstimator | None = None
        self.percepts: dict[str, Percept] = {}

    def reset(self, env: SimEnv, seed: int) -> None:
        if self.mode == "privileged":
            return
        # Its own stream: perception noise must not shift the simulator's or the demonstrator's.
        rng = np.random.default_rng([int(seed), 0x0B5E])
        self.perception = PerceptionModel(self.noise, rng)
        self.perception.reset(env)
        self.estimator = TaskEstimator(env)
        self.percepts = dict(self.perception.last)

    def __call__(self, env: SimEnv) -> np.ndarray:
        if self.mode == "privileged":
            return privileged_observe(env)
        if self.perception is None:
            raise RuntimeError("Observer.reset(env, seed) must be called at the start of each episode")
        self.percepts = self.perception.step(env)
        self.estimator.update(self.percepts)
        return encode(env, self.estimator, self.percepts)


def _natural_yaw(p: np.ndarray) -> float:
    return float(math.atan2(p[1], p[0]) - math.pi / 4)


def encode(env: SimEnv, est: TaskEstimator, percepts: dict[str, Percept]) -> np.ndarray:
    """The `features.observe` layout, from perceived poses and the estimated phase and task."""
    tcp = env.tcp_pos()
    yaw = env.gripper_yaw()
    obs = np.zeros(OBS_DIM, dtype=np.float32)
    obs[0:3] = tcp
    obs[3] = env.finger_width()
    task = est.task
    phase = est.phase
    goal_yaw = _natural_yaw(tcp)
    if phase == "done" or task is None:
        obs[5:8] = HOME_TCP - tcp
    else:
        p = percepts[task.object]
        if phase == "pick":
            top = p.pos[2] + p.half_z
            obs[5:8] = np.array([p.pos[0], p.pos[1], max(0.018, top - 0.022)]) - tcp
            ref = _natural_yaw(p.pos)          # as features.goal_yaw: the grasp nearest a relaxed wrist
            goal_yaw = ref if p.grasp_yaw is None else ref + wrap_period(p.grasp_yaw - ref, p.period or math.pi)
        else:
            obs[5:8] = p.pos - tcp
            if p.pos[2] - p.half_z >= 0.06:
                goal_yaw = math.pi / 2 if p.period == math.pi else _natural_yaw(tcp)
            else:
                goal_yaw = yaw
        if task.target is None:
            xy = env._start_xy[task.object]
            target = np.array([xy[0], xy[1], p.half_z + 0.012])
        else:
            xy = env.release_xy[task.index]
            target = np.array([xy[0], xy[1], BIN_FLOOR + p.half_z + 0.012])
        obs[8:11] = target - p.pos
        obs[11] = p.half_z
        obs[12] = p.half_width
    obs[4] = wrap_period(goal_yaw - yaw, math.pi)
    obs[13] = env.grip_cmd
    obs[14 + PHASES.index(phase)] = 1.0
    if task is not None and phase != "done":
        obs[14 + len(PHASES) + min(task.index, MAX_TASKS - 1)] = 1.0
    return obs
