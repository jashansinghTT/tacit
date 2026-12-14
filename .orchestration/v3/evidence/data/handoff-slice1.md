# Handoff: data slice 1 (DEVSTACK-686)

Branch `v3/data` at **e6e2c6f** (main 7c14c34 merged), worktree `~/tacit-wt/v3-data`. Nothing pushed.

## What it adds

- `tt robotics dataset validate PATH [--model MODEL | --spec FILE] [--map FIELD=KEY[a:b]] [--json]`: does a dataset
  fit a policy? LeRobot v3.0 and v2.1 (feature names, or GR00T's `meta/modality.json`) and ROS 2 MCAP (a file, a
  rosbag2 directory, a directory of episodes) are read from metadata and the first frame and row. One `/predict` body is
  built from the first step and checked with policy's `contract.validate_observation` (cameras, frame sizes, state
  widths, instruction), plus action groups and widths and the frame rate. No per-model code (tested). The policy is the
  one served here (as `spec` finds it) or a spec on disk: a recording, an `/info` JSON, `spec --json` output. A mismatch
  exits 1 with a card naming each field, expected and found. A ROS 1 bag or rosbag2 SQLite exits 7 naming
  `rosbags-convert`.
- `tt robotics dataset convert SRC [DST] --to lerobot|lerobot-v21|mcap [--map …] [--task] [--fps]`: ROS 2 bag to
  LeRobot (sampled at the first state topic, sample and hold, early frames dropped and counted) and LeRobot to MCAP
  (one file per episode). Names carry over both ways, the output is read back and checked, DST defaults to
  `SRC-FORMAT`. LeRobot video features are refused (exit 7, no decoder in this build).
- `tt robotics finetune MODEL --dataset PATH [--chips] [--steps] [--job FILE] [--list] [--json]`: the job
  (`{"kind": "finetune", …, "target": "local"}`, train's shape), `plan()` and `run()` with `chips.claim`. No backend
  exists, so every robot policy exits 7: why, the hardware a job would need (an estimate with its method), what to do
  meanwhile. `--list` shows every family.
- API (`robotics/data/api.py`, found by core's `routers()`): POST `/dataset/validate`, `/dataset/convert`, `/finetune`
  → `{job, command}` through core's `jobs.run_command`; GET `/finetune`. Refusals before a job: 400, 404, 404
  `no_policy`, 409 `ambiguous`/`exists`.
- sim: LeRobot `image` features (with LeRobot's image stats) and ROS 2 `Image`/`CompressedImage` messages in the
  writers (additive); the LeRobot validator no longer checks `bool`/`string` features as floats.
- Fixtures: `tests/fixtures/datasets/` (make.py, README.md; ~250 KB): LeRobot and ROS 2 fitting GR00T N1.7's recording,
  one of each missing it, one LeRobot fitting X-VLA.
- Shapes written into CONTRACT 2, 3 and 6 (`ValidationReport`, `Stream`, `ConvertResult`, `Family`, the finetune job).

## Gate

- Suites at e6e2c6f, the worktree's .venv, three calls (20:41:32-20:47:07 UTC): backend 501 passed, 2 skipped;
  contract 92 passed; sim 178 passed, 6 skipped. (At 8b1d6bb backend had 2 failures of main's own, test_policy.py vs
  `RunningModel.bundle`; main's 14fcf0b fixed them.) This card: 48 backend tests (`test_robotics_dataset.py`), 3 sim
  tests.
- Human pass: `evidence/data/686-human.md` (raw `686-human-raw.txt`): against the served X-VLA on chip 3 (LeRobot and a
  ROS bag fit, mismatches by field, `--map`), the CPU reference server on :8751 with its own training data, GR00T
  N1.7's recording; the API through a scratch app on :8750 and core's runner. Three fixes came out of it, committed.
- Verification loop: `evidence/data/verification-loop.md` (READY; ruff clean but for the codebase's B008 idiom).

## ACCEPTANCE rows (proposed)

| # | Status | Evidence |
|---|---|---|
| 686.1 | PASS | `686-human.md` (served X-VLA and reference server; GR00T via recording: it does not start here), `test_robotics_dataset.py` |
| 686.2 | NOT RUN: no VLA fine-tuning framework exists (Hyunggi Chang's, Q1 2027); job shape, chip rules and the exit-7 answer built and tested | `686-human.md`, finetune tests |
| 686.3 | PASS in the command (`finetune --list`: per-family estimate with its method); the guide page is docs' | `686-human.md` |
| 686.4 | PENDING: docs (the commands it walks through exist) | |
| 686.UI | API PASS (real app, core's runner); the Datasets page is ui's | `686-human.md` |

## Asks

- core: keep a failed command's stdout JSON as `job.result` (policy asked too). Until then a failed validate job's card
  detail lists every field, one per line.
- policy (additive): `Spec.cameras[]` with `side_bounds` and `aspect_w_over_h` as numbers; with a `spec --json` file
  frame sizes are not checked today, and a note says so.
- `cli/adapt.py` reuses policy's `cli.policy._connect` (the same reach and failure cards as `spec`); if policy renames
  it, adapt follows.

## How to look at it

```bash
cd ~/tacit-wt/v3-data
.venv/bin/tt-robotics dataset validate tests/fixtures/datasets/lerobot-v21-mismatch --spec tests/fixtures/policy/GR00T-N1.7-3B-p150
.venv/bin/tt-robotics dataset validate tests/fixtures/datasets/lerobot-v3-xvla --model xvla-base-p150     # while X-VLA serves (not during train's window)
.venv/bin/tt-robotics dataset validate tests/fixtures/datasets/lerobot-v3-xvla --spec tests/fixtures/policy/xvla-base-p150   # no chip needed
.venv/bin/tt-robotics dataset convert tests/fixtures/datasets/ros2-droid /tmp/droid-lerobot --to lerobot-v21
.venv/bin/tt-robotics finetune --list
```
