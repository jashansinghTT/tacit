# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import pytest

from tt_robotics_sim import task
from tt_robotics_sim.dataset import build, inspect, lerobot_episodes
from tt_robotics_sim.datasets import lerobot as lr

CHECK = Path(__file__).with_name("lerobot_check.py")


@pytest.fixture(scope="module")
def ds(tmp_path_factory, sort2):
    root = tmp_path_factory.mktemp("ds")
    return build(task.v1_spec(sort2, "sk_test"), root / "ds_test", episodes=4, seed=0, workers=2, dart=False,  # DECISIONS 36
                 dataset_id="ds_test")


def _lerobot_python() -> str | None:
    try:
        import lerobot  # noqa: F401
        return sys.executable
    except ImportError:
        return os.environ.get("TT_ROBOTICS_LEROBOT_PYTHON")


def test_manifest(ds):
    assert ds["id"] == "ds_test" and ds["skill_id"] == "sk_test" and ds["episodes"] == 4
    assert ds["kept"] == ds["generator"]["k"] and ds["generator"]["n"] == 4
    assert ds["generator"]["ci"][0] <= ds["generator"]["rate"] <= ds["generator"]["ci"][1]
    assert ds["lerobot_validated"] and ds["formats"] == ["npz", "lerobot-v3"]
    assert ds["frames"] > 0 and ds["robot_hours"] == round(ds["frames"] / 30 / 3600, 3)
    assert ds["seeds"] == {"first": 1_000_000, "last": 1_000_003}
    assert ds["size_bytes"] > 0 and len(ds["task_hash"]) == 12
    root = Path(ds["path"])
    for name in ("task.json", "episodes.npz", "meta.json", "manifest.json", "lerobot/meta/info.json"):
        assert (root / name).exists(), name
    assert inspect(root, validate_lerobot=True)["lerobot_validated"]


def test_v3_layout_reads_back(ds):
    root = Path(ds["path"]) / "lerobot"
    info = json.loads((root / "meta" / "info.json").read_text())
    assert info["codebase_version"] == "v3.0" and info["total_episodes"] == ds["kept"]
    assert info["features"]["observation.state"]["shape"] == [13]
    assert info["features"]["observation.environment_state"]["shape"] == [14]
    assert info["features"]["action"]["shape"] == [8]
    t = pq.read_table(root / "data" / "chunk-000" / "file-000.parquet")
    assert t.num_rows == ds["frames"]
    # Frame 0 is the first kept episode's first step in episodes.npz.
    z = np.load(Path(ds["path"]) / "episodes.npz")
    first = int(np.argmax(z["success"]))
    s = z["starts"][first]
    want = np.concatenate([z["qpos"][s], z["tcp"][s], [z["yaw"][s]]]).astype(np.float32)
    assert np.allclose(t.column("observation.state")[0].as_py(), want)
    eps = pq.read_table(root / "meta" / "episodes" / "chunk-000" / "file-000.parquet").to_pylist()
    assert [e["episode_index"] for e in eps] == list(range(ds["kept"]))
    assert eps[0]["tasks"] == ["Put the bracket in the left bin, then put the bolt in the right bin"]
    st = json.loads((root / "meta" / "stats.json").read_text())
    assert set(st["action"]) >= {"min", "max", "mean", "std", "count", "q01", "q99"}


def test_v21_layout(ds, tmp_path):
    schema, eps = lerobot_episodes(ds["path"])
    root = lr.write_v21(tmp_path / "v21", schema, eps)
    v = lr.validate(root)
    assert v["ok"], v["errors"]
    assert v["version"] == "v2.1" and v["episodes"] == ds["kept"] and v["frames"] == ds["frames"]
    lines = (root / "meta" / "episodes_stats.jsonl").read_text().splitlines()
    assert len(lines) == ds["kept"] and "observation.state" in json.loads(lines[0])["stats"]
    assert (root / "data" / "chunk-000" / "episode_000000.parquet").exists()


def _corrupt_cases():
    def drop_data(r):
        next((r / "data").rglob("*.parquet")).unlink()

    def wrong_total(r):
        p = r / "meta" / "info.json"
        info = json.loads(p.read_text())
        info["total_frames"] += 1
        p.write_text(json.dumps(info))

    def tasks_without_index(r):
        p = r / "meta" / "tasks.parquet"
        pq.write_table(pq.read_table(p).replace_schema_metadata({}), p)

    def drop_stats(r):
        (r / "meta" / "stats.json").unlink()

    return [("data", drop_data), ("total_frames", wrong_total), ("index", tasks_without_index),
            ("stats.json", drop_stats)]


