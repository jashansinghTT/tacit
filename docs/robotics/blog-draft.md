# Draft: robot policies on a QuietBox 2, with `tt robotics`

*Draft for review, not published. Every number below comes from runs on one QuietBox 2 on 2026-12-10, recorded in
the team's evidence; each says what ran where.*

---

If you build robots, a new accelerator is only useful once your policy runs on it, answers in time for your control
loop, and takes the observations your robot actually produces. `tt robotics` is the part of Tenstorrent's `tt` CLI
that gets you there on a QuietBox 2: four Blackhole chips on two p300c cards, in a box that sits next to the robot.

## From the catalog to a measured policy in minutes

```console
$ tt robotics list
$ tt robotics serve changh95/xvla-base-p150 --device-id 3
$ tt robotics spec
$ tt robotics check
$ tt robotics bench --control-hz 10
```

`list` reads tt's model catalog and shows the bundles tagged for robotics: 17 for this box today, from GR00T N1.5,
N1.6 and N1.7 and X-VLA to community policies (pi0.5, RDT2, VLA-JEPA, …) and the perception models a robot
application runs next to its policy (HaMeR, Gaze-LLE, RF-DETR, VGGT, Whisper). Verified and unverified bundles are
marked; an unverified one asks before it serves.

`serve` is `tt serve` with the same flags, so it pulls the bundle, starts it on the chip you name, and waits until it
answers. X-VLA was ready in 20 seconds from the cache (66 seconds the first time, kernel compilation included).

`spec` is the question every integrator asks first: what exactly does this policy take, and what does it return?
X-VLA takes three camera views of any size, 8 state values and a text instruction, and returns chunks of 30 actions
20 values wide. GR00T N1.7 takes two cameras with two frames each, 15 steps apart, three state groups, and returns 40
actions per chunk. `spec` reads this from the policy server itself, never from per-model code.

`check` sends one observation and checks the answer: every action group, its width, the horizon, finite values,
timing. Send your own observation and a wrong one fails before it is sent, field by field: `images.image3 missing
camera`, `state.state wrong state width; expected 8; got 7`. `--print` gives the curl command that sends the same
bytes.

`bench` turns latency into what a robot loop can do. X-VLA on one chip answered in 113-120 ms (median, client round
trip) on a quiet box, which is 6.8 fresh 30-action chunks per second: pipelined, enough for a robot taking up to 203
actions per second, and at a 10 Hz control rate only 2 actions of each chunk arrive too late. Three quiet runs agreed
within 3.7 %. `bench --load` measures again while the perception models answer requests and half the host's cores are
busy: X-VLA's median went to 769 ms, because its vision encoder runs on the host CPU. That is the kind of thing you
want to know before you wire a robot to it, and it is the first thing `bench` shows.

## One contract, no per-model code

All of this works because every policy is read through one HTTP contract: `GET /health`, `GET /info` with structured
inputs and outputs, `GET /demo` with a request and its expected output, `POST /predict` with timing that separates
device time from the total. The GR00T servers already speak it; a policy that does too works with every command,
with no code added to TT-Robotics. Servers that predate it can be read through an adapter, as X-VLA is today, and
every command then says `contract: reduced`.

## Several models, one file

A robot application rarely runs one model. `tt robotics serve --stack FILE` serves several from one tt-model
deployment file, each on its own chip: it reuses what already runs, refuses a chip something else holds by name, and
exits 0 only when every endpoint answers. On this box the reference stack (a vision co-host with four perception
models on chip 0, a speech co-host on chip 1, gpt-oss-20b on chip 2) came up cold in 3 minutes 58 seconds, and
`stop --stack` stopped exactly what it had started in 7 seconds. When an instance cannot come up, the run rolls back
and one card names it.

## Training on the chips

`tt robotics train` wraps tt_rsl_rl, rsl_rl's PPO with the policy and its updates on a Blackhole chip. On one chip of
the QuietBox 2, the 12-joint tracking task took 0.26 s per iteration against 1.35 s with upstream PPO on 8 CPU threads
(5.2 times faster) and reached a return of 192.6; the Unitree G1 walking task, with 4,096 robots in MuJoCo, took 2.5 s
per iteration against 11.6 s. Cart-pole reached the maximum return of 500, and `tt robotics sim --checkpoint` played
the trained policy in its simulator: 64 of 64 episodes kept the pole up, with a video. A training run only ever uses
free chips, sees only its own chips, and stops cleanly on Ctrl-C with a checkpoint.

## A served policy in a closed loop

`tt robotics sim MODEL` puts a served policy in charge of a simulated Franka arm in MuJoCo, building each observation
from the scene in the shape the policy's `/info` asks for. With TT-Robotics' CPU reference server it ran full
18-second episodes, 108 queries each, with the arm never waiting for an action, and with `--task-check` the program's
own check passed in 2 of 2 episodes. Without that flag the result is called what it is, a smoke test. A policy the
scene cannot feed is refused before anything runs: X-VLA's raw model-space actions cannot drive the arm, and `sim`
says exactly why.

## Your data, checked against the policy

`tt robotics dataset validate` reads a LeRobot dataset or a ROS 2 bag and checks it against a policy's spec, naming
every field that does not fit and suggesting pairs for fields that are only named differently. NVIDIA's own DROID
sample fits GR00T N1.7 once its two cameras are paired; a 6-joint SO-101 recording does not fit X-VLA, and the report
says exactly why. `dataset convert` goes between LeRobot (v2.1 and v3.0) and ROS 2 MCAP: 50 episodes and 11,939 frames
from two AV1 cameras in 16 seconds.

## What is not there yet

- **GR00T on a QuietBox 2.** The GR00T N1.5, N1.6 and N1.7 bundles stall while loading on this box today; X-VLA is the
  robot policy that serves. The details are written up for the bundles' author.
- **Fine-tuning.** No framework fine-tunes a vision-language-action policy on Tenstorrent hardware yet; one is planned
  for Q1 2027. `tt robotics finetune` already states what a job would need (about 48 GB, so two chips, for a full
  fine-tune of a 3B GR00T) and takes the job in its final shape.
- **Multi-chip training on this box.** Two- and four-chip meshes fail in tt-metal's fabric set-up on the QuietBox 2's
  motherboard; training uses one chip.
- **Isaac Sim.** It needs an NVIDIA GPU. It connects to training on the QuietBox over tt_rsl_rl's env bridge, which we
  tested on loopback.

## Try it

On a QuietBox 2 with `tt`: `tt robotics --help`, then the [first steps](first-steps.md). The
[reference app](demo.md) shows nine models on four chips working together; it is an example to build from, not a
product. To add your policy, serve the [policy-server contract](../POLICY-SERVER.md) and see
[CONTRIBUTING.md](../../CONTRIBUTING.md).
