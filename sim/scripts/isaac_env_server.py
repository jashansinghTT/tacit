# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Serve a TT-Robotics task's episodes from Isaac Lab over TT-Robotics' ZeroMQ bridge.

NOT RUN: there is no GPU on the box this was written on (Tenstorrent Blackhole chips only), so the Isaac Lab
calls below have never executed. Everything on the TT-Robotics side (scene, IK and speed limit, latency, task monitor,
observation and its noise model, the bridge protocol) is `tt_robotics_sim.bridge.external`, tested bit for bit against
TT-Robotics' MuJoCo sim (sim/tests/test_external.py). What is new here is `IsaacLabBackend`, written against Isaac Lab
2.x (`isaaclab`, `isaaclab_assets`); check on a first run:

- the Franka hand frame matches TT-Robotics' (MuJoCo Menagerie) hand: z along the approach, y along the finger travel
  (`tt-robotics-sim sim check` prints the observation; a wrong yaw sign shows as a growing yaw error, obs[4]);
- finger targets of 0.04 m (open) to 0 (closed) per finger close on a part the way MuJoCo's tendon actuator does;
- there are no contact sensors, so a part counts as held when the gripper is closed on about its width with the
  part's centre near the TCP (ExternalEnv's rule without `fingers_touch`);
- the stage is rebuilt whenever the layout changes, which under the realistic preset is every episode (part sizes
  vary): fine for evaluation, slow for anything else; scaling the parts in place would be faster.

