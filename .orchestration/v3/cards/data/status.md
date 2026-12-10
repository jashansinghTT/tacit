# Status: data

State: running
Updated: 2026-12-10 20:09 UTC

## Works

- Worktree ~/tacit-wt/v3-data on v3/data, at main 39dee2d (policy slice 1 merged). Own .venv (uv, Python 3.12;
  fastapi 0.165.0 + opentelemetry-api 1.45.3 as main's venv). Baseline at 39dee2d: backend 361 passed 1 skipped;
  contract 91 passed; sim 174 passed 6 skipped (evidence/data/baseline-39dee2d-*.txt).
- `tt robotics dataset validate PATH (--model MODEL | --spec FILE) [--map FIELD=KEY[a:b]] [--json]` (uncommitted,
  tests green): LeRobot v3.0/v2.1 (feature names, or GR00T's meta/modality.json slices) and ROS 2 MCAP (file,
  rosbag2 dir, dir of episodes) checked field by field against a policy's /info. One /predict request is built
  from the dataset's first step and checked with policy's contract.validate_observation (cameras, frame sizes,
  state widths, instruction), plus action groups/widths and fps. ROS 1 .bag / rosbag2 sqlite3: exit 7 naming
  rosbags-convert. Fixtures in tests/fixtures/datasets (make.py; ~250 KB): match/mismatch LeRobot and ROS 2 for
  GR00T N1.7's recorded spec, and one LeRobot that fits X-VLA.
- sim writers: LeRobot image features (+ LeRobot image stats), ROS 2 Image/CompressedImage msgdefs (additive).

## Next

1. Full suites (running), commit validate.
2. `dataset convert SRC DST --to lerobot|mcap` (reusing the sim writers, validated after writing).
3. `finetune` (job shape, chip rules via chips.claim, exit 7 for GR00T-class), API (POST /dataset/validate,
   /dataset/convert, /finetune as jobs), human pass, verification-loop.

## Blockers

None. Chip 3 serves GR00T N1.5 (starting) now, so the live `--model` pass waits for a policy that answers.

## For the lead

- Decision (data): `--spec` accepts a recording dir, a policy's /info JSON, or `spec --json` output. The Spec
  shape gives frame sizes in words only, so with a `spec --json` file sizes are not checked (a note says so).
  Ask for policy (additive, non-breaking): Spec.cameras[] could carry `side_bounds` and `aspect_w_over_h` as
  numbers; dataset validate already reads them when present.
- cli/adapt.py imports policy's `cli.policy._connect` (and its failure cards) for `--model`, so a served
  policy is reached exactly as spec/check/bench reach it.
- Same ask as policy's: core's jobs.run_command could keep a failed command's stdout JSON as job.result; a failed
  validate prints the full report (fields, errors) plus an `error` card whose detail lists every field.

## Needs the user

Nothing yet.
