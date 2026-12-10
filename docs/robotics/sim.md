# Simulate: a served policy in a closed loop, a checkpoint, Isaac Sim

`tt robotics sim` runs a policy in a simulator. It drives a simulated arm in MuJoCo with a policy you serve, in a
closed loop; it plays a checkpoint of `tt robotics train` in the task's own MuJoCo environment, measures it and films
it; and it checks an environment that another machine serves over tt_rsl_rl's bridge (how Isaac Sim connects). Back
to the [guide](GUIDE.md).

**A simulation is not a robot.** A closed loop in MuJoCo shows that the policy runs and what it does there; it
reports task success only when the task has a check, and says which check it used.

The output below is real, from a QuietBox 2 on 2026-12-10.

## Play a trained checkpoint in MuJoCo

After [train.md](train.md)'s cart-pole run:

```console
$ tt robotics sim --checkpoint tr_20261210-215049-cartpole
 ✓ Install MuJoCo, the video encoder and pyzmq
 ✓ Played cartpole (model_99.pt) on the CPU: the policy with torch, in tt_rsl_rl's cartpole environment  4.7s
   64 episodes: return 500.0 on average (min 500.0, max 500.0), length 500.0 of 500 steps
   task check: 64/64 — the pole stays up for the whole 500-step episode
   video   ~/.tt-robotics/data/sim/sim_20261210-215130-cartpole/cartpole.mp4
   result  ~/.tt-robotics/data/sim/sim_20261210-215130-cartpole/result.json
```

The trained policy kept the pole up in 64 of 64 new episodes (seed 0 by default, `--seed` for others), and the video
is an MP4 you can open anywhere (the web UI plays it on the Train page). `--checkpoint` takes a run id, a run
directory or a `model_<iteration>.pt` file (with `--task` when the file is not in a run directory). `--episodes`
sets how many episodes to measure (for the G1, how many robots), `--no-video` skips the film, `--out` picks the
directory, and `--json` prints the result:

```console
$ tt robotics sim --checkpoint tr_20261210-215049-cartpole --episodes 8 --no-video --json
{"kind": "checkpoint", "task": "cartpole", "where": "the CPU: the policy with torch, in tt_rsl_rl's cartpole environment",
 "episodes": 8, "state": "done", "check": {"rule": "the pole stays up for the whole 500-step episode", "passed": 8, "of": 8},
 "video": null, "metrics": {"episodes": 8, "steps_per_episode": 500, "mean_return": 500.0, "min_return": 500.0,
 "max_return": 500.0, "mean_length": 500.0, "failed": 0}, …}
```

(Wrapped and cut here.) Playback runs the policy with torch on the CPU, whichever backend trained it: `where` says so.

## Isaac Sim over the env bridge

Isaac Sim and Isaac Lab need an NVIDIA GPU, which a QuietBox 2 does not have. They connect over tt_rsl_rl's env
bridge (ZeroMQ): the environment steps on the GPU host, and PPO runs on this box, on a chip or the CPU.

**What you need on the GPU host:** Isaac Lab (an NVIDIA RTX-class GPU and the driver NVIDIA lists for Isaac Sim), an
Isaac Lab version whose training configuration is rsl_rl 5.x, `pip install pyzmq` in Isaac Lab's Python, a clone of
tt_rsl_rl (only its `rsl_rl_tt/bridge/` and `scripts/isaac_env_server.py` are used), and TCP port 5555 reachable from
the QuietBox (or an SSH tunnel).

**Then:**

```console
gpu-host$ ./isaaclab.sh -p tt_rsl_rl/scripts/isaac_env_server.py --task Isaac-Cartpole-v0 --num_envs 4096 --headless --endpoint tcp://*:5555
$ tt robotics sim --env tcp://GPU_HOST:5555                  # what it serves, random steps, the round trip
$ tt robotics train --env tcp://GPU_HOST:5555 --chips 3      # PPO on chip 3 against the remote environment
```

**Not run on this box** (no GPU). What did run here is the same bridge on loopback: tt_rsl_rl's server in its
loopback mode (`isaac_env_server.py --local-env tracking12`, from the tool TT-Robotics installed) on
`tcp://127.0.0.1:21059`:

