# TT-Robotics

Robot policies on Tenstorrent hardware. TT-Robotics is the `tt robotics` command and its web UI: serve robot
policies on the Blackhole chips of a QuietBox 2, see exactly what a policy takes and returns, check and benchmark it,
train reinforcement-learning policies on the chips, run them in a simulator, and check your robot data against a
policy. Start with [the guide](docs/robotics/GUIDE.md).

## `tt robotics`

With Tenstorrent's `tt` CLI, the first `tt robotics …` installs TT-Robotics. `tt robotics` alone says what the box
runs, where the web app is and three commands to try next; `tt robotics --help` lists the commands in the order you use
them. Until a tt-cli release includes the `robotics` command, install TT-Robotics from a checkout
([CONTRIBUTING.md](CONTRIBUTING.md)) and type `.venv/bin/tt-robotics` for `tt robotics`. Every command has `--help`
and a walkthrough written from real runs on a QuietBox 2.

| Stage | Command | What it does | Walkthrough |
|---|---|---|---|
| Run | `tt robotics list` | Robot policies (and perception models) you can serve here, from tt's catalog | [First steps](docs/robotics/first-steps.md) |
| | `tt robotics serve MODEL` | Serve one on a chip: `tt serve` with the same flags, then the next steps | [First steps](docs/robotics/first-steps.md) |
| | `tt robotics serve --stack FILE` | Several models from one tt-model deployment file; `stop --stack` stops what it started | [Stacks](docs/robotics/stacks.md) |
| | `tt robotics status`, `stop`, `logs` | What runs on the box (each model, its chips, endpoint, health), stop it, read its log | [Run](docs/robotics/run.md) |
| Train | `tt robotics train TASK` | Train a task with tt_rsl_rl on a free chip (or the CPU) and keep a checkpoint; `--take-chips` borrows served chips and restores them | [Train](docs/robotics/train.md) |
| Integrate | `tt robotics spec`, `check` | What a served policy expects and returns; one checked request, failures named by field | [First steps](docs/robotics/first-steps.md) |
| | `tt robotics bench` | Latency (client, server, device) and the control rate it sustains, alone or under load | [Reading bench](docs/robotics/bench.md) |
| Simulate | `tt robotics sim` | Drive a simulated arm with a served policy in a closed loop; play a trained checkpoint and film it; connect Isaac Sim over the env bridge | [Simulate](docs/robotics/sim.md) |
| Adapt | `tt robotics dataset validate`, `convert` | Check a LeRobot dataset or ROS 2 bag against a policy's spec; convert between them | [Datasets](docs/robotics/datasets.md) |
| | `tt robotics finetune` | What fine-tuning a policy would need; not available on Tenstorrent hardware yet (exit 7) | [Fine-tuning](docs/robotics/finetune.md) |
| Reference app | `tt robotics demo up`, `down`, `status`, `ui`, `home` | Start, stop and look at the reference app below; which home and which app are in use | [The reference app](docs/robotics/demo.md) |

Every policy server these commands talk to follows one HTTP contract, so a new policy needs no code here:
[the policy-server contract](docs/POLICY-SERVER.md). To add a bundle or a command: [CONTRIBUTING.md](CONTRIBUTING.md).

### What it looks like

Captured on a QuietBox 2 with the reference stack on chips 0-2 and X-VLA on chip 3 (TT-Robotics 2.1.0b2).

| | |
|---|---|
| `tt robotics`: what runs, the web app, what to try | ![The first screen of tt robotics](docs/media/screenshots/tt-robotics/first-screen.png) |
| `tt robotics list`: robotics bundles from tt's catalog, verified ones marked | ![tt robotics list](docs/media/screenshots/tt-robotics/list.png) |
| `tt robotics status`: every model and co-host member, its chip, endpoint and health | ![tt robotics status](docs/media/screenshots/tt-robotics/status.png) |
| `tt robotics serve … --dry-run` on a busy box: nothing starts, each holder and how to free it | ![tt robotics serve refusing with no free chip](docs/media/screenshots/tt-robotics/serve-dry.png) |
| `tt robotics check` and `bench` on a served policy | ![tt robotics check](docs/media/screenshots/tt-robotics/check.png) ![tt robotics bench](docs/media/screenshots/tt-robotics/bench.png) |
| The web UI (`tt robotics ui`): Models, light and dark | ![Models page, light](docs/media/screenshots/tt-robotics/ui-models-light.png) ![Models page, dark](docs/media/screenshots/tt-robotics/ui-models-dark.png) |

## The reference app

**Teach a robot by showing it.** The reference app is an example of what the four chips do together, built on the
same commands; it is not a product. It watches an expert do a hands-on task and turns it into a lesson for the
next hire and a robot policy trained and evaluated in simulation, with honest intervals. The expert's
demonstration leaves the box only as data they consented to export (LeRobot or ROS 2 MCAP, never the video).
Eight AI models do it on one Tenstorrent Blackhole box (four chips), with GR00T N1.7 as an optional ninth. Some
of them are licensed for non-commercial use only: HaMeR (its MANO hand model) and VGGT. `tt robotics demo up`
starts it ([walkthrough](docs/robotics/demo.md)).

