# `tt robotics`: the guide

`tt robotics` serves robot policies on the Blackhole chips of a Tenstorrent QuietBox 2, tells you exactly what a
served policy takes and returns, checks and benchmarks it, trains reinforcement-learning policies on the chips, runs
policies in a simulator, and checks your robot recordings against a policy. It is for a developer connecting a real
robot or simulator to a policy. If you only want to see what the chips can do together, start the reference app
instead ([demo.md](demo.md)).

## Before you start

- A QuietBox 2 (four Blackhole chips on two p300c cards) with Docker and the Tenstorrent driver, or another Blackhole
  machine (the policies in the catalog are built for one p150-class chip).
- Tenstorrent's `tt` CLI with the `robotics` command (`tt --help` lists it). The first `tt robotics …` installs
  TT-Robotics as a tt tool, once per version (about 2 GB on disk), and says so:

  ```
  ○ Installing TT-Robotics for its first use (once per version, about 2 GB on disk)…
  ```

- Until a tt-cli release includes the `robotics` command (it is ready but not released yet), install TT-Robotics
  from a checkout of this repository ([CONTRIBUTING.md](../../CONTRIBUTING.md) has the steps) and type
  `.venv/bin/tt-robotics` in the checkout wherever this guide says `tt robotics`. It is the same program;
  `tt robotics` only forwards to it. One difference: from a checkout it keeps its state in the checkout (`data/`),
  not in `~/.tt-robotics` (`.venv/bin/tt-robotics home` says which).

## Start here: `tt robotics`

`tt robotics` on its own says what this box runs, where the web app is, and three commands to try next:

```console
$ tt robotics
TT-Robotics 2.1.0b1 (15b5f50) · robot policies on Tenstorrent

Running on this box
  chip 0  vision          HaMeR, Gaze-LLE, RF-DETR, VGGT-1B          reference app
  chip 1  speech          Whisper large-v3, S2 Pro, MiniMax Music 3  reference app
  chip 2  llm             jashansinghTT/gpt-oss-20b-blackhole-fast   reference app
  chip 3  xvla-base-p150  changh95/xvla-base-p150                    policy
  Free chips: none · health and endpoints: tt robotics status

Web app
  http://127.0.0.1:8710
  From your laptop: ssh -L 8710:127.0.0.1:8710 you@192.0.2.10, then open http://127.0.0.1:8710

Try
  tt robotics spec xvla-base-p150   what the policy takes and returns
  tt robotics check xvla-base-p150  send it its demo request and check the answer
  tt robotics bench xvla-base-p150  measure its latency

Every command: tt robotics --help
```