@pytest.mark.parametrize("needle, corrupt", _corrupt_cases(), ids=[c[0] for c in _corrupt_cases()])
def test_validator_catches_broken_datasets(ds, tmp_path, needle, corrupt):
    root = tmp_path / "broken"
    shutil.copytree(Path(ds["path"]) / "lerobot", root)
    corrupt(root)
    v = lr.validate(root)
    assert not v["ok"] and any(needle in e for e in v["errors"]), v["errors"]


def _run_check(mode: str, root: Path) -> dict:
    py = _lerobot_python()
    if not py:
        pytest.skip("LeRobot is not installed (set TT_ROBOTICS_LEROBOT_PYTHON to a Python with lerobot[dataset])")
    out = subprocess.run([py, "-I", str(CHECK), mode, str(root)], capture_output=True, text=True, timeout=600,
                         env={**os.environ, "HF_HUB_OFFLINE": "1"})
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_lerobot_loads_v3(ds):
    got = _run_check("v3", Path(ds["path"]) / "lerobot")
    assert got["episodes"] == ds["kept"] and got["frames"] == ds["frames"] and got["fps"] == 30
    t = pq.read_table(Path(ds["path"]) / "lerobot" / "data" / "chunk-000" / "file-000.parquet")
    assert np.allclose(got["frame0"]["observation.state"], t.column("observation.state")[0].as_py())
    assert got["task0"].startswith("Put the bracket")
    assert got["last_episode"] == ds["kept"] - 1


def test_lerobot_converts_and_loads_v21(ds, tmp_path):
    schema, eps = lerobot_episodes(ds["path"])
    root = lr.write_v21(tmp_path / "v21", schema, eps)
    got = _run_check("v21", root)
    assert got["episodes"] == ds["kept"] and got["frames"] == ds["frames"]


def _png(w: int, h: int, shade: int) -> bytes:
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (w, h), (shade, 0, 255 - shade)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.mark.parametrize("write", [lr.write_v3, lr.write_v21])
def test_camera_frames_are_image_features(tmp_path, write):
    """Frames stored in the data files (LeRobot's `image` dtype), with LeRobot's per-channel statistics."""
    frames = [_png(32, 18, i * 40) for i in range(5)]
    schema = lr.Schema(fps=15, robot_type="test", names={"observation.state": ["a", "b"], "action": ["c"]},
                       images={"observation.images.front": (18, 32)})
    ep = lr.Episode({"observation.state": np.zeros((5, 2)), "action": np.ones((5, 1))}, "look",
                    images={"observation.images.front": frames})
    root = write(tmp_path / "ds", schema, [ep])
    assert lr.validate(root)["ok"]
    info = json.loads((root / "meta" / "info.json").read_text())
    assert info["features"]["observation.images.front"] == {"dtype": "image", "shape": [18, 32, 3],
                                                            "names": ["height", "width", "channel"]}
    data = next((root / "data").glob("**/*.parquet"))
    t = pq.read_table(data)
    assert [x["bytes"] for x in t.column("observation.images.front").to_pylist()] == frames
    hf = json.loads(t.schema.metadata[b"huggingface"])["info"]["features"]
    assert hf["observation.images.front"] == {"_type": "Image"}
    st = json.loads((root / "meta" / "stats.json").read_text())["observation.images.front"]
    assert np.array(st["mean"]).shape == (3, 1, 1) and st["count"] == [5]


def test_tasks_with_an_unnamed_index_as_lerobot_writes_them(tmp_path):
    """LeRobot's tasks.parquet keeps the task strings as an unnamed pandas index (__index_level_0__)."""
    import pyarrow as pa

    schema = lr.Schema(fps=10, robot_type="test", names={"observation.state": ["a"], "action": ["b"]})
    root = lr.write_v3(tmp_path / "ds", schema, [lr.Episode({"observation.state": np.zeros((3, 1)),
                                                             "action": np.zeros((3, 1))}, "push the T")])
    meta = {"index_columns": ["__index_level_0__"], "columns": [], "column_indexes": []}
    t = pa.table({"task_index": pa.array([0], type=pa.int64()), "__index_level_0__": pa.array(["push the T"])})
    pq.write_table(t.replace_schema_metadata({b"pandas": json.dumps(meta).encode()}), root / "meta" / "tasks.parquet")
    assert lr.validate(root)["ok"], lr.validate(root)["errors"]