[![TT-Robotics showreel](docs/media/showreel-teaser.gif)](https://github.com/jashansinghTT/tacit/releases/download/v1.0.0/tacit-showreel-1080p.mp4)

**v1 showreel (74 s; the app has since been rebuilt):** [1080p download](https://github.com/jashansinghTT/tacit/releases/download/v1.0.0/tacit-showreel-1080p.mp4)
· [720p in the repo](docs/media/tacit-showreel-720p.mp4). The music was generated on the box (MiniMax Music 3).

## Screenshots of the reference app

| | Light | Dark |
|---|---|---|
| Skills | ![Every skill with its pipeline, 3D check and robot result (light)](docs/media/screenshots/skills-light.png) | ![Every skill with its pipeline, 3D check and robot result (dark)](docs/media/screenshots/skills-dark.png) |
| New skill | ![A sample, the expert, consent and the equivalent command (light)](docs/media/screenshots/new-skill-light.png) | ![A sample, the expert, consent and the equivalent command (dark)](docs/media/screenshots/new-skill-dark.png) |
| Skill pipeline | ![Each step as a CLI step panel with its exact command (light)](docs/media/screenshots/pipeline-light.png) | ![Each step as a CLI step panel with its exact command (dark)](docs/media/screenshots/pipeline-dark.png) |
| Training | ![Loss and simulated validation per seed, and the command the run used (light)](docs/media/screenshots/train-light.png) | ![Loss and simulated validation per seed, and the command the run used (dark)](docs/media/screenshots/train-dark.png) |
| Evaluation | ![Success with 95% intervals, robot-ready, every episode (light)](docs/media/screenshots/evaluate-light.png) | ![Success with 95% intervals, robot-ready, every episode (dark)](docs/media/screenshots/evaluate-dark.png) |
| Program preview | ![The skill's robot program in simulation (light)](docs/media/screenshots/sim-preview-light.png) | ![The skill's robot program in simulation (dark)](docs/media/screenshots/sim-preview-dark.png) |
| Runs | ![Every job with its command and log (light)](docs/media/screenshots/runs-light.png) | ![Every job with its command and log (dark)](docs/media/screenshots/runs-dark.png) |
| Box | ![Nine models on four chips (light)](docs/media/screenshots/box-light.png) | ![Nine models on four chips (dark)](docs/media/screenshots/box-dark.png) |
| Lesson player | ![A lesson step with captions, narration and Ask the expert (light)](docs/media/screenshots/lesson-player-light.png) | ![A lesson step with captions, narration and Ask the expert (dark)](docs/media/screenshots/lesson-player-dark.png) |

## Docs

- [The tt robotics guide](docs/robotics/GUIDE.md) and its walkthroughs: what each command is for, the order to use
  them, what runs where, and what does not work yet on a QuietBox 2
- [The policy-server contract](docs/POLICY-SERVER.md): the HTTP shape every robot policy is read through
- The reference app: [Overview](docs/OVERVIEW.md) (what it does, the models on each chip, how to develop it) ·
  [Demo script](docs/DEMO.md) (6 minutes) · [Why it is hard to copy](docs/MOAT.md) · [Spec](docs/SPEC.md) ·
  [API](docs/API.md) · [Testing](docs/TESTING.md) ·
  [Start, stop and check](docs/LIFECYCLE.md) (`tt robotics demo up | down | status`, their JSON and records)
- [Status and test evidence](STATUS.md) · [Open-source readiness](docs/OSS-READINESS.md): licence, notices, the
  history scan and what is left before publication

Quick start on a QuietBox 2: `tt robotics`, then [first steps](docs/robotics/first-steps.md); for the reference app,
`tt robotics demo up`, then open the address it prints, from your laptop through the `ssh -L` line it prints with it
([walkthrough](docs/robotics/demo.md)).

The sample experts and trainees are fictional; sample videos are Pexels and Pixabay stock footage, credited
in the app (Settings → About, which also links the third-party notices). Some
models are non-commercial (HaMeR/MANO, VGGT): see [Licences and limits](docs/OVERVIEW.md#licences-and-limits).

## Contributing and licence

TT-Robotics is licensed under the [Apache License 2.0](LICENSE); [NOTICE](NOTICE) and
[web/THIRD_PARTY_NOTICES.md](web/THIRD_PARTY_NOTICES.md) list the third-party material it bundles or fetches.
Bug reports and pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and the
[Code of Conduct](CODE_OF_CONDUCT.md). Report vulnerabilities as described in [SECURITY.md](SECURITY.md), not in a public issue.
