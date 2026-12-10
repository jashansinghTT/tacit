# Simulate: play a checkpoint, the env bridge, Isaac Sim

`tt robotics sim` runs a policy in a simulator. Today it plays a checkpoint of `tt robotics train` in the task's own
MuJoCo environment, measures it and films it, and checks an environment that another machine serves over
tt_rsl_rl's bridge (how Isaac Sim connects). Back to the [guide](GUIDE.md).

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

## A served policy in MuJoCo

Running a served policy (`tt robotics serve`) in a MuJoCo closed loop, as a smoke test, is the next step of `sim` and
is not in this release. Until then, check a served policy with `tt robotics check` and `bench`
([first-steps.md](first-steps.md)).

## Reference

### `tt robotics sim`

Run a policy in a simulator: play a trained checkpoint, measure it and film it.

`tt robotics sim [OPTIONS]`

| Option | What it does |
|---|---|
| `--checkpoint REF` | Play a checkpoint of `train`: a run id (`tr_…`), a run directory or a `model_<iteration>.pt` file. |
| `--task NAME` | The task of a checkpoint that is not in a run directory. |
| `--episodes N` | Episodes to measure (G1: robots; default 64). |
| `--seed N` | Seed of the measured episodes (default 0). |
| `--no-video` | Measure only; no video. |
| `--out DIR` | Directory for the video and the result (default: a new one under the data directory). |
| `--env tcp://HOST:5555` | Check an environment served over tt_rsl_rl's bridge: what it serves, random steps, the round trip. |
| `--steps N` | With `--env`: random steps to check (default 50). |
| `--json` | Print the result (SimResult) as JSON on stdout. |