It opens no chip and reaches no network: it reads what `tt robotics status` reads. The `ssh -L` line appears when you
are logged in over SSH, with your own user and host in it: run it on your laptop, then open the address there. If the
app that answers belongs to another home, a line under its address says so and names `tt robotics ui --replace`; if
an old `~/.tacit` is here, a line under the version names `tt robotics home`
([the home](demo.md#the-home-which-one-which-app)). The three commands follow what runs (here a policy, so the
Integrate stage); on an idle box they start with `list` and `serve`. `tt robotics --json` prints the same as one
document, and `tt robotics --help` lists every command.

## The stages, in the order you use them

| Stage | Commands | What for |
|---|---|---|
| Run | `list`, `serve`, `status`, `stop`, `logs` | Find a policy, serve it on a chip, see what runs and stop it. `serve --stack` serves several models from one file. |
| Integrate | `spec`, `check`, `bench` | What the policy needs (cameras, frames, state, actions, horizon), one checked request, and the latency and control rate it sustains. |
| Train | `train` | Train an RL task with tt_rsl_rl on a chip (or the CPU) and keep a checkpoint. |
| Simulate | `sim` | Drive a simulated arm with a served policy in a closed loop (a smoke test unless you ask for the task check); play a trained checkpoint and film it; connect a remote simulator over the env bridge. |
| Adapt | `dataset`, `finetune` | Check a LeRobot dataset or a ROS 2 bag against a policy's spec, convert between them; plan a fine-tuning job. |
| Reference app | `demo`, `ui`, `home` | The example app that runs nine models on the four chips together; the web UI; which home and which app are in use. |

A first session goes `list → serve → spec → check → bench` ([first-steps.md](first-steps.md)). Every command has
`--help`, every command that returns data has `--json` (stdout then holds exactly one JSON document; progress goes to
stderr), and the exit codes are the same everywhere: 0 ok, 1 failed, 2 usage, 7 not available here (with the reason).

## Walkthroughs

Each one was written by running every step on a QuietBox 2; the output in it is real. Paths are shown for the one
home, `~/.tt-robotics`; some of the earlier runs used other homes on this box (a scratch home, the demo stack's home, a
worktree's data directory). Your user and host in an `ssh -L` line are shown as `you@192.0.2.10`, and a checkout of
this repository as `~/tt-robotics`.

| Walkthrough | Commands |
|---|---|
| [First steps](first-steps.md) | `list`, `serve`, `spec`, `check`, `bench` |
| [Reading `bench`](bench.md) | `bench`: every number it prints, how the control rate is worked out, `--load` |
| [What runs, and stopping it](run.md) | `status`, `stop`, `logs` |
| [Several models from one file](stacks.md) | `serve --stack`, `status --stack`, `stop --stack` |
| [Train a task](train.md) | `train`, from the task list to a checkpoint; borrowing served chips with `--take-chips` |
| [Simulate](sim.md) | `sim`: a served policy in a MuJoCo closed loop, a checkpoint, the env bridge, Isaac Sim |
| [Datasets](datasets.md) | `dataset validate`, `dataset convert` |
| [Fine-tuning](finetune.md) | `finetune`: what exists today and what does not |
| [The reference app](demo.md) | `demo`, `ui`, `home` |

How a policy server must answer so that every command works with it: [the policy-server contract](../POLICY-SERVER.md).
How to add a bundle or a command: [CONTRIBUTING.md](../../CONTRIBUTING.md).

## What runs where

| What | Where |
|---|---|
| A served policy or perception model | One chip (`--device-id`), in a Docker container that tt-model starts; its HTTP API on `127.0.0.1` |
| Parts of a policy that its bundle runs on the host | The host CPU (X-VLA's vision encoder, for example: `spec` says so in its notes) |
| `spec`, `check`, `bench` | Your shell: plain HTTP requests to the policy's endpoint |
| `train` | One free chip (or one it borrows with `--take-chips`), in a container that sees only that chip, or the CPU (`--backend cpu`); the environments always run on the CPU |
| `sim` | MuJoCo on the CPU; the policy runs wherever it is served |
| `dataset`, `finetune` planning | The CPU |
| `demo` (the reference stack) | Chips 0-2: vision co-host, speech co-host, gpt-oss-20b; the app on the CPU |

`tt robotics status` shows every model on the box with its chips, endpoint and health, and which chips are free.
Nothing in TT-Robotics opens a chip just to look at it: chip holders come from the driver's process lists and Docker.

## Honest limits (December 2026, on a QuietBox 2)

- **Policies that serve.** The catalog's GR00T N1.5, N1.6 and N1.7 bundles are marked verified, but on this
  QuietBox 2 they stall while loading (the bundles' author has the details). X-VLA (`changh95/xvla-base-p150`) serves
  on one chip. Its server predates the policy-server contract, so TT-Robotics reads it through one documented adapter
  and every command says `contract: reduced`. It is the base checkpoint: its actions are raw model-space values, not
  robot units.
- **Training** runs on one chip. Two- and four-chip meshes fail in tt-metal's fabric set-up on this box's motherboard;
  on the CPU every task runs. `--take-chips` borrows chips by stopping the models served on them, and serves them
  again afterwards.
- **Simulation.** A MuJoCo closed loop is a smoke test: it never reports task success unless you ask for a task check.
  The policy that drives it on this box today is the CPU reference server; X-VLA's raw actions cannot drive the
  simulated arm, and GR00T does not serve here yet. Isaac Sim needs an NVIDIA GPU, which a QuietBox 2 does not have;
  it connects to a training run over the env bridge from another machine.
- **Fine-tuning.** No framework fine-tunes a vision-language-action policy on Tenstorrent hardware yet (planned for
  Q1 2027). `finetune` states what a job needs, claims nothing and exits 7.
- **Numbers.** Every number says what ran where. The measurements in these walkthroughs come from a box that other
  people were using at the same time; treat them as what that box gave at that moment.

## Where things are kept

Everything TT-Robotics writes lives in one home, `~/.tt-robotics`. Training runs are in `data/train/<run>/`, simulation
results in `data/sim/<id>/`, saved requests in `data/policy/`. `tt robotics home` says which home is in use and which
app answers; a TT-Robotics from before December 2026 kept its state in `~/.tacit`, and `tt robotics home migrate` moves
that in while nothing runs from it, keeping the old directory as a backup
([demo.md](demo.md#the-home-which-one-which-app)). Models, their weights and their containers are tt's and tt-model's
(`tt model list --cached`, `tt model ps`).
