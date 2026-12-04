# TT-Robotics

**Teach a robot by showing it.** TT-Robotics watches an expert do a hands-on task and turns it into a lesson for the
next hire and a robot policy trained and evaluated in simulation, with honest intervals. The expert's
demonstration leaves the box only as data they consented to export (LeRobot or ROS 2 MCAP, never the video).
Eight AI models do it on one Tenstorrent Blackhole box (four chips) inside the plant, with GR00T N1.7 as an
optional ninth.

[![TT-Robotics showreel](docs/media/showreel-teaser.gif)](https://github.com/jashansinghTT/tacit/releases/download/v1.0.0/tacit-showreel-1080p.mp4)

**v1 showreel (74 s; the app has since been rebuilt):** [1080p download](https://github.com/jashansinghTT/tacit/releases/download/v1.0.0/tacit-showreel-1080p.mp4)
· [720p in the repo](docs/media/tacit-showreel-720p.mp4). The music was generated on the box (MiniMax Music 3).

## Screenshots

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

- [Overview](docs/OVERVIEW.md): what it does, the models on each chip, how to run and develop it
- [Demo script](docs/DEMO.md) (6 minutes) · [Why it is hard to copy](docs/MOAT.md)
- [Spec](docs/SPEC.md) · [API](docs/API.md) · [Status and test evidence](STATUS.md)
- [Testing](docs/TESTING.md): a step-by-step plan, with what to expect at each step
- [Start, stop and check](docs/LIFECYCLE.md): `tt-robotics up | down | status`, their JSON and the records they keep
- [Open-source readiness](docs/OSS-READINESS.md): licence, notices, the history scan and what is left before publication

Quick start on a Tenstorrent box (four Blackhole chips): `tt launch tacit` with Tenstorrent's `tt` CLI, or from a
checkout `tt-robotics setup && tt-robotics up`, then open http://127.0.0.1:8710. See [Run it](docs/OVERVIEW.md#run-it).

The sample experts and trainees are fictional; sample videos are Pexels and Pixabay stock footage, credited
in the app (Settings → About, which also links the third-party notices). Some
models are non-commercial (HaMeR/MANO, VGGT): see [Licences and limits](docs/OVERVIEW.md#licences-and-limits).

## Contributing and licence

TT-Robotics is licensed under the [Apache License 2.0](LICENSE); [NOTICE](NOTICE) and
[web/THIRD_PARTY_NOTICES.md](web/THIRD_PARTY_NOTICES.md) list the third-party material it bundles or fetches.
Bug reports and pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and the
[Code of Conduct](CODE_OF_CONDUCT.md). Report vulnerabilities as described in [SECURITY.md](SECURITY.md), not in a public issue.
