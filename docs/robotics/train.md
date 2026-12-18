# Train a task: from the task list to a checkpoint

`tt robotics train` trains a reinforcement-learning policy with [tt_rsl_rl](https://github.com/changh95/tt_rsl_rl):
rsl_rl's PPO with the policy and its updates on a Blackhole chip through TTNN, or upstream rsl_rl on the CPU as the
reference. The environments always run on the CPU. Each run keeps its checkpoints, metrics and log, and
`tt robotics sim --checkpoint` plays the result ([sim.md](sim.md)). Back to the [guide](GUIDE.md).

The output below is real, from a QuietBox 2 on 2026-12-10.

## 1. Pick a task

```console
$ tt robotics train --list
Training tasks (tt_rsl_rl 69b06dc, https://github.com/changh95/tt_rsl_rl):
  cartpole    Cart-pole · 1024 envs × 24 steps × 100 iterations
              trained: return 500 (the maximum); upstream PPO on the CPU: about 20 s
  pendulum    Pendulum swing-up · 1024 envs × 32 steps × 200 iterations
              trained: return about -152; upstream PPO on the CPU: about 50 s
  tracking12  12-joint tracking · 2048 envs × 24 steps × 300 iterations
              trained: return about 191; upstream PPO on the CPU: about 230 s
  g1-walk     Unitree G1 walks on command · 4096 envs × 24 steps × 1500 iterations
              trained: walks at 0.39 and 0.78 m/s when asked for 0.4 and 0.8; 1.35 s per iteration on one chip, 3.9 s with upstream PPO on the CPU (tt_rsl_rl's run: 28 min on 8 chips)
  remote      An environment served over tt_rsl_rl's bridge · size and configuration from the server (--env tcp://HOST:5555)
              trained: tt_rsl_rl's loopback check: tracking12 over the bridge trains exactly as in process (83 s vs 77 s for 300 iterations on one chip)
   installed: nothing yet (the first run installs it) · ~/.tt-robotics/tools/tt_rsl_rl
   Train one: tt robotics train cartpole   (on the CPU: --backend cpu)
```

Each line says what a trained run looks like, so you know when yours worked. tt_rsl_rl is not part of TT-Robotics:
the first run installs it at a pinned commit, into its own Python environment in your TT-Robotics home (`--setup`
installs it without training). A CPU run needs the checkout, torch (CPU) and rsl_rl; a chip run also needs the `ttnn`
wheel, the sfpi compiler and a container image; playback adds MuJoCo and a video encoder. Each part is installed
once, the first time a run needs it.

## 2. Train it on the CPU

```console
$ tt robotics train cartpole --backend cpu
 ✓ Fetch tt_rsl_rl 69b06dc  0.9s
 ✓ Create its Python 3.12 environment
 ✓ Install torch 2.11 (CPU) and rsl_rl  0.8s
Training cartpole on the CPU (upstream rsl_rl PPO, 8 threads): 1024 envs × 24 steps × 100 iterations, seed 0
   run tr_20261210-215049-cartpole · ~/.tt-robotics/data/train/tr_20261210-215049-cartpole
   iteration 1/100 · reward 22.1 · 3.7s
   …
   iteration 60/100 · reward 361.9 · 11.7s
   iteration 70/100 · reward 500.0 · 13.6s
   iteration 80/100 · reward 500.0 · 15.1s
   iteration 90/100 · reward 500.0 · 17.9s
   iteration 100/100 · reward 500.0 · 19.7s
 ✓ Trained cartpole  100/100 iterations · reward 500.0  20.3s
   checkpoint  ~/.tt-robotics/data/train/tr_20261210-215049-cartpole/model_99.pt
   log         ~/.tt-robotics/data/train/tr_20261210-215049-cartpole/train.log
```

The return reached 500, the maximum, as `--list` said it should. (The install lines took seconds here because the
packages were already in this machine's download cache; on a fresh machine the first install downloads torch and
takes as long as your link needs.)

The run directory holds everything about the run:

```console
$ ls ~/.tt-robotics/data/train/tr_20261210-215049-cartpole
config.json  git  job.json  metrics.csv  model_0.pt  model_25.pt  model_50.pt  model_75.pt  model_99.pt  run.json  train.log
```

`model_<iteration>.pt` are the checkpoints (every `save_every` iterations and the last), `metrics.csv` one row per
iteration, `run.json` the run's record (what `--json` prints), `job.json` the job that reproduces it.

## 3. Train it on a chip

Without `--backend cpu`, a run takes the first free chip (or the ones `--chips` names) and trains there. This is
cart-pole on chip 3 of the same box:

```console
$ tt robotics train cartpole --chips 3 --json
Training cartpole on 1 Blackhole chip (3; tt_rsl_rl TTPPO, mesh 1x1): 1024 envs × 24 steps × 100 iterations, seed 0
   run tr_20261210-191152-cartpole · ~/.tt-robotics/data/train/tr_20261210-191152-cartpole
  (live) iteration 1/100 · reward 22.1 · 35.9s
  (live) iteration 2/100 · reward 28.3 · 36.0s
  (live) iteration 25/100 · reward 325.6 · 38.6s
  (live) iteration 50/100 · reward 253.0 · 41.4s
  (live) iteration 75/100 · reward 500.0 · 44.0s
  (live) iteration 100/100 · reward 500.0 · 46.6s
 ✓ Trained cartpole  100/100 iterations · reward 500.0  47.6s
   checkpoint  ~/.tt-robotics/data/train/tr_20261210-191152-cartpole/model_99.pt
   log         ~/.tt-robotics/data/train/tr_20261210-191152-cartpole/train.log
```

(With `--json`, progress lines are marked `(live)` and the run's record goes to stdout.) The first iteration took 36
seconds: opening the chip and compiling its kernels, once, into the tool's cache; the next run's first iteration
took about a second. Then about 0.1 s per iteration.

How a chip run behaves:

- **Only free chips.** A chip that a served model, another run or any other process holds is refused before anything
  starts, naming the holder (to borrow a served model's chip, see `--take-chips` below). Nothing in TT-Robotics opens a chip to find out: holders come from the driver's process
  lists and Docker.

  ```console
  $ tt robotics train cartpole --chips 0
  ╭─ ✗ Chip 0 is in use ───────────────────────────────────────────────────╮
  │                                                                        │
  │  chip 0: tt-model-cohost-vision-p150 (model cohost-vision)             │
  │  Nothing was started; a run never opens a chip someone else holds.     │
  │  → Train on the CPU instead: tt robotics train cartpole --backend cpu  │
  │  → See who holds what: tt robotics status                              │
  │                                                                        │
  ╰────────────────────────────────────────────────────────────────────────╯
  ```

- **Its own chips only.** The trainer runs in a container that is given only its chips; the others do not exist
  inside it.
- **Ctrl-C** stops after the current iteration and saves a checkpoint (`○ Stopped pendulum  33/200 iterations`, exit
  130); a second Ctrl-C stops at once. The chip is free again and no container is left.
- **One chip.** On a QuietBox 2, two- and four-chip runs do not open with tt-metal 0.81.1: this box's motherboard is
  unknown to tt-metal and no 2- or 4-chip mesh can be placed (the failure is in section 4). One chip runs every task.

## 4. Borrow chips that serve models: `--take-chips`

When every chip serves something, `--take-chips` lends chips to one run: it stops the models tt serves on the chips
you name, trains, and serves exactly those models again (same model, profile, chips and port) when the run ends,
also after a failure or Ctrl-C. **It stops served models**: anything that calls them is cut off until they are back,
so tell the people who use them first. It needs `--chips`, and it refuses, before anything stops, a chip that a
process tt does not serve holds, and a model another user served (its container runs as them: ask them instead). This is chips 0 and 1 of this box, with the reference app's vision and speech
co-hosts on them:

```console
$ tt robotics train cartpole --chips 0,1 --take-chips
Training cartpole on 2 Blackhole chips (0, 1; tt_rsl_rl TTPPO, mesh 1x2): 1024 envs × 24 steps × 100 iterations, seed 0
   run tr_20261210-210554-cartpole · ~/.tt-robotics/data/train/tr_20261210-210554-cartpole
Taking chips 0, 1: stopping jashansinghTT/cohost-speech-blackhole, tt-robotics/cohost-vision; they are served again when the run ends
   restore record ~/.tt-robotics/data/train/take-chips/tr_20261210-210554-cartpole.json (if this run is killed: tt robotics train --restore)
 ✓ Stopped jashansinghTT/cohost-speech-blackhole  chip 1, port 21010 · tt model stop jashansinghTT/cohost-speech-blackhole  4.0s
 ✓ Stopped tt-robotics/cohost-vision  chip 0, port 21000 · tt model stop ~/.tt-robotics/build/cohost-vision/tt_kernel_manifest.json  4.2s
Serving the models this run stopped again
   serving speech, vision again: tt robotics serve --stack reference (these instances only)
 ✓ Served speech again  chip 1, port 21010  1m 44s
 ✓ Served vision again  chip 0, port 21000  1m 44s
 ✗ Training cartpole failed  0/100 iterations · reward –  2m 02s
╭─ ✗ Training cartpole failed ─────────────────────────────────────────────────╮
│                                                                              │
│  TT_FATAL @                                                                  │
│  /project/tt_metal/fabric/physical_grouping_descriptor_matching.cpp:3043:    │
│  mesh_groupings != nullptr                                                   │
│  info:                                                                       │
│  Internal error: SAT placement: mesh 'M0' (mesh 0) has no grouping in the    │
│  provided valid-groupings map                                                │
│  …                                                                           │
│  No checkpoint was saved.                                                    │
```

The training itself failed, because two-chip meshes do not open on this board (below), and both co-hosts were served
again anyway, on the same chips and ports, in under two minutes. A restore record is written before anything stops.

If something else grabs the freed chips before the restore, the run ends with a card that says so and keeps the
record. That happened here with all four chips, when a process outside TT-Robotics opened them the moment the run
let go:

```console
$ tt robotics train cartpole --chips 0,1,2,3 --take-chips
   …
 ✓ Stopped changh95/xvla-base-p150  chip 3, port 20000 · tt model stop changh95/xvla-base-p150  3.3s
Serving the models this run stopped again
 ✗ changh95/xvla-base-p150 was not served again  chip 3, port 20000  21.2s
 ✗ speech was not served again  chip 1, port 21010
 ✗ vision was not served again  chip 0, port 21000
 ✗ llm was not served again  chip 2, port 21020
╭─ ✗ jashansinghTT/cohost-speech-blackhole, tt-robotics/cohost-vision, jashans─╮
│                                                                              │
│  tt-robotics/cohost-vision (chip 0, port 21000): vision, speech, llm did     │
│  not come up: vision: chip(s) [0] are already taken by a running server —    │
│  …                                                                           │
│  The restore record stays:                                                   │
│  ~/.tt-robotics/data/train/take-chips/tr_20261210-211351-cartpole.json       │
│  → Try again: tt robotics train --restore                                    │
```

Once the other process had let go, `train --restore` served again what was still missing and named what was already
back:

```console
$ tt robotics train --restore
Run tr_20261210-211351-cartpole took chips 0, 1, 2, 3 at 2026-12-10T21:13:52Z and could not serve every model again
 ○ jashansinghTT/cohost-speech-blackhole is running again  chip 1, port 21010 · tt-model-cohost-speech-blackhole-p150.speech
 ○ changh95/xvla-base-p150 is running again  chip 3, port 20000 · tt-model-xvla-base-p150-default
   serving vision, llm again: tt robotics serve --stack reference (these instances only)
 ✓ Served vision again  chip 0, port 21000  3m 44s
 ✓ Served llm again  chip 2, port 21020  3m 44s
Run tr_20261210-211351-cartpole: every model it stopped is served again
```

Afterwards all nine models answered on the same chips, ports, profiles and container names as before the run. With
no record pending, `tt robotics train --restore` says `Nothing to restore: every model a --take-chips run stopped is
served again.` and exits 0. A
lock keeps other TT-Robotics runs off claimed chips, but not other tools, which is why the record and `--restore`
exist.

## What it gives on a QuietBox 2

From the runs on 2026-12-10 (one chip, a host shared with other work, so upper bounds):

| Task | On chip 3 | On the CPU (8 threads) | Result |
|---|---|---|---|
| cartpole | 0.11-0.29 s per iteration | 0.10-0.17 s | return 500 (the maximum) |
| pendulum | 0.13 s | 0.15 s | return -139 (about -150 is solved) |
| tracking12 | 0.26 s | 1.35 s (5.2x slower) | return 192.6 after 300 iterations |
| g1-walk (Unitree G1, 4096 robots in MuJoCo) | 2.48 s | 11.6 s (4.7x slower) | 30 iterations run; a full 1500 would take about an hour on one chip |

The chip pays off for the larger networks (tracking12, the G1); cart-pole and pendulum are too small, and the host
side dominates either way.

## A training job file

Every run writes `job.json`, and `--job FILE` runs one (options on the command line override it); `--json` prints
the run's record with the job in it:

```json
{"kind": "train", "inputs": {"task": "tracking12", "config": {"backend": "cpu", "iterations": 5}}, "target": "local",
 "outputs": {"checkpoint": "…/data/train/tr_20261210-215210-tracking12/model_4.pt"}}
```

`config` takes `backend`, `chips`, `iterations`, `envs`, `steps`, `seed`, `save_every`, `threads`, `env` and
`take_chips`; an unknown key is a usage error (exit 2), and a `target` other than `local` exit 7.

## Train an environment on another machine

`--env tcp://HOST:5555` trains an environment that another machine serves over tt_rsl_rl's bridge, for example Isaac
Lab on a GPU host: the environment steps there, PPO runs here on a chip or the CPU. [sim.md](sim.md#isaac-sim-over-the-env-bridge)
has the runbook and a loopback run.

## Reference

### `tt robotics train`

Train a task with tt_rsl_rl on this box's chips (or on the CPU) and save a checkpoint.

`tt robotics train [OPTIONS] [TASK]`. TASK is one of `--list`: cartpole, pendulum, tracking12, g1-walk, remote.

| Option | What it does |
|---|---|
| `--list` | List the tasks and what a trained run looks like, then exit. |
| `--backend tt\|cpu` | `tt`: PPO on Blackhole chips (default). `cpu`: upstream rsl_rl PPO on the CPU, the reference. |
| `--chips LIST` | Chips to train on, e.g. `3` or `2,3` (default: free chips). |
| `--iterations N` | Training iterations (default: the task's). |
| `--envs N` | Environments simulated in parallel (default: the task's). |
| `--seed N` | Random seed (default 0). |
| `--out DIR` | Directory for checkpoints, metrics and the log (default: a new run directory under the data directory). |
| `--job FILE` | Run a job file; options given here override it. |
| `--env tcp://HOST:5555` | Train an environment served over tt_rsl_rl's bridge (the `remote` task). |
| `--take-chips` | Stop the models served on `--chips` for the run and serve them again when it ends (same model, profile, chips, port). |
| `--restore` | Serve again the models a killed `--take-chips` run stopped, then exit. |
| `--setup` | Install tt_rsl_rl (what TASK needs, or everything) and exit. |
| `--json` | Print the run's record (TrainRun) as JSON on stdout. |