```console
$ tt robotics sim --env tcp://127.0.0.1:21059 --steps 50
 ✓ The environment at tcp://127.0.0.1:21059 answers  1.7s
   2048 environments, 12 actions, observation groups policy (36,), privileged (48,)
   50 random steps: round trip 1.72 ms (p95 4.89), 812.9 kB per step
   the server sent an rsl_rl 5.x training configuration: ready for `train --env`
   result  ~/.tt-robotics/data/sim/sim_20261210-215237-bridge/result.json

$ tt robotics train --env tcp://127.0.0.1:21059 --backend cpu --iterations 10
Training the environment at tcp://127.0.0.1:21059 on the CPU (upstream rsl_rl PPO, 8 threads): 10 iterations, seed 0 (its size and configuration come from the server)
   run tr_20261210-215239-remote · ~/.tt-robotics/data/train/tr_20261210-215239-remote
   iteration 1/10 · reward 3.0 · 1.9s
   …
   iteration 10/10 · reward 11.5 · 8.6s
 ✓ Trained remote  10/10 iterations · reward 11.5  9.3s
   checkpoint  ~/.tt-robotics/data/train/tr_20261210-215239-remote/model_9.pt
```

Over a network, the bytes per step (here 813 kB for 2048 environments) and the round trip set the pace. The same
loopback on chip 3 trained at 0.29 s per iteration against 0.80 s on the CPU. When nothing answers, `sim --env` says
so after 30 s and points at the server:

```console
$ tt robotics sim --env tcp://127.0.0.1:5599 --steps 5
 ✗ Check the environment at tcp://127.0.0.1:5599  31.8s
╭─ ✗ The environment at tcp://127.0.0.1:5599 did not pass ────────────────────────────────────────────────╮
│                                                                                                        │
│  no reply to 'info' from the environment server at tcp://127.0.0.1:5599 within 30 s                    │
│  …                                                                                                     │
│  → Is the server running there? tt_rsl_rl's scripts/isaac_env_server.py                                │
│  → Read the log: less ~/.tt-robotics/data/sim/sim_20261210-215138-bridge/sim.log                       │
│                                                                                                        │
╰────────────────────────────────────────────────────────────────────────────────────────────────────────╯
```

## A served policy in a closed loop

`tt robotics sim MODEL` puts a served policy in charge of the Robot Lab's simulated arm (a Franka Panda in MuJoCo):
every few control steps it sends the policy an observation built from the scene, in the shape the policy's `/info`
asks for (cameras, frame history, state groups), and applies the actions it returns. Nothing in it is specific to
one model; a policy that needs what the scene cannot give is refused before anything runs.

Here the policy is TT-Robotics' CPU reference server, which follows the [policy-server contract](../POLICY-SERVER.md)
and serves a small behaviour-cloning policy trained in the reference app's Robot Lab. The reference app writes one for
every training run of a skill (`tt robotics demo run SKILL`, or `demo train DATASET`) as
`<home>/data/skills/<skill>/robot/runs/<run>/best.pt`; this one is a copy of such a file. (No reference-app run yet?
The checkpoint you trained in [train.md](train.md) plays in its own simulator with `--checkpoint`, above; it is not a
policy server.) The server runs on the host CPU and says so; it is not a Tenstorrent bundle. Start it with the Python
that TT-Robotics is installed in (`~/.local/share/tenstorrent/tools/tt-robotics/bin/python` under tt,
`.venv/bin/python` in a checkout):

```console
$ python -m tt_robotics_sim.serve --policy best.pt --port 21060 &
$ tt robotics spec http://127.0.0.1:21060
tt-robotics-reference  http://127.0.0.1:21060
  TT-Robotics reference policy (CPU)

Cameras: none (state only)

State (25 values)
  obs   25  privileged simulator state in the robot base frame: tcp_x, tcp_y, tcp_z, finger_width, yaw_to_goal, goal_dx, goal_dy, goal_dz, target_dx, target_dy, target_dz, part_half_z, part_half_width, gripper_command, phase_pick, phase_place, phase_done, task_0, task_1, task_2, task_3, task_4, task_5, task_6, task_7

Instruction
  free text

Actions (10 per chunk, 0.33 s at 30 Hz)
  tcp_delta    3  metres, target minus current TCP, robot base frame
  yaw_delta    1  radians, gripper yaw goal minus current yaw
  gripper      1  probability of closing (close above 0.5)
  …
```

Then the closed loop:

```console
$ tt robotics sim http://127.0.0.1:21060
 ✓ Ran TT-Robotics reference policy (CPU) in the Robot Lab's scene for 1 episode  4.7s
   episode 0: 540/540 control steps (18.0 s simulated), 108 queries (client p50 1.4 ms, server 0.4, device 0.3), 0 holds
   a smoke test: no task check, so no task success (add --task-check to measure it)
   video   ~/.tt-robotics/data/sim/sim_20261210-222402-tt-robotics-reference/tt-robotics-reference.mp4
   result  ~/.tt-robotics/data/sim/sim_20261210-222402-tt-robotics-reference/result.json
```

