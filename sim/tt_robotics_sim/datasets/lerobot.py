# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""LeRobot datasets: v3.0 (LeRobot >= 0.4, the default) and v2.1 (GR00T, older tools), plus a validator.

Layouts follow what LeRobot itself writes (checked against `LeRobotDataset.create` in LeRobot 0.7):

v3.0  meta/info.json, meta/stats.json, meta/tasks.parquet (index: task), meta/episodes/chunk-000/
      file-000.parquet (per-episode offsets and stats), data/chunk-XXX/file-YYY.parquet (many
      episodes per file)
v2.1  meta/info.json, meta/episodes.jsonl, meta/tasks.jsonl, meta/episodes_stats.jsonl, meta/stats.json,
      data/chunk-XXX/episode_NNNNNN.parquet (one file per episode)

Frames (`Frames`) are plain arrays per feature, one block per episode; camera frames (`Schema.images`,
`Episode.images`) are encoded PNG or JPEG images stored in the data files (LeRobot's `image` dtype).
`validate(root)` checks the layout without LeRobot installed; tests also load the result with LeRobot when it
is available.
"""

from __future__ import annotations

import io
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

V3 = "v3.0"
V21 = "v2.1"
CHUNK_SIZE = 1000                # files per chunk directory
FRAMES_PER_FILE = 300_000        # v3 data file roll-over (LeRobot's 100 MB default, state-only)
QUANTILES = (0.01, 0.10, 0.50, 0.90, 0.99)
INDEX_FEATURES = {
    "timestamp": {"dtype": "float32", "shape": [1], "names": None},
    "frame_index": {"dtype": "int64", "shape": [1], "names": None},
    "episode_index": {"dtype": "int64", "shape": [1], "names": None},
    "index": {"dtype": "int64", "shape": [1], "names": None},
    "task_index": {"dtype": "int64", "shape": [1], "names": None},
}
IMAGE_TYPE = pa.struct([("bytes", pa.binary()), ("path", pa.string())])   # how datasets stores an image


@dataclass
class Episode:
    """One episode's frames: `features` maps a feature key to an array [frames, dim] (float32)."""

    features: dict[str, np.ndarray]
    task: str
    extra: dict = field(default_factory=dict)      # per-episode metadata kept in tt-robotics's manifest
    images: dict[str, list[bytes]] = field(default_factory=dict)   # camera key -> one PNG/JPEG per frame

    @property
    def length(self) -> int:
        return len(next(iter(self.features.values())))


@dataclass
class Schema:
    fps: int
    robot_type: str
    names: dict[str, list[str]]                    # feature key -> per-dimension names
    notes: dict = field(default_factory=dict)      # written to info.json under "tt_robotics"
    images: dict[str, tuple[int, int]] = field(default_factory=dict)   # camera key -> (height, width)

    def features(self) -> dict:
        out = {k: {"dtype": "float32", "shape": [len(v)], "names": list(v)} for k, v in self.names.items()}
        cams = {k: {"dtype": "image", "shape": [h, w, 3], "names": ["height", "width", "channel"]}
                for k, (h, w) in self.images.items()}
        return {**out, **cams, **INDEX_FEATURES}


# ---------------------------------------------------------------------------------------- helpers

def _fixed(arr: np.ndarray) -> pa.Array:
    """A feature's column: a fixed-size list per frame, or a plain float for a one-dimensional feature (LeRobot
    reads shape [1] as a scalar Value, and refuses a list there)."""
    arr = np.ascontiguousarray(arr, dtype=np.float32)
    if arr.shape[1] == 1:
        return pa.array(arr[:, 0])
    return pa.FixedSizeListArray.from_arrays(pa.array(arr.ravel()), arr.shape[1])


def _hf_metadata(schema: Schema) -> bytes:
    feats = {k: {"feature": {"dtype": "float32", "_type": "Value"}, "length": len(v), "_type": "List"}
             if len(v) > 1 else {"dtype": "float32", "_type": "Value"} for k, v in schema.names.items()}
    feats.update({k: {"_type": "Image"} for k in schema.images})
    feats["timestamp"] = {"dtype": "float32", "_type": "Value"}
    for k in ("frame_index", "episode_index", "index", "task_index"):
        feats[k] = {"dtype": "int64", "_type": "Value"}
    return json.dumps({"info": {"features": feats}}).encode()


def _table(schema: Schema, ep: Episode, ep_index: int, start: int, task_index: int) -> pa.Table:
    n = ep.length
    cols = {k: _fixed(ep.features[k]) for k in schema.names}
    cols.update({k: pa.array([{"bytes": b, "path": None} for b in ep.images[k]], type=IMAGE_TYPE)
                 for k in schema.images})
    cols.update({
        "timestamp": pa.array(np.arange(n, dtype=np.float32) / np.float32(schema.fps)),
        "frame_index": pa.array(np.arange(n, dtype=np.int64)),
        "episode_index": pa.array(np.full(n, ep_index, dtype=np.int64)),
        "index": pa.array(np.arange(start, start + n, dtype=np.int64)),
        "task_index": pa.array(np.full(n, task_index, dtype=np.int64)),
    })
    t = pa.table(cols)
    return t.replace_schema_metadata({b"huggingface": _hf_metadata(schema)})


def _columns(schema: Schema, ep: Episode, ep_index: int, start: int, task_index: int) -> dict[str, np.ndarray]:
    n = ep.length
    out = {k: np.asarray(ep.features[k], dtype=np.float64) for k in schema.names}
    out["timestamp"] = (np.arange(n, dtype=np.float32) / np.float32(schema.fps)).astype(np.float64)[:, None]
    out["frame_index"] = np.arange(n, dtype=np.float64)[:, None]
    out["episode_index"] = np.full((n, 1), ep_index, dtype=np.float64)
    out["index"] = np.arange(start, start + n, dtype=np.float64)[:, None]
    out["task_index"] = np.full((n, 1), task_index, dtype=np.float64)
    return out


def image_stats(frames: list[bytes], quantiles: bool = True, side: int = 64, most: int = 100) -> dict:
    """LeRobot's statistics of a camera: per channel over the pixels (0-1) of up to `most` frames, each scaled down
    to about `side` pixels; every value has shape [3, 1, 1] and `count` is the number of frames."""
    from PIL import Image

    step = max(1, len(frames) // most)
    pixels = []
    for b in frames[::step]:
        with Image.open(io.BytesIO(b)) as im:
            im = im.convert("RGB")
            im.thumbnail((side, side))
            pixels.append(np.asarray(im, dtype=np.float64).reshape(-1, 3) / 255.0)
    out = feature_stats(np.concatenate(pixels), quantiles)
    out = {k: [[[v]] for v in vals] for k, vals in out.items() if k != "count"}
    out["count"] = [len(frames)]
    return out


def feature_stats(a: np.ndarray, quantiles: bool = True) -> dict:
    a = np.asarray(a, dtype=np.float64)
    if a.ndim == 1:
        a = a[:, None]
    out = {"min": a.min(0).tolist(), "max": a.max(0).tolist(), "mean": a.mean(0).tolist(),
           "std": a.std(0).tolist(), "count": [int(len(a))]}
    if quantiles:
        for q in QUANTILES:
            out[f"q{round(q * 100):02d}"] = np.quantile(a, q, axis=0).tolist()
    return out


def _tasks(episodes: list[Episode]) -> list[str]:
    tasks: list[str] = []
    for ep in episodes:
        if ep.task not in tasks:
            tasks.append(ep.task)
    return tasks


def _info(schema: Schema, version: str, episodes: list[Episode], n_files: int | None = None) -> dict:
    total = sum(e.length for e in episodes)
    info = {"codebase_version": version, "robot_type": schema.robot_type, "fps": schema.fps,
            "features": schema.features(), "total_episodes": len(episodes), "total_frames": int(total),
            "total_tasks": len(_tasks(episodes)), "chunks_size": CHUNK_SIZE,
            "splits": {"train": f"0:{len(episodes)}"}}
    if version == V3:
        info.update(data_files_size_in_mb=100, video_files_size_in_mb=200,
                    data_path="data/chunk-{chunk_index:03d}/file-{file_index:03d}.parquet", video_path=None)
    else:
        info.update(total_videos=0, total_chunks=max(1, -(-len(episodes) // CHUNK_SIZE)),
                    data_path="data/chunk-{episode_chunk:03d}/episode_{episode_index:06d}.parquet", video_path=None)
    if schema.notes:
        info["tt_robotics"] = schema.notes
    return info


# ---------------------------------------------------------------------------------------- writers

def write_v3(root, schema: Schema, episodes: list[Episode]) -> Path:
    """Write a LeRobot v3.0 dataset. Returns the root."""
    root = Path(root)
    (root / "meta" / "episodes" / "chunk-000").mkdir(parents=True, exist_ok=True)
    tasks = _tasks(episodes)
    rows: list[dict] = []
    all_cols: dict[str, list[np.ndarray]] = {}
    all_images: dict[str, list[bytes]] = {}
    writer = None
    file_idx, file_frames, start = 0, 0, 0

    def path_for(i: int) -> Path:
        p = root / "data" / f"chunk-{i // CHUNK_SIZE:03d}" / f"file-{i % CHUNK_SIZE:03d}.parquet"
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    try:
        for i, ep in enumerate(episodes):
            if writer is not None and file_frames + ep.length > FRAMES_PER_FILE:
                writer.close()
                writer, file_idx, file_frames = None, file_idx + 1, 0
            t_idx = tasks.index(ep.task)
            table = _table(schema, ep, i, start, t_idx)
            if writer is None:
                writer = pq.ParquetWriter(path_for(file_idx), table.schema)
            writer.write_table(table)
            cols = _columns(schema, ep, i, start, t_idx)
            row = {"episode_index": i, "tasks": [ep.task], "length": ep.length,
                   "data/chunk_index": file_idx // CHUNK_SIZE, "data/file_index": file_idx % CHUNK_SIZE,
                   "dataset_from_index": start, "dataset_to_index": start + ep.length}
            for k, v in cols.items():
                for s, val in feature_stats(v).items():
                    row[f"stats/{k}/{s}"] = val
                all_cols.setdefault(k, []).append(v)
            for k in schema.images:
                for s, val in image_stats(ep.images[k]).items():
                    row[f"stats/{k}/{s}"] = val
                all_images.setdefault(k, []).extend(ep.images[k])
            row["meta/episodes/chunk_index"] = 0
            row["meta/episodes/file_index"] = 0
            rows.append(row)
            start += ep.length
            file_frames += ep.length
    finally:
        if writer is not None:
            writer.close()
    if rows:
        pq.write_table(pa.Table.from_pylist(rows), root / "meta" / "episodes" / "chunk-000" / "file-000.parquet")
    stats = {k: feature_stats(np.concatenate(v)) for k, v in all_cols.items()}
    stats.update({k: image_stats(v) for k, v in all_images.items()})
    (root / "meta" / "stats.json").write_text(json.dumps(stats))
    _write_tasks_parquet(root / "meta" / "tasks.parquet", tasks)
    (root / "meta" / "info.json").write_text(json.dumps(_info(schema, V3, episodes), indent=1))
    return root


def _write_tasks_parquet(path: Path, tasks: list[str]) -> None:
    """tasks.parquet as pandas writes it: task_index column, task strings as the index."""
    pandas_meta = {
        "index_columns": ["task"],
        "column_indexes": [{"name": None, "field_name": None, "pandas_type": "unicode", "numpy_type": "object",
                            "metadata": {"encoding": "UTF-8"}}],
        "columns": [{"name": "task_index", "field_name": "task_index", "pandas_type": "int64",
                     "numpy_type": "int64", "metadata": None},
                    {"name": "task", "field_name": "task", "pandas_type": "unicode", "numpy_type": "object",
                     "metadata": None}],
        "attributes": {}, "creator": {"library": "pyarrow", "version": pa.__version__}, "pandas_version": "2.2.0",
    }
    t = pa.table({"task_index": pa.array(range(len(tasks)), type=pa.int64()), "task": pa.array(tasks, type=pa.string())})
    pq.write_table(t.replace_schema_metadata({b"pandas": json.dumps(pandas_meta).encode()}), path)


def write_v21(root, schema: Schema, episodes: list[Episode]) -> Path:
    """Write a LeRobot v2.1 dataset (one Parquet file per episode). Returns the root."""
    root = Path(root)
    (root / "meta").mkdir(parents=True, exist_ok=True)
    tasks = _tasks(episodes)
    ep_lines, stat_lines = [], []
    all_cols: dict[str, list[np.ndarray]] = {}
    all_images: dict[str, list[bytes]] = {}
    start = 0
    for i, ep in enumerate(episodes):
        t_idx = tasks.index(ep.task)
        p = root / "data" / f"chunk-{i // CHUNK_SIZE:03d}" / f"episode_{i:06d}.parquet"
        p.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(_table(schema, ep, i, start, t_idx), p)
        cols = _columns(schema, ep, i, start, t_idx)
        ep_lines.append({"episode_index": i, "tasks": [ep.task], "length": ep.length})
        ep_stats = {k: feature_stats(v, quantiles=False) for k, v in cols.items()}
        ep_stats.update({k: image_stats(ep.images[k], quantiles=False) for k in schema.images})
        stat_lines.append({"episode_index": i, "stats": ep_stats})
        for k, v in cols.items():
            all_cols.setdefault(k, []).append(v)
        for k in schema.images:
            all_images.setdefault(k, []).extend(ep.images[k])
        start += ep.length
    (root / "meta" / "info.json").write_text(json.dumps(_info(schema, V21, episodes), indent=1))
    (root / "meta" / "tasks.jsonl").write_text("".join(json.dumps({"task_index": i, "task": t}) + "\n"
                                                       for i, t in enumerate(tasks)))
    (root / "meta" / "episodes.jsonl").write_text("".join(json.dumps(x) + "\n" for x in ep_lines))
    (root / "meta" / "episodes_stats.jsonl").write_text("".join(json.dumps(x) + "\n" for x in stat_lines))
    stats = {k: feature_stats(np.concatenate(v), quantiles=False) for k, v in all_cols.items()}
    stats.update({k: image_stats(v, quantiles=False) for k, v in all_images.items()})
    (root / "meta" / "stats.json").write_text(json.dumps(stats))
    return root


# ---------------------------------------------------------------------------------------- validation

REQUIRED_INFO = ("codebase_version", "fps", "features", "total_episodes", "total_frames", "total_tasks",
                 "chunks_size", "data_path", "splits")


def validate(root) -> dict:
    """Check a LeRobot v3.0 or v2.1 dataset on disk. Returns {ok, version, episodes, frames, errors, checks}."""
    root = Path(root)
    errors: list[str] = []
    checks: list[str] = []
    try:
        info = json.loads((root / "meta" / "info.json").read_text())
    except (OSError, json.JSONDecodeError) as e:
        return {"ok": False, "version": None, "episodes": 0, "frames": 0, "errors": [f"meta/info.json: {e}"],
                "checks": []}
    missing = [k for k in REQUIRED_INFO if k not in info]
    if missing:
        errors.append(f"meta/info.json is missing {', '.join(missing)}")
    version = info.get("codebase_version")
    feats = info.get("features", {})
    for k in INDEX_FEATURES:
        if k not in feats:
            errors.append(f"features: {k} is missing")
    vector = {k: f for k, f in feats.items()        # numbers per frame; flags (next.done) and strings are not checked
              if f.get("dtype") not in ("video", "image", "bool", "string") and k not in INDEX_FEATURES}
    checks.append("info")
    if version == V3:
        n_eps, n_frames = _validate_v3(root, info, vector, errors, checks)
    elif version == V21:
        n_eps, n_frames = _validate_v21(root, info, vector, errors, checks)
    else:
        errors.append(f"codebase_version {version!r} is not {V3} or {V21}")
        n_eps = n_frames = 0
    if not errors:
        if n_eps != info.get("total_episodes"):
            errors.append(f"total_episodes says {info.get('total_episodes')}, found {n_eps}")
        if n_frames != info.get("total_frames"):
            errors.append(f"total_frames says {info.get('total_frames')}, found {n_frames}")
    stats_path = root / "meta" / "stats.json"
    if stats_path.exists():
        st = json.loads(stats_path.read_text())
        for k in list(vector) + list(INDEX_FEATURES):
            for s in ("min", "max", "mean", "std", "count"):
                if s not in st.get(k, {}):
                    errors.append(f"meta/stats.json: {k}.{s} is missing")
                    break
        checks.append("stats")
    elif version == V3:
        errors.append("meta/stats.json is missing")
    return {"ok": not errors, "version": version, "episodes": n_eps, "frames": n_frames, "errors": errors[:20],
            "checks": checks}


def _check_frames(t: pa.Table, vector: dict, fps: float, ep_index: int, length: int, start: int,
                  where: str, errors: list[str]) -> None:
    if t.num_rows != length:
        errors.append(f"{where}: episode {ep_index} has {t.num_rows} rows, metadata says {length}")
        return
    for k, f in vector.items():
        if k not in t.column_names:
            errors.append(f"{where}: column {k} is missing")
            continue
        typ = t.schema.field(k).type
        want = int(f["shape"][0])
        if want == 1 and pa.types.is_floating(typ):
            vals = np.asarray(t.column(k).to_numpy())
        elif (pa.types.is_fixed_size_list(typ) and typ.list_size == want) or pa.types.is_list(typ):
            vals = np.asarray(t.column(k).combine_chunks().flatten().to_numpy(zero_copy_only=False))
        else:
            errors.append(f"{where}: {k} should be {'a float' if want == 1 else f'a list of {want}'}")
            continue
        if vals.size != want * length:
            errors.append(f"{where}: {k} has {vals.size} values, expected {want * length}")
        elif not np.isfinite(vals).all():
            errors.append(f"{where}: {k} has non-finite values")
    fi = t.column("frame_index").to_numpy()
    if not np.array_equal(fi, np.arange(length)):
        errors.append(f"{where}: frame_index of episode {ep_index} is not 0..{length - 1}")
    idx = t.column("index").to_numpy()
    if not np.array_equal(idx, np.arange(start, start + length)):
        errors.append(f"{where}: index of episode {ep_index} is not {start}..{start + length - 1}")
    ts = t.column("timestamp").to_numpy()
    if np.abs(ts - fi / fps).max(initial=0.0) > 1e-4:
        errors.append(f"{where}: timestamps of episode {ep_index} do not match frame_index / fps")


def _validate_v3(root: Path, info: dict, vector: dict, errors: list[str], checks: list[str]) -> tuple[int, int]:
    ep_dir = root / "meta" / "episodes"
    files = sorted(ep_dir.glob("*/*.parquet"))
    if not files:
        errors.append("meta/episodes/*/*.parquet is missing")
        return 0, 0
    eps = pa.concat_tables([pq.read_table(f) for f in files]).to_pylist()
    tp = root / "meta" / "tasks.parquet"
    if not tp.exists():
        errors.append("meta/tasks.parquet is missing")
        tasks = []
    else:
        tt = pq.read_table(tp)
        meta = json.loads((tt.schema.metadata or {}).get(b"pandas", b"{}") or b"{}")
        index = meta.get("index_columns") or []         # LeRobot leaves the index unnamed (__index_level_0__)
        col = index[0] if len(index) == 1 and isinstance(index[0], str) and index[0] in tt.column_names else None
        if col is None:
            errors.append("meta/tasks.parquet: the task strings must be the index (pandas index_columns)")
        tasks = tt.column(col).to_pylist() if col else []
        if tt.column("task_index").to_pylist() != list(range(len(tasks))):
            errors.append("meta/tasks.parquet: task_index must be 0..N-1")
    checks.append("tasks")
    by_file: dict[tuple[int, int], list[dict]] = {}
    start = 0
    for i, ep in enumerate(sorted(eps, key=lambda e: e["episode_index"])):
        if ep["episode_index"] != i:
            errors.append(f"meta/episodes: episode_index {ep['episode_index']} where {i} was expected")
            break
        if ep["dataset_from_index"] != start or ep["dataset_to_index"] != start + ep["length"]:
            errors.append(f"meta/episodes: episode {i} offsets do not follow the previous episode")
        for t in ep.get("tasks") or []:
            if t not in tasks:
                errors.append(f"meta/episodes: episode {i} names an unknown task {t!r}")
        by_file.setdefault((ep["data/chunk_index"], ep["data/file_index"]), []).append(ep)
        start += ep["length"]
    checks.append("episodes")
    fps = float(info.get("fps") or 0) or 1.0
    for (c, f), group in sorted(by_file.items()):
        p = root / info["data_path"].format(chunk_index=c, file_index=f)
        if not p.exists():
            errors.append(f"{p.relative_to(root)} is missing")
            continue
        t = pq.read_table(p)
        epi = t.column("episode_index").to_numpy()
        for ep in group:
            rows = np.nonzero(epi == ep["episode_index"])[0]
            sub = t.take(pa.array(rows))
            _check_frames(sub, vector, fps, ep["episode_index"], ep["length"], ep["dataset_from_index"],
                          str(p.relative_to(root)), errors)
    checks.append("data")
    return len(eps), int(start)


def _validate_v21(root: Path, info: dict, vector: dict, errors: list[str], checks: list[str]) -> tuple[int, int]:
    def lines(name: str) -> list[dict]:
        p = root / "meta" / name
        if not p.exists():
            errors.append(f"meta/{name} is missing")
            return []
        return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]

    eps = lines("episodes.jsonl")
    tasks = {t["task"]: t["task_index"] for t in lines("tasks.jsonl")}
    ep_stats = {s["episode_index"] for s in lines("episodes_stats.jsonl")}
    checks += ["episodes", "tasks"]
    fps = float(info.get("fps") or 0) or 1.0
    start = 0
    for i, ep in enumerate(sorted(eps, key=lambda e: e["episode_index"])):
        if ep["episode_index"] != i:
            errors.append(f"meta/episodes.jsonl: episode_index {ep['episode_index']} where {i} was expected")
            break
        if i not in ep_stats:
            errors.append(f"meta/episodes_stats.jsonl: episode {i} has no stats")
        for t in ep.get("tasks") or []:
            if t not in tasks:
                errors.append(f"meta/episodes.jsonl: episode {i} names an unknown task {t!r}")
        p = root / info["data_path"].format(episode_chunk=i // int(info.get("chunks_size") or CHUNK_SIZE),
                                            episode_index=i)
        if not p.exists():
            errors.append(f"{p.relative_to(root)} is missing")
        else:
            _check_frames(pq.read_table(p), vector, fps, i, ep["length"], start, str(p.relative_to(root)), errors)
        start += ep["length"]
    checks.append("data")
    return len(eps), int(start)