On a GPU host with Isaac Lab installed (and this repository's sim package: `pip install -e sim[serve]`):

    python sim/scripts/isaac_env_server.py --task task.json --endpoint tcp://0.0.0.0:5555
    tt-robotics-sim sim check --endpoint tcp://<gpu-host>:5555          # from anywhere, e.g. the TT-Robotics box

`task.json` is the skill's task (`tt tacit task init <skill> --out task.json`). The server speaks exactly the
protocol `tt-robotics sim serve` does, so `RemoteEnv`, `tt-robotics sim check` and `sim/scripts/isaac_eval_client.py` drive it.
"""

from __future__ import annotations

import argparse
import json
import sys
import time

import numpy as np

TABLE_HEIGHT = 0.76      # tt_robotics_sim.scene: the floor is at z = -0.76, the table top at z = 0, the robot base at 0


class IsaacLabBackend:
    """Isaac Lab physics for `tt_robotics_sim.bridge.external.ExternalEnv` (load / command / advance / read)."""

    def __init__(self, device: str = "cuda:0", physics_hz: int = 480):
        import isaaclab.sim as sim_utils

        self.su = sim_utils
        self.physics_dt = 1.0 / physics_hz
        self.sim = sim_utils.SimulationContext(sim_utils.SimulationCfg(dt=self.physics_dt, device=device))
        self.device = device
        self.key = None
        self.robot = None
        self.parts: dict = {}

    # ------------------------------------------------------------------ scene
    def _build(self, scene: dict) -> None:
        import isaaclab.sim as su
        from isaaclab.assets import Articulation, RigidObject, RigidObjectCfg
        from isaaclab_assets import FRANKA_PANDA_HIGH_PD_CFG

        su.GroundPlaneCfg().func("/World/ground", su.GroundPlaneCfg(), translation=(0.0, 0.0, -TABLE_HEIGHT))
        su.DomeLightCfg(intensity=2000.0).func("/World/light", su.DomeLightCfg(intensity=2000.0))
        for i, b in enumerate(scene["static_boxes"]):
            cfg = su.CuboidCfg(size=tuple(2 * h for h in b["half_size"]), collision_props=su.CollisionPropertiesCfg(),
                               physics_material=su.RigidBodyMaterialCfg(static_friction=b["friction"],
                                                                        dynamic_friction=b["friction"]))
            cfg.func(f"/World/static/box{i}", cfg, translation=tuple(b["pos"]), orientation=tuple(b["quat"]))
        self.robot = Articulation(FRANKA_PANDA_HIGH_PD_CFG.replace(prim_path="/World/Robot"))
        self.parts = {}
        for i, o in enumerate(scene["objects"]):
            common = {"rigid_props": su.RigidBodyPropertiesCfg(), "mass_props": su.MassPropertiesCfg(mass=o["mass"]),
                      "collision_props": su.CollisionPropertiesCfg(),
                      "physics_material": su.RigidBodyMaterialCfg(static_friction=o["friction"],
                                                                  dynamic_friction=o["friction"]),
                      "visual_material": su.PreviewSurfaceCfg(diffuse_color=tuple(o["rgba"][:3]))}
            spawn = (su.CuboidCfg(size=tuple(2 * h for h in o["size"]), **common) if o["kind"] == "box" else
                     su.CylinderCfg(radius=o["size"][0], height=2 * o["size"][1], axis="Z", **common))
            self.parts[o["name"]] = RigidObject(RigidObjectCfg(
                prim_path=f"/World/parts/part{i}", spawn=spawn,
                init_state=RigidObjectCfg.InitialStateCfg(pos=tuple(o["pos"]), rot=tuple(o["quat"]))))
        self.sim.reset()
        self.arm_ids, _ = self.robot.find_joints("panda_joint[1-7]")
        self.finger_ids, _ = self.robot.find_joints("panda_finger_joint.*")
        self.hand_idx = self.robot.find_bodies("panda_hand")[0][0]

    def load(self, scene: dict) -> None:
        import torch

        key = json.dumps([[o["kind"], o["size"]] for o in scene["objects"]] + [b["half_size"] for b in scene["static_boxes"]])
        if key != self.key:           # a new layout (another task, or sizes varied): rebuild the stage
            if self.key is not None:
                self._new_stage()
            self._build(scene)
            self.key = key
        q = torch.zeros((1, self.robot.num_joints), device=self.device)
        q[0, self.arm_ids] = torch.tensor(scene["qpos9"][:7], device=self.device)
        q[0, self.finger_ids] = torch.tensor(scene["qpos9"][7:9], device=self.device)
        self.robot.write_joint_state_to_sim(q, torch.zeros_like(q))
        self.robot.set_joint_position_target(q)
        for o in scene["objects"]:
            p = self.parts[o["name"]]
            p.write_root_pose_to_sim(torch.tensor([[*o["pos"], *o["quat"]]], device=self.device))
            p.write_root_velocity_to_sim(torch.zeros((1, 6), device=self.device))
        self.sim.step(render=False)
        self._update()

    def _new_stage(self) -> None:
        import omni.usd

        self.sim.clear_all_callbacks()
        self.sim.clear_instance()
        omni.usd.get_context().new_stage()
        self.sim = self.su.SimulationContext(self.su.SimulationCfg(dt=self.physics_dt, device=self.device))

    # ------------------------------------------------------------------ stepping
    def command(self, q, grip: float) -> None:
        import torch

        tgt = torch.zeros((1, self.robot.num_joints), device=self.device)
        tgt[0, self.arm_ids] = torch.tensor(np.asarray(q, dtype=np.float32), device=self.device)
        tgt[0, self.finger_ids] = 0.04 * (1.0 - float(np.clip(grip, 0.0, 1.0)))
        self.robot.set_joint_position_target(tgt)

    def _update(self) -> None:
        dt = self.sim.get_physics_dt()
        self.robot.update(dt)
        for p in self.parts.values():
            p.update(dt)

    def advance(self, dt: float) -> None:
        for _ in range(max(1, round(dt / self.sim.get_physics_dt()))):
            self.robot.write_data_to_sim()
            for p in self.parts.values():
                p.write_data_to_sim()
            self.sim.step(render=False)
            self._update()

    def read(self) -> dict:
        from isaaclab.utils.math import matrix_from_quat

        d = self.robot.data
        q = d.joint_pos[0]
        hand_R = matrix_from_quat(d.body_quat_w[0, self.hand_idx][None])[0].cpu().numpy().astype(float)
        hand_p = d.body_pos_w[0, self.hand_idx].cpu().numpy().astype(float)
        objects = {}
        for name, p in self.parts.items():
            quat = p.data.root_quat_w[0]
            objects[name] = {"pos": p.data.root_pos_w[0].cpu().numpy().astype(float),
                             "quat": quat.cpu().numpy().astype(float),
                             "rot": matrix_from_quat(quat[None])[0].cpu().numpy().astype(float),
                             "linvel": p.data.root_lin_vel_w[0].cpu().numpy().astype(float)}
        from tt_robotics_sim.scene import TCP_OFFSET
        return {"qpos9": np.concatenate([q[self.arm_ids].cpu().numpy(), q[self.finger_ids].cpu().numpy()]).astype(float),
                "tcp_pos": hand_p + hand_R @ np.array([0.0, 0.0, TCP_OFFSET]), "tcp_rot": hand_R,
                "objects": objects, "fingers_touch": None}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Serve a TT-Robotics task's episodes from Isaac Lab (NOT RUN: written "
                                             "without a GPU).")
    ap.add_argument("--task", required=True, help="task.json (tt tacit task init <skill> --out task.json)")
    ap.add_argument("--endpoint", default="tcp://0.0.0.0:5555")
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--gui", action="store_true", help="show the Isaac Sim window")
    args = ap.parse_args(argv)

    from isaaclab.app import AppLauncher  # must start before any other Isaac import

    app = AppLauncher(headless=not args.gui).app
    from tt_robotics_sim.bridge.env import EpisodeEnv
    from tt_robotics_sim.bridge.external import external
    from tt_robotics_sim.bridge.server import BridgeServer
    from tt_robotics_sim.task import load

    spec = load(args.task)
    backend = IsaacLabBackend(args.device)
    srv = BridgeServer(spec, args.endpoint, env=EpisodeEnv(spec, make_env=external(lambda *_: backend)))
    info = srv.env.info()
    print(json.dumps({"serving": srv.endpoint, "simulator": "isaaclab", "task_hash": info["task_hash"],
                      "observation": info["observation"]}), flush=True)
    t0 = time.time()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.close()
        print(json.dumps({"requests": srv.requests, "errors": srv.errors, "seconds": round(time.time() - t0, 1)}),
              file=sys.stderr)
        app.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
