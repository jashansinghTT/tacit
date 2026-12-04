# Sim card: the TT-Robotics Robot Lab simulation

What the numbers from `tt_robotics_sim` mean and where the simulation departs from a real robot. Every
success rate TT-Robotics reports comes from this simulation; none is a real-robot result.

**Engine: MuJoCo 4.0.1.** Every number in this card and in the robot evidence (M1, M2) was measured with it.
The installed package bounds it to the same major (`mujoco>=4.0,<5`) and `sim/uv.lock` pins 4.0.1, so the sim's
own tests run the engine the numbers came from (DECISIONS 36). Contact behaviour changes between MuJoCo majors;
re-measure before quoting numbers from another one.

## The scene

| Part | Model | Source |
|---|---|---|
| Robot | Franka Emika Panda with its parallel gripper, MuJoCo Menagerie `franka_emika_panda` (Apache-2.0), gravity compensated | `scene.py` |
| Control | 30 Hz joint position targets from IK on a top-down TCP pose, rate-limited to 2.4 rad/s per joint; 16 physics substeps (480 Hz) | `env.py`, `ik.py` |
| Parts | One primitive per object name: box 4 x 4 x 4 cm; slim box 3.2 x 9 x 2.8 cm (scissors, tools); cylinder 4 cm across, 6.4 cm tall (8.4 cm for bottles, cans; bolts and cups are cylinders). Mass 50 to 60 g, sliding friction 1.2 | `program.py` |
| Bins | Open boxes along the far edge (x = 0.64 m), 14 cm inside (fewer than 4 bins), walls 4.5 cm high | `program.py`, `scene.py` |
| Table | 1.03 x 1.24 m at z = 0, the robot base at the origin | `scene.py` |

Units: metres, radians, seconds; robot base frame, z up.

## Physics deviations from a real Panda (read these before trusting a number)

| Deviation | Value here | Real Panda / Menagerie | Why |
|---|---|---|---|
| Joint torque limits | 3x Menagerie's (261 / 36 Nm) | 87 / 12 Nm | Menagerie's servos saturate on about 12% of steps and stall in a limit cycle near the shoulder singularity |
| Gripper squeeze | position servo kp 600 (about 12 N) | Menagerie kp 100 (about 2 N); the real hand up to 70 N continuous | parts must survive fast moves without soft contacts letting the fingers sink in |
| Finger ridges | not collidable | ridged pads | the ridges trapped cylinders between them |
| Contacts | stiff (solref 0.005), elliptic cones, noslip | | grasps hold without slip creep |
| Parts | rigid primitives with uniform density | real parts, real meshes | the perception models' 3D output does not shape the scene yet |
| Sensors | joint positions exact; object poses from the observation model (below) | encoders, cameras and a perception stack | |
| Time | the controller waits for the simulation (no real-time pressure), except where a variation adds latency | real time | |

## What varies, per episode

`randomize.variation(spec, split, seed)` draws one variation per episode from the task spec, on its
own random stream (seed and split), so an episode is the same in a worker, in the parent and in a
replay. `SimEnv` applies it at reset and restores the nominal scene first.

| Variation | train, val, test_id | test_ood (held out) |
|---|---|---|
| Spawn region (part centres) | x 0.32 to 0.50, y -0.24 to 0.24 | a ring outside it: the region grown by 25% of its size on each side, clipped to reach (x 0.275 to 0.52, y -0.34 to 0.34), never inside the train region |
| Part size (all half sizes, and inertia) | x 0.85 to 1.15 | x 0.70 to 0.85 or 1.15 to 1.30 |
| Part mass | x 0.5 to 2.0 | as train |
| Part sliding friction | x 0.7 to 1.3 | x 0.5 (slippery) |
| Bin position | +-2 cm in x and y | as train |
| Arm start | +-0.1 rad per joint around home | as train |
| Control latency (command to actuator) | 0 or 1 control step (0 to 33 ms) | as train (below) |
| Part yaw | uniform | uniform |

Why latency is not in the held-out split: with 2 or more steps (67 ms and up) of command latency the
scripted expert itself completes only part of the held-out episodes within the time budget (sort2,
40 episodes each: 1 step 40/40, 1-2 steps 26/40, 2 steps 22/40, 2-3 steps 10/40; kit3 35, 26, 14 and
6 of 40). Its funnel controller overshoots and re-settles, so the time runs out on the second part.
A split the teacher cannot do measures the teacher, not the policy; latency beyond one step is a stress
test to run on purpose (`randomisation.ood.latency_steps`), not a default.

Not varied yet: lighting, camera pose and table texture (state-only datasets need none), distractor
parts, part shapes beyond the three primitives, joint friction and damping.

## Splits

Disjoint seed blocks (`task.py`): train `1,000,000 + 10,007 x dataset_seed + i` (datasets), val
`2,000,000 + i` (checkpoint selection only), test_id `3,000,000 + i` and test_ood `4,000,000 + i`
(reported, never used for selection). The v1 Robot Lab's trials (seeds 0 to N-1) are outside all of
them.

## What the policy sees

