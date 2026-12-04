# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Load a dataset with LeRobot itself (run with a Python that has `lerobot[dataset]`).

    python -I lerobot_check.py v3 <root>         -> JSON {episodes, frames, frame0, keys}
    python -I lerobot_check.py v21 <root>        -> converts a copy to v3.0 with LeRobot's converter, then loads it

Used by tests/test_datasets_lerobot.py through TT_ROBOTICS_LEROBOT_PYTHON; not part of the package.
"""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")


def load(root: Path) -> dict:
    from lerobot.datasets.lerobot_dataset import LeRobotDataset

    ds = LeRobotDataset("local/tt-robotics-check", root=root)
    item = ds[0]
    last = ds[len(ds) - 1]
    return {"episodes": ds.num_episodes, "frames": ds.num_frames, "fps": ds.fps,
            "frame0": {k: item[k].tolist() for k in ("observation.state", "action")},
            "task0": item["task"], "last_episode": int(last["episode_index"]),
            "keys": sorted(k for k in item if not k.startswith("_"))}


def main() -> None:
    mode, root = sys.argv[1], Path(sys.argv[2])
    if mode == "v3":
        print(json.dumps(load(root)))
        return
    from lerobot.scripts.convert_dataset_v21_to_v30 import convert_dataset

    work = Path(tempfile.mkdtemp(prefix="tt-robotics-v21-"))
    copy = work / "ds"
    shutil.copytree(root, copy)
    convert_dataset("local/tt-robotics-check", root=copy, push_to_hub=False)
    print(json.dumps(load(copy)))


if __name__ == "__main__":
    main()
