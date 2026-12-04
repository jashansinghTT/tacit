# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`EpisodeEnv`: a task's episodes step by step, the interface the bridge serves (and runs in-process).

    env = EpisodeEnv(spec)
    obs, state = env.reset(seed, split="test_id")
    obs, state, done, info = env.step(action)        # action: TCP target xyz, yaw goal, grip (1 closes)

Observations come from the task's observation model (noisy_state or privileged), `state` is what a
robot controller reads from its own encoders (TCP, yaw, finger width, gripper command, 9 joints), and
an episode ends as `Runner` ends it: every task done and the arm home, a part off the table, or the
task's time budget. Values cross the bridge as float32, so both sides round the same way: the
in-process environment rounds too, and a remote episode is the in-process one bit for bit.
"""

from __future__ import annotations

import numpy as np

from ..demos import make_observer
from ..env import DT, HOME_TCP, SimEnv
from ..features import observe
from ..randomize import variation
from ..task import horizon_seconds, task_hash, validate


class EpisodeEnv:
    def __init__(self, spec: dict, make_env=None):
        """`make_env(program, seed, variation)` builds each episode's environment: TT-Robotics' MuJoCo `SimEnv` by
        default, or another simulator through `tt_robotics_sim.bridge.external`."""
        self.spec = validate(spec)
        self.make_env = make_env or (lambda program, seed, variation: SimEnv(program, seed=seed, variation=variation))
        self.limit = round(horizon_seconds(self.spec) / DT)
        self.env: SimEnv | None = None
        self.observer = None
        self.k = 0
        self.done_steps = 0
        self.finished = True

    def info(self) -> dict:
        from ..features import ACT_DIM, OBS_DIM
        from .protocol import ACTION_NAMES, STATE_NAMES

        return {"task_hash": task_hash(self.spec), "program": self.spec["program"],
                "observation": self.spec["observation"]["mode"], "obs_dim": OBS_DIM, "act_dim": ACT_DIM,
                "state_names": STATE_NAMES, "action_names": ACTION_NAMES, "control_hz": self.spec["control_hz"],
                "limit_steps": self.limit, "splits": ["train", "val", "test_id"]
                + (["test_ood"] if (self.spec.get("randomisation") or {}).get("ood") else [])}

    def _observe(self) -> np.ndarray:
        o = self.observer(self.env) if self.observer is not None else observe(self.env)
        return np.asarray(o, dtype=np.float32)

    def _state(self) -> np.ndarray:
        e = self.env
        return np.concatenate([e.tcp_pos(), [e.gripper_yaw(), e.finger_width(), e.grip_cmd], e.qpos9()]).astype(np.float32)

    def reset(self, seed: int, split: str = "test_id") -> tuple[np.ndarray, np.ndarray]:
        var = variation(self.spec, split, int(seed))
        self.env = self.make_env(self.spec["program"], int(seed), var)
        self.observer = make_observer(var, self.env, int(seed))
        self.k = 0
        self.done_steps = 0
        self.finished = False
        return self._observe(), self._state()

    def step(self, action) -> tuple[np.ndarray, np.ndarray, bool, dict]:
        if self.env is None or self.finished:
            raise RuntimeError("reset the environment first (no episode is running)")
        a = np.asarray(action, dtype=np.float32).astype(np.float64)
        if a.shape != (5,) or not np.isfinite(a).all():
            raise ValueError(f"action must be 5 finite numbers (TCP target xyz, yaw goal, grip), got shape {list(a.shape)}")
        e = self.env
        e.step_ee(a[:3], float(a[3]), float(a[4]))
        self.k += 1
        reason, done = None, False
        if any(e.object_state(o.name).pos[2] < -0.05 for o in e.layout.objects):
            dropped = next(o.name for o in e.layout.objects if e.object_state(o.name).pos[2] < -0.05)
            reason, done = f"dropped the {dropped} off the table", True
        elif e.monitor.phase == "done":
            self.done_steps += 1
            done = np.linalg.norm(e.tcp_pos() - HOME_TCP) < 0.03 or self.done_steps > 45
        elif self.k >= self.limit:
            reason, done = f"timed out during {e.monitor.label}", True
        info = {"step": self.k, "t": round(e.t, 4), "phase": e.monitor.label, "tasks_done": len(e.monitor.completed)}
        if done:
            self.finished = True
            ok = e.success()
            if not ok and reason is None:
                bad = [t for t in e.final_tasks() if not e.in_target(t)]
                reason = (f"the {bad[0].object} is not in the {bad[0].target}" if bad and bad[0].target
                          else "did not finish the program")
            info.update(success=bool(ok), reason=None if ok else reason, regrasps=e.monitor.regrasps)
        return self._observe(), self._state(), bool(done), info


def run_policy(env, controller, seed: int, split: str = "test_id") -> dict:
    """Drive `env` (EpisodeEnv or RemoteEnv) with a PolicyController. Returns the episode's arrays and result."""
    obs, state = env.reset(seed, split)
    controller.reset()
    rec = {"obs": [obs], "state": [state], "action": []}
    while True:
        pos, ygoal, grip = controller.act_from(obs, state[0:3].astype(np.float64), float(state[3]))
        action = np.array([*pos, ygoal, grip], dtype=np.float32)
        obs, state, done, info = env.step(action)
        rec["action"].append(action)
        rec["obs"].append(obs)
        rec["state"].append(state)
        if done:
            break
    return {**{k: np.asarray(v) for k, v in rec.items()}, "info": info}