| Mode | Object poses | Phase and task index | Proprioception |
|---|---|---|---|
| `privileged` (v1; the oracle) | exact | the simulator's task monitor | exact |
| `noisy_state` (default) | position error N(0, 5 mm) per axis, yaw error N(0, 0.09 rad), 2 control steps (67 ms) late, 2% of readings dropped (the last one is held) | estimated from the perceived poses and the gripper: closed on something within 5 cm of the TCP and lifted means carrying; released inside the target bin means the task is done | exact |

The scripted expert that labels demonstrations always reads the true state (a privileged teacher);
DART noise in the executed commands teaches recoveries. That works for demonstrations, but not for
DAgger with `noisy_state`: there the expert corrects the student's own states by millimetres the
student cannot perceive, and fine-tuning on those labels made the policy worse every round (sort2:
50/50 on validation, then 35, 26, 12; with `privileged` observations a round keeps 50/50). DAgger
therefore keeps the better policy and stays off by default.

## What success means

An episode succeeds when the task monitor reaches `done` (every task's part released inside its
target) and every part rests in its final target at the end. The budget is 15 s per task plus 3 s.
Failures are classified as `timeout_pick`, `timeout_place`, `dropped` (off the table),
`wrong_place`, `incomplete`, `sim_error` (and `tracking`, `unreachable` for replay). Rates are
reported with Wilson 95% intervals; comparisons are paired on the same seeds (Newcombe interval,
exact McNemar). "Robot-ready" means the lower bound of the test_id interval is at least 80%.

## Not modelled, and what that means

- No camera images in the default datasets: policies are state-based and depend on a perception
  stack that `noisy_state` only approximates (Gaussian, unbiased, no occlusion or misdetection).
- No real-time loop: inference time does not cost control steps in simulation (the policy server's
  latency is measured separately, in deploy and soak).
- Contact and grasp physics are tuned for stability (above), so drops and slips are rarer than on
  hardware. Expect real success to be lower than any number here.
- Isaac Sim and real hardware are not run on this box (no GPU, no robot). `sim/scripts/isaac_env_server.py`
  and `isaac_eval_client.py` put TT-Robotics' task on Isaac Lab physics for a GPU host; they are **not run**.
  Their TT-Robotics side (`tt_robotics_sim.bridge.external`: scene, IK, latency, task monitor, observation) is tested
  bit for bit against this sim; the Isaac Lab backend itself has never executed.
- GR00T N1.7: the paired 50-episode baseline against TT-Robotics' policy and the open-loop action check are
  **not run: GR00T's bundle does not boot on this box (DECISIONS 37)**. The code path (`gr00t.py`, the `gr00t`
  runner mode) and its tests stay; the live tests are skipped.

## Other simulators and Watch

- The ZeroMQ bridge (`tt_robotics_sim.bridge`, `tt-robotics sim serve|check`) serves a task's episodes to an outside
  controller; a remote episode equals the in-process one bit for bit (float32 on both sides).
- "Watch trial N" re-runs an evaluated episode from its eval's `task.json`, split, seed and policy
  (`evaluate.episode_job`), the same job the evaluation ran, and compares the outcome with the episode's
  row in `episodes.csv` (DECISIONS 38). A batch-1 policy forward is bit-identical at 1, 2, 4 and 8 torch
  threads, so a replay in the app's process matches a worker's episode.

## Demonstrations from the expert's own motion (`--source human`)

`tt_robotics_sim.mimic` (MimicGen-style) cuts the expert's retargeted wrist path at the skill's steps into reach and
carry cycles, re-anchors one cycle per task onto each new scene's part and bin, keeps the expert's path shape in
between, and runs it with TT-Robotics' IK; only successes are kept. What comes from the person: the number of source
cycles and the shape and order of each reach and carry. What the generator adds as robot rules: the grasp yaw
(from the part), a vertical last 4 cm onto the part, a 2.5 cm clearance over other parts and bin walls, and the
scripted expert's speeds. Without the clearance the expert's low carries hit the vase's wall (3% generation
success); without the vertical pre-grasp, 79%.

On "Place flowers in a vase" (5 cycles from one video; realistic defaults: noisy observations, per-episode
variation, latency), through the app: 960 of 1,000 episodes generated (96.0%, 95% CI 94.6-97.0; the scripted
expert with DART noise keeps 91.1%), with 29% fewer frames per episode than the scripted expert's. A policy
trained on them (20k steps x 3 seeds) scores test_id 96/100 (90.2-98.4) and test_ood 62/100 (52.2-70.9); one
trained on the scripted dataset scores 96/100 and 57/100. Paired on the same seeds, human minus scripted: test_id
+0 points (-6.4 to +6.4), test_ood +5 points (-8.4 to +18.2, McNemar p 0.56): no measurable difference. These
generated episodes carry no DART noise (no recoveries to learn from). A skill whose steps do not line up with its
program (one step per pick-and-place task, or one cycle per step for a one-task program) is refused.

## The expert's own demonstration (research S0)

`tt_robotics_sim.datasets.human` exports a processed skill's hands, gaze, detections and steps as LeRobot
(v3.0, v2.1) and ROS 2 MCAP, never the video, only with the expert's consent to motion data. It is the
perception models' output, unsmoothed: on "Place flowers in a vase" (445 frames at 10 fps) the right wrist
moves a median 1.8 cm between consecutive tracked frames (95th percentile 6.3 cm, max 14.8 cm), much of it
estimation jitter from one camera. Positions are in the skill's twin frame, whose metres come from a
single-camera depth estimate.
