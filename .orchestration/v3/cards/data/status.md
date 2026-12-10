# Status: data

State: review
Updated: 2026-12-10 20:36 UTC

## Works

- v3/data at 8b1d6bb (main 1af337a merged). Built and committed: `tt robotics dataset validate` (LeRobot v3.0/v2.1 incl.
  GR00T modality.json, ROS 2 MCAP; against a served policy, a recording, an /info or spec --json; --map), `dataset
  convert` (ROS 2 <-> LeRobot v3.0/v2.1, names carried over, checked after writing), `finetune` (job shape, plan,
  chips.claim; exit 7 for every robot policy with the reason and the hardware estimate; --list), API POST
  /dataset/validate, /dataset/convert, GET+POST /finetune (jobs through core's runner). Fixtures tests/fixtures/datasets.
- Human pass done (evidence/data/686-human.md, raw 686-human-raw.txt): against the served X-VLA (LeRobot and a ROS bag
  fit; mismatches named by field), the CPU reference server on :8751 (its own training data), GR00T N1.7's recording;
  API through a scratch app on :8750 and core's runner. Three fixes came out of it (cd51e42, 9caf8fb). Scratch app and
  reference server stopped.
- CONTRACT 2, 3, 6 updated with the data shapes; lead told (ui's proposal: adopted routes, kept richer result shapes).

## Next

In review: handoff.md next to this file (v3/data 8b1d6bb). Gate at 8b1d6bb: backend 499 passed, 2 failed (main's own:
test_policy.py vs core's RunningModel.bundle, reported), 2 skipped; contract 92; sim 178 passed, 6 skipped.
verification-loop.md READY. After review: whatever the lead assigns (the Datasets page's needs, docs' questions).

## Blockers

None.

## For the lead

- Ask for policy (additive): Spec.cameras[] could carry `side_bounds` and `aspect_w_over_h` as numbers; with a
  `spec --json` file frame sizes are not checked today (a note says so; recordings and /info files are fully checked).
- Ask for core: jobs.run_command could keep a failed command's stdout JSON as job.result (policy asked too). Until
  then a failed validate job's card detail lists every field.
- cli/adapt.py reuses policy's `cli.policy._connect` so a served policy is reached and refused exactly as spec does.
- .gitignore: two negations (the repo ignores data/ everywhere; tt_robotics.robotics.data is CONTRACT 2's name).
- Ports used: 8750 (scratch app) and 8751 (reference server) for the human pass, both stopped.

## Needs the user

Nothing new (686.2: a VLA fine-tuning framework is Hyunggi Chang's, Q1 2027).
