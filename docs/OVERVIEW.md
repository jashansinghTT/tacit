# TT-Robotics: overview

What each part does, how the box is laid out, how to run and develop it.
Back to the [README](../README.md).

## What it does

| Step | What happens | Models (chip) |
|---|---|---|
| **Watch** | Live capture: 3D hands, gaze, parts; the coach asks "why?" out loud and transcribes the answer | HaMeR, Gaze-LLE, RF-DETR (0) · gpt-oss-20b (2) · S2 Pro, Whisper (1) · MediaPipe (CPU) |
| **Check** | A 3D rebuild proves the recording is a real, rigid scene and not AI-made | VGGT-1B (0) |
| **Teach** | A lesson with a 3D twin of the expert, narration in nine languages, live practice scoring, a voice tutor, a quiz and a certificate; the Reflex glove plays the expert's grip | gpt-oss-20b (2) · S2 Pro, Whisper, Music 3 (1) |
| **Do** | The skill becomes a robot program; 200 simulated variations train a policy that runs a Franka in MuJoCo; GR00T N1.7 drives the same sim as a baseline | GR00T N1.7 (3) · MuJoCo, PyTorch (CPU) |
| **Earn** | List with consent, license to a robot maker, download a skill pack (no video), royalties to the expert | |
| **Audit** | Compare any worker's run with the expert's: steps done, skipped, out of order, gaze checks | the vision models (0) · gpt-oss-20b (2) |

## The box

```
chip 0  tt-robotics-vision co-host: HaMeR :21000, Gaze-LLE :21001, RF-DETR :21002, VGGT-1B :21003 (one process)
chip 1  cohost-speech:        Whisper :21010, S2 Pro :21011, MiniMax Music 3 :21012 (one process)
chip 2  gpt-oss-20b-blackhole-fast (p150): OpenAI API :21020
chip 3  GR00T N1.7 (DROID layout): :21030 (optional: only the GR00T baseline needs it)
CPU     the app (FastAPI :8710, serves the web app), MediaPipe, MuJoCo sim, policy training
```

The layout is the default recipe (`backend/tt_robotics/recipes/default.toml`; `tt robotics demo recipes` shows it).
Co-hosting (several models in one process on one chip) is tt-model's `kind: cohost`; until a released
tt-model has it, TT-Robotics is given a cohost-capable tt-model through `TT_ROBOTICS_TT_MODEL` (tt passes its own).

## Run it

With Tenstorrent's `tt` CLI (`tt robotics` installs TT-Robotics on first use; [walkthrough](robotics/demo.md)):

```bash
tt robotics demo up             # serves the model groups of stacks/reference.yaml on chips 0-2, starts the app
tt robotics demo status         # what each chip serves, and whether the optional GR00T is served
tt robotics demo ingest clip.mp4 --expert "Maria Chen" --consent   # a video becomes a skill
tt robotics demo run sk_1a2b3c4d --preset quick                    # task check, dataset, train, eval
tt robotics demo jobs · tt robotics logs <job> --follow · tt robotics demo cancel <job>
tt robotics demo down           # stops the app and the groups `demo up` started; reused groups keep running
```

Without tt, the same from TT-Robotics' own command line in a checkout (`tt-robotics …`; tt forwards
`tt robotics <args>` to it unchanged):

```bash
tt-robotics demo setup                # MediaPipe models and the sample videos, pinned by sha256 (assets.lock.json)
tt-robotics demo vision build         # the chip-0 vision co-host image, from pinned member images
tt-robotics demo up                   # serves the groups that are not running (reuses the rest), starts the app
tt-robotics demo status               # tt-robotics demo status --json is the shape tools read
tt-robotics demo open                 # the app's address (and the ssh -L line to reach it from a laptop)
tt-robotics demo down                 # stops the app and the groups `up` started; reused groups keep running
```

`demo up`, `demo down` and `demo status` are documented with their JSON and the records they keep in
[Start, stop and check](LIFECYCLE.md). The robotics commands around them (`list`, `serve`, `spec`, `check`, `bench`,
`train`, `sim`, `dataset`) are in [the tt robotics guide](robotics/GUIDE.md).

Every step in the web app shows the exact `tt robotics demo …` command that does the same thing, and every
job (from the UI or the CLI) has a live log and a failure card. State lives in one home: `~/.tt-robotics` when
installed, the repository root in a checkout (with data in `data/`); `tt robotics home` says which, and which app
answers ([the home](robotics/demo.md#the-home-which-one-which-app)).

## Renamed from Tacit

TT-Robotics was called Tacit until 2026-12-04. The old names still work, and only `backend/tt_robotics/_legacy.py`
knows them (it also says when to delete it): the `TACIT_*` variables are read as `TT_ROBOTICS_*` (and say so once on
stderr), the `tacit` command is a deprecated alias for `tt-robotics`, and `status --json` still carries
`started_by_tacit` next to `started_by_tt_robotics`, which tools that read the old shape rely on. An old `~/.tacit` is
no longer read: commands that read the state say once a day that it is there, and `tt robotics home migrate` moves it
(and the `tacit.db` in it) into `~/.tt-robotics`, keeping it as a backup. tt-cli's `tt tacit …` and `tt launch tacit`
are replaced by `tt robotics …`, which forwards to `tt-robotics`.

## Develop

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e '.[robot]' pytest pytest-asyncio respx trimesh
.venv/bin/python -m pytest backend/tests          # backend (models mocked)
.venv/bin/python -m pytest tests/contract         # the tt contract (a fake box), writes tests/contract/*.json
cd sim && ../.venv/bin/python -m pytest tests     # sim
cd web && npm ci && npm run build                 # the UI the app serves (Node 24)
.venv/bin/tt-robotics serve --port 18711                # the app alone, in the foreground
deploy/release.sh --no-tag                        # a release commit with the built UI (what tt installs)
```

Layout: `backend/tt_robotics/` (API, jobs, commands, pipeline, perception, learn, robot glue, the `tt-robotics` CLI
in `cli/`, recipes), `sim/` (`tt_robotics_sim`: MuJoCo scene, tasks, datasets, training, evaluation, export,
policy server), `web/` (Vite, React, Vesper), `models/cohost-vision/` (the vision co-host package),
`stacks/` (the deployment files `demo up` and `serve --stack` read), `deploy/` (the release script and the team's
tooling), `tests/contract/` (the tt contract), `.orchestration/` (team board).

## How it was built

A team of headless Claude Code sessions (tmux `tacit-team`, from before the rename), one per card on
`.orchestration/board.json`, each in its own git worktree, with a lead that integrates, following the
ECC team-orchestration pattern. See [.orchestration/LEAD.md](../.orchestration/LEAD.md).

## Licences and limits

Sample videos: "Arranging dried stems in a vase" by Anastasia Shuraeva and "Checking candle jars" by Anna
Shvets (Pexels License); the AI-made clip by flutie8211 (Pixabay Content License, labelled AI generated). HaMeR's hand model
(MANO) and VGGT are non-commercial; S2 Pro is under the Fish Audio Research License; MiniMax Music 3
requires the credit "MiniMax-Music3". Reflex is integrated through its HTTP API only. The robot runs
in simulation. Payments are a demo: no payment data is collected.
