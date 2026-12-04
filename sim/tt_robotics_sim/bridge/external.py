# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""A task's episodes on another simulator: TT-Robotics' scene, controller, task monitor and observation, someone else's physics.

`ExternalEnv` is what `SimEnv` is to the task code (the task monitor, the observation and its noise model, the
policy controllers, `EpisodeEnv`), with the physics in a `Backend`. An episode starts from TT-Robotics' own scene for
its seed and split (`scene_of`: parts, sizes, masses, friction, bins and table, the arm's start), so both
simulators start from the same state; TT-Robotics' IK and joint speed limit turn each TCP target into arm joint
targets, the backend tracks them and reports the state back.

    env = EpisodeEnv(spec, make_env=external(backend_for))   # backend_for(program, seed, variation) -> a backend
    BridgeServer(spec, endpoint, env=env).serve_forever()      # the same bridge protocol as TT-Robotics' own sim

A backend implements four calls:

    load(scene)          build or reset the scene from `scene_of(...)` (static boxes, parts, arm joints)
    command(q, grip)     arm joint targets (7, rad) and the gripper (0 open .. 1 closed)
    advance(dt)          simulate dt seconds
    read() -> {"qpos9": [9], "tcp_pos": [3], "tcp_rot": 3x3, "objects": {name: {"pos", "quat" (w, x, y, z),
               "rot" (3x3), "linvel"}},
               "fingers_touch": {name: bool} or None}

`fingers_touch` says whether both fingers touch a part; without it a part counts as held when the gripper is
closed on about its width with its centre near the TCP. `MujocoBackend` is the reference: an `ExternalEnv` over it
runs the episode `SimEnv` runs, bit for bit (tests/test_bridge.py). `sim/scripts/isaac_env_server.py` has an Isaac
Lab backend, not run here (no GPU on this box).
"""

from __future__ import annotations

import math
from collections import deque

import mujoco
import numpy as np

from ..env import DT, ObjectState, SimEnv, TaskMonitor, grasp_geometry
from ..scene import SUBSTEPS


def scene_of(ref: SimEnv) -> dict:
    """The settled start of `ref`'s episode as plain data: what another simulator builds."""
    m, d, ids = ref.model, ref.data, ref.ids

    def quat(R) -> list[float]:
        q = np.zeros(4)
        mujoco.mju_mat2Quat(q, np.asarray(R, dtype=float).ravel())
        return q.tolist()                                   # w, x, y, z

    statics = []
    for g in range(m.ngeom):
        if (m.geom_type[g] == mujoco.mjtGeom.mjGEOM_BOX and m.body_weldid[m.geom_bodyid[g]] == 0
                and (m.geom_contype[g] or m.geom_conaffinity[g])):
            statics.append({"name": mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or f"geom{g}",
                            "half_size": m.geom_size[g].tolist(), "pos": d.geom_xpos[g].tolist(),
                            "quat": quat(d.geom_xmat[g]), "friction": float(m.geom_friction[g][0])})
    objects = []
    for o in ref.layout.objects:
        b, sp = ids.object_body[o.name], ref.spec(o.name)
        g = min(ids.object_geoms[o.name])
        objects.append({"name": o.name, "kind": sp.kind, "size": list(sp.size), "mass": float(m.body_mass[b]),
                        "friction": float(m.geom_friction[g][0]), "pos": d.xpos[b].tolist(), "quat": d.xquat[b].tolist(),
                        "rgba": list(sp.rgba)})
    return {"frame": "robot base: metres, z up, the table top at z = 0", "dt": DT, "qpos9": ref.qpos9().tolist(),
            "static_boxes": statics, "objects": objects, "latency_steps": ref.latency_steps}


class ExternalEnv:
    """The `SimEnv` interface the task code uses, over a `Backend`'s physics."""

    # Pure task logic: the same code as SimEnv's, on this object's state.
    gripper_yaw = SimEnv.gripper_yaw
    grasp_yaw = SimEnv.grasp_yaw
    target_point = SimEnv.target_point
    in_target = SimEnv.in_target
    final_tasks = SimEnv.final_tasks
    success = SimEnv.success
    step_ee = SimEnv.step_ee
    _resolve_yaw = SimEnv._resolve_yaw

    def __init__(self, program, seed: int, variation: dict | None, backend):
        ref = SimEnv(program, seed=seed, variation=variation)
        self.layout, self.ik, self.release_xy, self.variation = ref.layout, ref.ik, ref.release_xy, ref.variation
        self._specs = {o.name: ref.spec(o.name) for o in ref.layout.objects}
        self._start_xy, self._rest_z = dict(ref._start_xy), dict(ref._rest_z)
        self.latency_steps = ref.latency_steps
        self._ctrl_queue = deque((q.copy(), g) for q, g in ref._ctrl_queue)
        self.q_cmd, self.grip_cmd = ref.q_cmd.copy(), float(ref.grip_cmd)
        self.t, self.steps = ref.t, ref.steps
        self.backend = backend
        backend.load(scene_of(ref))
        self._s = backend.read()
        self.monitor = TaskMonitor(self)

    # ------------------------------------------------------------------ state
    def spec(self, name: str):
        return self._specs[name]

    def tcp_pos(self) -> np.ndarray:
        return np.array(self._s["tcp_pos"], dtype=float)

    def tcp_rot(self) -> np.ndarray:
        return np.array(self._s["tcp_rot"], dtype=float).reshape(3, 3)

    def qpos9(self) -> np.ndarray:
        return np.array(self._s["qpos9"], dtype=float)

    def finger_width(self) -> float:
        return float(np.sum(self.qpos9()[7:9]))

    def _rot(self, name: str) -> np.ndarray:
        return np.array(self._s["objects"][name]["rot"], dtype=float).reshape(3, 3)

    def object_state(self, name: str) -> ObjectState:
        o, R = self._s["objects"][name], self._rot(name)
        return ObjectState(np.array(o["pos"], dtype=float), np.array(o["quat"], dtype=float),
                           math.atan2(R[1, 0], R[0, 0]), bool(R[2, 2] > 0.9))

    def object_velocity(self, name: str) -> np.ndarray:
        return np.array(self._s["objects"][name]["linvel"], dtype=float)

    def rest_height(self, name: str) -> float:
        return self._rest_z.get(name, self.spec(name).half_height)

    def grasp_info(self, name: str):
        return grasp_geometry(self.spec(name), self._rot(name))

    def is_grasped(self, name: str) -> bool:
        touch = self._s.get("fingers_touch")
        if touch is not None:
            return bool(touch.get(name)) and self.grip_cmd > 0.5
        g = self.grasp_info(name)
        near = np.linalg.norm(self.object_state(name).pos - self.tcp_pos()) < max(0.03, g.half_z + 0.01)
        return self.grip_cmd > 0.5 and near and self.finger_width() < 2 * g.half_width + 0.01

    # ------------------------------------------------------------------ control
    def _advance(self) -> None:
        q, grip = self.q_cmd, self.grip_cmd
        if self.latency_steps > 0:
            self._ctrl_queue.append((self.q_cmd.copy(), float(self.grip_cmd)))
            q, grip = self._ctrl_queue.popleft()
        self.backend.command(q, grip)
        self.backend.advance(DT)
        self._s = self.backend.read()
        self.t += DT
        self.steps += 1
        self.monitor.update()


def external(backend_for):
    """`EpisodeEnv(spec, make_env=external(backend_for))`: each episode on `backend_for(program, seed, variation)`
    (a new backend, or one long-lived simulator that `load`s each episode's scene)."""
    def make_env(program, seed: int, variation: dict | None):
        return ExternalEnv(program, seed, variation, backend_for(program, seed, variation))
    return make_env


class MujocoBackend:
    """The reference backend: TT-Robotics' own MuJoCo scene, rebuilt for the episode `load` describes."""

    def __init__(self, program, seed: int, variation: dict | None):
        self.sim = SimEnv(program, seed=seed, variation=variation)

    def load(self, scene: dict) -> None:
        if not np.array_equal(self.sim.qpos9(), np.asarray(scene["qpos9"])):
            raise ValueError("this MuJoCo backend was built for another episode")

    def command(self, q, grip: float) -> None:
        d, ids = self.sim.data, self.sim.ids
        d.ctrl[ids.arm_act] = q
        d.ctrl[ids.grip_act] = 255.0 * (1.0 - float(np.clip(grip, 0.0, 1.0)))

    def advance(self, dt: float) -> None:
        if abs(dt - DT) > 1e-12:
            raise ValueError(f"the reference backend steps {DT:g} s, not {dt:g} s")
        for _ in range(SUBSTEPS):
            mujoco.mj_step(self.sim.model, self.sim.data)

    def read(self) -> dict:
        s, ids = self.sim, self.sim.ids
        objs = {o.name: {"pos": s.data.xpos[ids.object_body[o.name]].copy(),
                         "quat": s.data.xquat[ids.object_body[o.name]].copy(),
                         "rot": s.data.xmat[ids.object_body[o.name]].reshape(3, 3).copy(),
                         "linvel": s.object_velocity(o.name)} for o in s.layout.objects}
        return {"qpos9": s.qpos9(), "tcp_pos": s.tcp_pos(), "tcp_rot": s.tcp_rot(), "objects": objs,
                "fingers_touch": {o.name: all(s.contacts_with(o.name)) for o in s.layout.objects}}
