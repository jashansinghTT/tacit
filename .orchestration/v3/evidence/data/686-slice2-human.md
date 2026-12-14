# DEVSTACK-686, data slice 2: real datasets (human pass)

2026-12-10, 21:22-21:23 UTC, fresh `bash -l`, the branch's own `tt-robotics` (`~/tacit-wt/v3-data/.venv/bin`, v3/data
dc265ce + the fixes below). Raw output: `686-slice2-human-raw.txt`. Datasets downloaded read-only into
`/tmp/claude-1002/hub` (nothing uploaded, nothing from them executed): `lerobot/pusht` and `lerobot/svla_so101_pickplace`
from the Hugging Face Hub (LeRobot v3.0, AV1 video), and `demo_data/droid_sample` from NVIDIA's Isaac-GR00T on GitHub
(GR00T-format LeRobot v2.1 with `meta/modality.json`). Policies: the recordings in `tests/fixtures/policy`; train's
`--take-chips` window held chips 0-3 (X-VLA included), so nothing was asked of a served model in this pass (slice 1
did that against the served X-VLA; the code path after reading `/info` is the same).

## What real data exposed, and the fixes (all on v3/data)

| Found | Fix | Commit |
|---|---|---|
| Every LeRobot v3 dataset on the Hub "had problems": LeRobot writes `meta/tasks.parquet` with the task strings as an unnamed pandas index (`__index_level_0__`), the validator wanted it named `task` | any single index column is the task strings | 0065ba0 |
| NVIDIA's own GR00T demo failed on LeRobot bookkeeping (no `episodes_stats.jsonl`, no `total_tasks`, no statistics for the index columns), though GR00T trains on it | bookkeeping is a note ("Not needed to fit the policy: LeRobot's own loader would also want more in …"), unreadable data stays a problem | 68d95d9 |
| Its cameras are `exterior_1_left` / `wrist_left`, N1.7's `/info` says `exterior_image_1_left` / `wrist_image_left` | the report suggests the `--map` pairs (closest unused name, same width for a vector) and the card's command is ready to paste; nothing is paired silently | 68d95d9, cbb6810 |
| DROID episodes with no instruction made the dataset a misfit | an empty task among others is a note; no instruction at all is still `missing instruction` | 68d95d9 |
| Every Hub dataset keeps its cameras as AV1 video: `convert` refused them, `validate` trusted `meta/info.json`'s sizes | `video.Videos` decodes them with the installed OpenCV; validate checks the first real frame (and reports a size that disagrees with the metadata), convert writes JPEG `CompressedImage`, one MCAP per episode as it goes, and removes a half-written destination on failure | dc265ce |
| The DROID bag, converted back to LeRobot, was refused "no task topic" because episode 1's instruction is empty | `None` = no task topic, `""` = an empty instruction kept as data | cbb6810 |
| pusht vs N1.6 suggested `state.waist=observation.state` (3 vs 2 values) | suggestions need a close name and the field's width | cbb6810 |
| Lead's nits on slice 1: the X-VLA adapter's notes (timing, demo request) repeated in the dataset report; the tests failed without the robot extra | only notes about the dataset; the test module skips cleanly without `pyarrow`/`mcap_ros2` (checked by blocking the import: "1 skipped") | fc783f3 |

## Results (after the fixes)

| Command | Result |
|---|---|
| `dataset validate droid_sample --spec GR00T-N1.7` | exit 1: 2 cameras named differently, card suggests `--map images.exterior_image_1_left=observation.images.exterior_1_left,images.wrist_image_left=observation.images.wrist_left`; state and actions ✓ through `modality.json`'s slices (`observation.state[0:9]`, …) |
| the same with the suggested `--map` | exit 0, "The dataset fits GR00T-N1.7-3B-p150"; notes: 1 of 3 tasks empty, LeRobot bookkeeping |
| `dataset validate svla_so101_pickplace --spec xvla` | exit 1, 5 fields: 2 cameras named `up`/`side` (suggested), 3rd missing, a 6-DoF arm (state 6 vs 8, actions 6 vs 20): a true misfit |
| `dataset validate pusht --spec GR00T-N1.6 --json` | exit 1, 10 fields (a 2-D pusher vs a humanoid); no nonsense suggestion after cbb6810 |
| `dataset convert droid_sample out/droid-bag --to mcap` | 3 episodes, 844 frames, 1.3 s; the bag fits N1.7 with the topics `--map`ped |
| `dataset convert out/droid-bag out/droid-v21 --to lerobot-v21` | 3 episodes, 844 frames, 1.3 s (after cbb6810); fits N1.7 with `--map` |
| `dataset convert pusht out/pusht-bag --to mcap` | 206 episodes, 25,650 AV1 frames, 2.8 s |
| `dataset convert svla_so101_pickplace --to mcap` (no DST) | 50 episodes, 11,939 frames from two 640x480 AV1 cameras, 14.5 s, written to `svla_so101_pickplace-mcap` |
| pusht → MCAP → LeRobot v2.1, values compared | `observation.state` and `action` identical (max difference 0.0) |

## Addendum: against the served X-VLA after train's window (21:40 UTC)

Train said "window over" at 21:40Z. The merged build (worktree at main f4f3f6f), fresh `bash -l`, read-only (GET
`/info` only), raw in `686-slice2-human-raw.txt`: `tt-robotics status` shows X-VLA ready on chip 3 (:20000);
`dataset validate tests/fixtures/datasets/lerobot-v3-xvla --model xvla-base-p150` exit 0, "fits"; `dataset validate
svla_so101_pickplace --model xvla-base-p150 --json` exit 1, 5 fields named (the real SO-101 with its AV1 cameras
decoded), no suggestion (`up`/`side` are not close to `image`, so the card keeps the `KEY` template), and none of the
adapter's timing or demo notes in the report.
