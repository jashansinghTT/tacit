# The M1 gate datasets, loaded by LeRobot itself

LeRobot 0.7.0 (`lerobot[dataset]`, in a separate venv `~/tacit-wt/v2-robot/.venv-lerobot`), offline
(`HF_HUB_OFFLINE=1`), with `sim/tests/lerobot_check.py` (`LeRobotDataset("local/…", root=…)`, then items 0
and N-1):

| Dataset | Layout | LeRobot result |
|---|---|---|
| sort2 gate dataset (`data/m1/sort2/dataset/lerobot`) | v3.0 as written by `tacit-sim dataset build` | loads: 869 episodes, 605,128 frames, fps 30, last item from episode 868 |
| kit3 gate dataset (`data/m1/kit3/dataset/lerobot`) | v3.0 | loads: 791 episodes, 801,480 frames, fps 30 |
| sort2, `tacit-sim export --format lerobot-v21` (874 files) | v2.1 | LeRobot's own `convert_dataset_v21_to_v30` converts it, then it loads: 869 episodes, 605,128 frames |

Frame 0's `observation.state` (13 values) equals the first kept episode's first step in `episodes.npz`
(checked in `sim/tests/test_datasets_lerobot.py`, which runs the same check on a small dataset in CI when
`TACIT_LEROBOT_PYTHON` is set).