The whole episode ran: 540 control steps at 30 Hz (18 s of simulated time), 108 queries to the policy (one every 5
steps, pipelined so the arm never waits), every one answered, no holds (steps where the arm had to stand still
waiting for actions). Without `--task-check` this is a **smoke test**: the policy ran the arm through the whole
episode, and nothing is claimed about the task. With it, the program's own check decides:

```console
$ tt robotics sim http://127.0.0.1:21060 --task-check --episodes 2 --no-video
 ✓ Ran TT-Robotics reference policy (CPU) in the Robot Lab's scene for 2 episodes  1.2s
   episode 0: 540/540 control steps (18.0 s simulated), 108 queries (client p50 0.5 ms, server 0.1, device 0.1), 0 holds
   task check: 1/1 objects in their targets — done
   episode 1: 540/540 control steps (18.0 s simulated), 108 queries (client p50 0.5 ms, server 0.1, device 0.1), 0 holds
   task check: 1/1 objects in their targets — done
   result  ~/.tt-robotics/data/sim/sim_20261210-222407-tt-robotics-reference/result.json
```

`--seconds` shortens each episode, `--requery N` sets the actions between queries (default half a chunk, at most 8),
`--sync` waits for each answer instead of pipelining, and `--json` prints the result, which says `"smoke_test": true`
and `"check": null` when no task check was asked for. MODEL is a URL, a name from `tt robotics status` or a Hub id;
with one policy running it can be left out.

A policy the scene cannot feed is refused, with what it needs and what the scene has, and nothing is sent to it.
X-VLA's base checkpoint takes 8 state values and returns 20 raw model-space action values, which no simulated arm
here can apply:

```console
$ tt robotics sim xvla-base-p150
 ✗ Run xvla-base-p150 in the Robot Lab's scene  1.0s
╭─ ✗ xvla-base-p150 needs what the simulated scene cannot give ────────────────────────────────────────────────────────╮
│                                                                                                                      │
│  state group 'state' of width 8: the scene supplies joint_position (7), gripper_position (1), eef_9d (9), obs (25);  │
│  action groups {'actions': 20}: the scene applies joint_position (7) [+ gripper_position (1)] or tcp_delta (3) +     │
│  yaw_delta (1) + gripper (1)                                                                                         │
│  Nothing ran.                                                                                                        │
│  → See what it takes: tt robotics spec xvla-base-p150                                                                │
│                                                                                                                      │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
$ echo $?
7
```

The scene also supplies the DROID-style inputs GR00T N1.7 asks for (the loop was tested against a fake GR00T server),
so a GR00T bundle can be driven here the day one serves on this box; today they stall at load.

## Reference

### `tt robotics sim`

Run a policy in a simulator: a served policy in a closed loop, or a trained checkpoint; measure it, film it.

`tt robotics sim [OPTIONS] [MODEL]`. MODEL is a served policy: a name from `tt robotics status`, a Hub id or a URL
(default: the one policy that runs). Or play a checkpoint with `--checkpoint`, or check a bridge with `--env`.

| Option | What it does |
|---|---|
| `--checkpoint REF` | Play a checkpoint of `train`: a run id (`tr_…`), a run directory or a `model_<iteration>.pt` file. |
| `--task NAME` | The task of a checkpoint that is not in a run directory. |
| `--episodes N` | Episodes (default: 1 with a served policy, 64 for a checkpoint; G1: robots). |
| `--seconds S` | A served policy: seconds per episode (default: the whole episode). |
| `--task-check` | A served policy: say whether the program's tasks were done (without it the loop is a smoke test). |
| `--requery N` | A served policy: actions between queries (default: half its chunk, at most 8). |
| `--sync` | A served policy: wait for each answer instead of pipelining. |
| `--seed N` | Seed of the first episode (default 0). |
| `--no-video` | Measure only; no video. |
| `--out DIR` | Directory for the video and the result (default: a new one under the data directory). |
| `--env tcp://HOST:5555` | Check an environment served over tt_rsl_rl's bridge: what it serves, random steps, the round trip. |
| `--steps N` | With `--env`: random steps to check (default 50). |
| `--json` | Print the result (SimResult) as JSON on stdout. |
