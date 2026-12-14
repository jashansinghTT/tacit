# Handoff: data slice 2 (DEVSTACK-686): the lead's nits, and what real datasets exposed

Branch `v3/data` at **0f0b6df** (main dcc39b3 merged), worktree `~/tacit-wt/v3-data`. Nothing pushed. Slice 1's
handoff: `evidence/data/handoff-slice1.md` (merged as ca88326).

## Commits (ca88326..0f0b6df, 8 files: the data package, cli/adapt.py, its tests, sim's LeRobot validator and test)

- fc783f3 the lead's two nits: only notes about the dataset (the X-VLA adapter's timing/demo notes are gone); the test
  module skips cleanly without the robot extra (`importorskip` pyarrow and mcap_ros2; checked: "1 skipped").
- 0065ba0 sim validator: accepts LeRobot's own `meta/tasks.parquet` (task strings as an unnamed index); every LeRobot
  v3 dataset on the Hub failed before.
- 68d95d9 judge a dataset by its fit: LeRobot bookkeeping (stats, totals, episodes_stats) is a note, unreadable data
  stays a problem; `--map` pairs suggested by the closest unused name (`report.suggest`, and the card's command); an
  empty instruction among others is a note.
- dc265ce LeRobot video cameras (AV1) decoded with the installed OpenCV (`robotics/data/video.py`): validate checks the
  first real frame; convert writes JPEG CompressedImage, one MCAP per episode as it goes, and removes a half-written
  destination on failure.
- cbb6810 found in this slice's human pass: an empty instruction in a bag is kept (only no task topic needs --task);
  suggestions need a close name and, for a vector, the same width.

## Gate

- Suites at 0f0b6df, the worktree's .venv, three calls (21:27:52-21:31:42 UTC): backend 514 passed, 2 skipped;
  contract 92 passed; sim 179 passed, 6 skipped. This card's tests: test_robotics_dataset.py 58 (slice 1: 48), sim
  test_datasets_lerobot.py +1 (unnamed task index).
- ruff (E, F, W, B, I, UP, RUF at 120, B008 aside) on the data package, adapt.py and the tests: all checks passed.
- Human pass: `evidence/data/686-slice2-human.md` (raw `686-slice2-human-raw.txt`): lerobot/pusht and
  lerobot/svla_so101_pickplace from the Hub, Isaac-GR00T's droid_sample (fits GR00T N1.7 with the suggested --map),
  conversions of all three (25,650 AV1 frames in 2.8 s; values identical after a round trip). Recordings only: train's
  window held chips 0-3; slice 1 checked the served X-VLA and the code after `/info` is the same.
- CONTRACT 2 updated (Dataset `bookkeeping`, `notes`; ValidationReport `suggest`).
- Fine-tuning backend question (card step 3): `evidence/data/finetune-backends.md`, sent to the lead: tt_rsl_rl's
  on-device distillation is online teacher->student BC in its own environments, not fine-tuning a served VLA from a
  dataset; keep exit 7; if wanted, it is train's (`train TASK --distill`).

## What is left on the card

Nothing that is data's: 686.1 PASS, 686.2 NOT RUN (no framework, Q1 2027), 686.3 PASS in the command; 686.4 (the
walkthrough) is docs', 686.UI (the Datasets page on this API) is ui's. Open asks to others: core's run_command keeping a
failed command's JSON as job.result (on core's list), policy's numeric frame-size bounds in Spec (additive, optional).
