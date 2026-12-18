# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""What a dataset holds, read without loading it: cameras (frame size), state and action vectors (width), rate,
episodes, frames and task strings.

    ds = read("path/to/dataset")      # a LeRobot dataset or a ROS 2 bag
    ds.cameras, ds.state, ds.actions  # Streams, each with the name a policy's field is matched by

Two formats, the ones robot learning uses:

- **LeRobot** v3.0 and v2.1: `meta/info.json` names the features. Cameras are the `image` and `video` features
  (`observation.images.<camera>`), state is `observation.state` or `observation.state.<group>`, actions are `action`
  or `action.<group>`. With GR00T's `meta/modality.json`, its camera names and groups (slices of those vectors) are
  used instead. The layout is checked with the simulator's LeRobot validator.
- **ROS 2 bags in MCAP storage** (rosbag2's default since Iron): one `.mcap` file, a rosbag2 directory
  (`metadata.yaml`), or a directory of episodes (`.mcap` files or rosbag2 directories, one episode each). Cameras are
  `sensor_msgs/msg/Image` and `CompressedImage` topics, named by the topic without its `image_raw`/`compressed` tail;
  vectors are `JointState` (positions), `Float64MultiArray`/`Float32MultiArray` and `Float64`/`Float32` topics,
  named by their last segment, and they are actions when a segment says so (`action`, `command`, `cmd`, `target`,
  `goal`); a `String` topic named `task`, `instruction` or `prompt` holds the instruction.

ROS 1 bags and rosbag2's SQLite storage raise `Unsupported` with the converter to use (`rosbags-convert`). Only the
first frame of each camera and the first row of each vector are decoded.
"""
from __future__ import annotations

import io
import json
import re
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any

INDEX = ("timestamp", "frame_index", "episode_index", "index", "task_index")
ACTION_WORDS = {"action", "actions", "command", "commands", "cmd", "target", "goal"}
INSTRUCTION_TOPICS = {"task", "instruction", "prompt", "language_instruction", "task_description"}
CAMERA_TAIL = {"compressed", "image_raw", "image_rect", "image_rect_color", "image_color", "image", "color", "rgb"}
IMAGE_TYPES = ("sensor_msgs/msg/Image", "sensor_msgs/msg/CompressedImage")
VECTOR_TYPES = ("sensor_msgs/msg/JointState", "std_msgs/msg/Float64MultiArray", "std_msgs/msg/Float32MultiArray",
                "std_msgs/msg/Float64", "std_msgs/msg/Float32")
MAX_TASKS = 1000
#: What LeRobot's own loader keeps or checks but neither the frames nor their fit to a policy depend on: statistics
#: and totals. GR00T's LeRobot datasets, read by GR00T's loader, often leave them out.
BOOKKEEPING = re.compile(r"meta/stats\.json|episodes_stats|^total_(episodes|frames) says|"
                         r"^meta/info\.json is missing "
                         r"((total_episodes|total_frames|total_tasks|chunks_size|splits)(, )?)+$")
CONVERT_ROS = "rosbags-convert --src BAG --dst OUT.mcap --dst-storage mcap   (pip install rosbags)"


class NotADataset(ValueError):
    """PATH is neither a LeRobot dataset nor a ROS 2 bag."""


class Unsupported(Exception):
    """A dataset kind this build does not read; `next_step` says how to get one it does."""

    def __init__(self, message: str, next_step: str):
        super().__init__(message)
        self.next_step = next_step


@dataclass
class Stream:
    """One camera, or one group of values per step, as the dataset holds it."""

    key: str                       # LeRobot feature key or ROS topic
    kind: str                      # "camera" | "state" | "action" | "other"
    name: str                      # the name a policy's field is matched by
    width: int                     # values per step; a camera's frame width in pixels
    height: int | None = None      # a camera's frame height in pixels
    start: int | None = None       # a slice [start, end) of the vector at `key` (modality.json, --map)
    end: int | None = None
    encoding: str | None = None    # a camera's frames: "video", "image" (in the data files) or its ROS message type
    fps: float | None = None
    sample: Any = field(default=None, repr=False)   # the first row (floats), or a camera's first frame (bytes)

    @property
    def source(self) -> str:
        return self.key if self.start is None else f"{self.key}[{self.start}:{self.end}]"

    def part(self, start: int, end: int, name: str, kind: str) -> Stream:
        """Values [start, end) of this whole vector, as their own group."""
        sample = self.sample[start:end] if isinstance(self.sample, list) else None
        return replace(self, kind=kind, name=name, width=end - start, start=start, end=end, sample=sample)

    def to_dict(self) -> dict:
        d = {k: v for k, v in asdict(self).items() if k != "sample"}
        d["source"] = self.source
        return d


@dataclass
class Dataset:
    path: str
    format: str                    # "lerobot" | "ros2"
    version: str | None            # LeRobot's codebase_version; "mcap" for a ROS 2 bag
    episodes: int
    frames: int
    fps: float | None
    layout: str                    # where the names come from: "meta/modality.json", "feature names", "topic names"
    streams: list[Stream]          # cameras, state and action groups, as a policy's fields are matched
    keys: dict[str, Stream]        # every camera and whole vector by key (what --map names)
    tasks: list[str]
    problems: list[str] = field(default_factory=list)   # the dataset's own layout is broken: it cannot be read right
    ignored: list[str] = field(default_factory=list)    # keys or topics that are neither a camera nor numbers
    bookkeeping: list[str] = field(default_factory=list)  # what LeRobot's loader also wants (BOOKKEEPING)
    notes: list[str] = field(default_factory=list)        # what this reader could not look at, and why

    def of(self, kind: str) -> list[Stream]:
        return [s for s in self.streams if s.kind == kind]

    @property
    def cameras(self) -> list[Stream]:
        return self.of("camera")

    @property
    def state(self) -> list[Stream]:
        return self.of("state")

    @property
    def actions(self) -> list[Stream]:
        return self.of("action")

    def summary(self) -> str:
        what = {"lerobot": f"LeRobot {self.version}", "ros2": "ROS 2 bag (MCAP)"}[self.format]
        rate = f", {self.fps:g} fps" if self.fps else ""
        return f"{what}: {_n(self.episodes, 'episode')}, {_n(self.frames, 'frame')}{rate}"

    def to_dict(self) -> dict:
        longest = max((len(t) for t in self.tasks), default=0)
        return {"path": self.path, "summary": self.summary(), "format": self.format, "version": self.version,
                "episodes": self.episodes,
                "frames": self.frames, "fps": self.fps, "layout": self.layout,
                "cameras": [s.to_dict() for s in self.cameras], "state": [s.to_dict() for s in self.state],
                "actions": [s.to_dict() for s in self.actions],
                "tasks": {"count": len(self.tasks), "examples": self.tasks[:5], "longest_chars": longest},
                "problems": self.problems, "bookkeeping": self.bookkeeping, "ignored": self.ignored,
                "notes": self.notes}


def _n(k: int, word: str) -> str:
    return f"{k:,} {word}{'' if k == 1 else 's'}"


def read(path: str | Path) -> Dataset:
    """The layout of the dataset at `path`. Raises NotADataset (also for one this user cannot read), or Unsupported
    (ROS 1, rosbag2 SQLite)."""
    p = Path(path).expanduser()
    if not p.exists():
        raise NotADataset(f"{path}: no such file or directory")
    try:
        if (p / "meta" / "info.json").is_file():
            return _lerobot(p)
        return _ros2(p)
    except OSError as e:   # a directory or file this user may not read (`dataset validate /tmp`)
        raise NotADataset(f"{path}: cannot read {e.filename or p}: {e.strerror or e}") from None


# ------------------------------------------------------------------------------------------------ LeRobot

def _hw(feat: dict) -> tuple[int, int] | None:
    """(height, width) of an image or video feature."""
    shape, names = list(feat.get("shape") or []), feat.get("names")
    if isinstance(names, list) and "height" in names and "width" in names and len(names) == len(shape):
        return int(shape[names.index("height")]), int(shape[names.index("width")])
    vi = feat.get("info") or feat.get("video_info") or {}
    if vi.get("video.height") and vi.get("video.width"):
        return int(vi["video.height"]), int(vi["video.width"])
    if len(shape) == 3:
        if shape[0] in (1, 3, 4) and shape[2] not in (1, 3, 4):     # channels first
            return int(shape[1]), int(shape[2])
        return int(shape[0]), int(shape[1])
    return None


def _role(key: str) -> tuple[str, str]:
    """A LeRobot vector's kind and name: observation.state[.<group>] is state, action[.<group>] is an action."""
    for prefix, kind in (("observation.state", "state"), ("action", "action")):
        if key == prefix:
            return kind, prefix.rsplit(".", 1)[-1]
        if key.startswith(prefix + "."):
            return kind, key[len(prefix) + 1:]
    return "other", key


def _camera_name(key: str) -> str:
    if key.startswith("observation.images."):
        return key[len("observation.images."):]
    return key.removeprefix("observation.")


def _first_row(path: Path, columns: list[str]) -> dict:
    import pyarrow.parquet as pq

    pf = pq.ParquetFile(path)
    cols = [c for c in columns if c in pf.schema_arrow.names]
    for batch in pf.iter_batches(batch_size=1, columns=cols):
        if batch.num_rows:
            return batch.to_pylist()[0]
    return {}


def _flat(v: Any) -> list[float] | None:
    import numpy as np

    try:
        a = np.asarray(v, dtype=np.float64).ravel()
    except (TypeError, ValueError):
        return None
    return a.tolist()


def _lerobot_tasks(root: Path) -> list[str]:
    p = root / "meta" / "tasks.parquet"
    if p.is_file():
        import pyarrow.parquet as pq

        t = pq.read_table(p)
        col = "task" if "task" in t.column_names else "__index_level_0__"
        return [str(x) for x in t.column(col).to_pylist()] if col in t.column_names else []
    p = root / "meta" / "tasks.jsonl"
    if p.is_file():
        return [str(json.loads(x).get("task", "")) for x in p.read_text().splitlines() if x.strip()]
    return []


def _first_video_frame(root: Path, key: str, hw: tuple[int, int], problems: list[str],
                       notes: list[str]) -> tuple[bytes | None, tuple[int, int]]:
    """Episode 0's first frame of a video camera, and the frame size to use: the decoded one (a size that differs
    from meta/info.json is a problem), or meta/info.json's when the video cannot be decoded here (a note)."""
    from .video import VideoError, Videos

    v = Videos(root)
    try:
        frame = v.first_frame(key)
    except VideoError as e:
        if "cannot be decoded" in str(e):
            notes.append(f"{key}: {e}; its frame size is meta/info.json's")
        else:
            problems.append(f"{key}: {e}")
        return None, hw
    finally:
        v.close()
    from PIL import Image

    with Image.open(io.BytesIO(frame)) as im:
        w, h = im.size
    if (h, w) != hw:
        problems.append(f"features.{key}: meta/info.json says {hw[1]}x{hw[0]}, its video is {w}x{h}")
    return frame, (h, w)


def _lerobot(root: Path) -> Dataset:
    from tt_robotics_sim.datasets import lerobot as lr

    problems: list[str] = []
    try:
        info = json.loads((root / "meta" / "info.json").read_text())
    except (OSError, json.JSONDecodeError) as e:
        raise NotADataset(f"{root}/meta/info.json: {e}") from None
    version = info.get("codebase_version")
    fps = float(info["fps"]) if info.get("fps") else None
    feats = info.get("features") or {}
    bookkeeping: list[str] = []
    for e in lr.validate(root)["errors"]:
        (bookkeeping if BOOKKEEPING.search(e) else problems).append(e)

    data = None
    fmt = info.get("data_path") or ""
    for kw in ({"chunk_index": 0, "file_index": 0}, {"episode_chunk": 0, "episode_index": 0}):
        try:
            if (root / fmt.format(**kw)).is_file():
                data = root / fmt.format(**kw)
                break
        except (KeyError, IndexError, ValueError):
            continue
    if data is None:
        data = next(iter(sorted((root / "data").glob("**/*.parquet"))), None)
    row = _first_row(data, list(feats)) if data else {}

    keys: dict[str, Stream] = {}
    ignored: list[str] = []
    notes: list[str] = []
    for k, f in feats.items():
        if k in INDEX:
            continue
        dtype = f.get("dtype")
        if dtype in ("image", "video"):
            hw = _hw(f)
            if hw is None:
                problems.append(f"features.{k}: no frame size in meta/info.json")
                continue
            frame = row.get(k)
            sample = frame.get("bytes") if isinstance(frame, dict) else None
            if dtype == "video":                      # the first real frame, so sizes are checked on frames
                sample, hw = _first_video_frame(root, k, hw, problems, notes)
            vfps = (f.get("info") or f.get("video_info") or {}).get("video.fps")
            keys[k] = Stream(k, "camera", _camera_name(k), hw[1], hw[0], encoding=dtype,
                             fps=float(vfps) if vfps else fps, sample=sample)
        elif dtype in ("string", "str", "bool") or not f.get("shape"):
            ignored.append(k)
        else:
            width = 1
            for d in f["shape"]:
                width *= int(d)
            kind, name = _role(k)
            keys[k] = Stream(k, kind, name, width, fps=fps, sample=_flat(row.get(k)) if k in row else None)

    modality = root / "meta" / "modality.json"
    if modality.is_file():
        layout, streams = "meta/modality.json", []
        try:
            mod = json.loads(modality.read_text())
        except (OSError, json.JSONDecodeError) as e:
            mod = {}
            problems.append(f"meta/modality.json: {e}")
        for cam, spec in (mod.get("video") or {}).items():
            src = (spec or {}).get("original_key") or f"observation.images.{cam}"
            s = keys.get(src)
            if s is None or s.kind != "camera":
                problems.append(f"meta/modality.json: video.{cam} reads {src}, which is not a camera feature")
                continue
            streams.append(replace(s, name=cam))
        for section, kind, default in (("state", "state", "observation.state"), ("action", "action", "action")):
            for g, spec in (mod.get(section) or {}).items():
                src = (spec or {}).get("original_key") or default
                whole = keys.get(src)
                a, b = (spec or {}).get("start"), (spec or {}).get("end")
                if whole is None or whole.kind == "camera":
                    problems.append(f"meta/modality.json: {section}.{g} reads {src}, which is not a vector feature")
                elif not (isinstance(a, int) and isinstance(b, int) and 0 <= a < b <= whole.width):
                    problems.append(f"meta/modality.json: {section}.{g} is [{a}:{b}] of {src}, "
                                    f"which has {whole.width} values")
                else:
                    streams.append(whole.part(a, b, g, kind))
    else:
        layout, streams = "feature names", [s for s in keys.values() if s.kind != "other"]
    return Dataset(path=str(root), format="lerobot", version=version, episodes=int(info.get("total_episodes") or 0),
                   frames=int(info.get("total_frames") or 0), fps=fps, layout=layout, streams=streams, keys=keys,
                   tasks=_lerobot_tasks(root), problems=problems, ignored=ignored, bookkeeping=bookkeeping,
                   notes=notes)


# ------------------------------------------------------------------------------------------------ ROS 2 (MCAP)

def _norm(type_name: str) -> str:
    """`pkg/Type` (how some writers name a schema) as rosbag2 names it, `pkg/msg/Type`."""
    parts = type_name.split("/")
    return f"{parts[0]}/msg/{parts[1]}" if len(parts) == 2 else type_name


def _segments(topic: str) -> list[str]:
    return [s for s in topic.strip("/").split("/") if s]


def _topic_kind(topic: str) -> str:
    for seg in _segments(topic):
        if seg in ACTION_WORDS or set(seg.split("_")) & ACTION_WORDS:
            return "action"
    return "state"


def _topic_camera(topic: str) -> str:
    """`/observation/images/wrist/compressed` -> wrist (the segment after `images`, as convert writes them);
    otherwise the topic without its tail: `/camera/color/image_raw` -> camera."""
    segs = _segments(topic)
    if "images" in segs[:-1]:
        return segs[len(segs) - 1 - segs[::-1].index("images") + 1]
    while len(segs) > 1 and segs[-1] in CAMERA_TAIL:
        segs.pop()
    return segs[-1] if segs else topic


def is_task_topic(topic: str, type_name: str) -> bool:
    """A `String` topic named `task`, `instruction`, `prompt`, ... holds the episode's instruction."""
    segs = _segments(topic)
    return _norm(type_name) == "std_msgs/msg/String" and bool(segs) and segs[-1].lower() in INSTRUCTION_TOPICS


def _bag_dir(d: Path) -> list[Path]:
    """The files of one rosbag2 directory (metadata.yaml)."""
    import yaml

    try:
        meta = (yaml.safe_load((d / "metadata.yaml").read_text()) or {}).get("rosbag2_bagfile_information") or {}
    except (OSError, yaml.YAMLError) as e:
        raise NotADataset(f"{d}/metadata.yaml: {e}") from None
    storage = meta.get("storage_identifier")
    if storage and storage != "mcap":
        raise Unsupported(f"{d} is a rosbag2 bag in {storage} storage; this reads MCAP storage", CONVERT_ROS)
    files = [d / f for f in meta.get("relative_file_paths") or [] if (d / f).is_file()]
    return files or sorted(d.glob("*.mcap"))


def _bags(p: Path) -> list[list[Path]]:
    """The episodes at `p`, each a list of MCAP files (a rosbag2 bag can be split into several)."""
    if p.is_file():
        if p.suffix == ".bag":
            raise Unsupported(f"{p} is a ROS 1 bag; this reads ROS 2 bags in MCAP storage", CONVERT_ROS)
        if p.suffix == ".db3":
            raise Unsupported(f"{p} is rosbag2's SQLite storage; this reads MCAP storage", CONVERT_ROS)
        if p.suffix != ".mcap":
            raise NotADataset(f"{p}: not a LeRobot dataset (meta/info.json) or a ROS 2 bag (.mcap)")
        return [[p]]
    if (p / "metadata.yaml").is_file():
        return [_bag_dir(p)]
    mcaps = sorted(p.glob("*.mcap"))
    if mcaps:
        return [[f] for f in mcaps]
    subs = sorted(d for d in p.iterdir() if _is_file(d / "metadata.yaml"))
    if subs:
        return [_bag_dir(d) for d in subs]
    if any(p.glob("*.bag")) or any(p.glob("*.db3")):
        raise Unsupported(f"{p} holds ROS 1 bags or rosbag2 SQLite files; this reads MCAP", CONVERT_ROS)
    raise NotADataset(f"{p}: not a LeRobot dataset (meta/info.json) or a ROS 2 bag (.mcap or metadata.yaml)")


def _is_file(p: Path) -> bool:
    """`p.is_file()`, False also when this user may not look (a directory of episodes is scanned; /tmp holds others')."""
    try:
        return p.is_file()
    except OSError:
        return False


@dataclass
class _Channel:
    topic: str
    type: str
    encoding: str
    count: int


def _channels(f) -> tuple[dict[str, _Channel], int, int]:
    """Topics of an open MCAP file with their message type and count, and the first and last log time (ns)."""
    from mcap.reader import make_reader

    reader = make_reader(f)
    summary = reader.get_summary()
    out: dict[str, _Channel] = {}
    if summary is not None and summary.statistics is not None:
        counts = summary.statistics.channel_message_counts
        for cid, ch in summary.channels.items():
            sch = summary.schemas.get(ch.schema_id)
            out[ch.topic] = _Channel(ch.topic, _norm(sch.name) if sch else "", ch.message_encoding, counts.get(cid, 0))
        return out, summary.statistics.message_start_time, summary.statistics.message_end_time
    first = last = None
    for sch, ch, msg in reader.iter_messages(log_time_order=False):     # no summary: one pass, nothing decoded
        c = out.setdefault(ch.topic, _Channel(ch.topic, _norm(sch.name) if sch else "", ch.message_encoding, 0))
        c.count += 1
        first = msg.log_time if first is None else min(first, msg.log_time)
        last = msg.log_time if last is None else max(last, msg.log_time)
    return out, first or 0, last or 0


def _messages(f, topic: str, reverse: bool = False):
    from mcap.reader import make_reader
    from mcap_ros2.decoder import DecoderFactory

    f.seek(0)
    factory = DecoderFactory()
    for sch, ch, msg in make_reader(f).iter_messages(topics=[topic], reverse=reverse):
        decode = factory.decoder_for(ch.message_encoding, sch)
        yield msg.log_time, (decode(msg.data) if decode else None)


def _frame_size(msg) -> tuple[int, int, bytes | None] | None:
    """(width, height, encoded frame) of an Image or CompressedImage message."""
    if hasattr(msg, "width") and hasattr(msg, "height"):
        return int(msg.width), int(msg.height), None
    data = bytes(getattr(msg, "data", b"") or b"")
    try:
        from PIL import Image

        with Image.open(io.BytesIO(data)) as im:
            return im.size[0], im.size[1], data
    except OSError:
        return None


def _vector(msg) -> list[float] | None:
    for attr in ("position", "data"):
        v = getattr(msg, attr, None)
        if v is not None:
            return [float(x) for x in v] if isinstance(v, (list, tuple)) or hasattr(v, "__len__") else [float(v)]
    return None


def _rate(f, topic: str, count: int) -> float | None:
    if count < 2:
        return None
    t0 = next(_messages(f, topic), (None, None))[0]
    t1 = next(_messages(f, topic, reverse=True), (None, None))[0]
    return round((count - 1) / ((t1 - t0) / 1e9), 3) if t0 is not None and t1 and t1 > t0 else None


def _ros2(p: Path) -> Dataset:
    bags = _bags(p)
    if not bags or not bags[0]:
        raise NotADataset(f"{p}: no .mcap files")
    first = bags[0][0]
    problems: list[str] = []
    keys: dict[str, Stream] = {}
    ignored: list[str] = []
    tasks: list[str] = []
    with first.open("rb") as f:
        chans, _, _ = _channels(f)
        for topic, ch in chans.items():
            if ch.type in IMAGE_TYPES:
                msg = next(_messages(f, topic), (None, None))[1]
                size = _frame_size(msg) if msg is not None else None
                if size is None:
                    problems.append(f"{topic}: its first frame is not a readable image")
                    continue
                keys[topic] = Stream(topic, "camera", _topic_camera(topic), size[0], size[1], encoding=ch.type,
                                     fps=_rate(f, topic, ch.count), sample=size[2])
            elif ch.type in VECTOR_TYPES:
                msg = next(_messages(f, topic), (None, None))[1]
                row = _vector(msg) if msg is not None else None
                if not row:
                    problems.append(f"{topic}: its first message has no values")
                    continue
                keys[topic] = Stream(topic, _topic_kind(topic), _segments(topic)[-1], len(row),
                                     fps=_rate(f, topic, ch.count), sample=row)
            elif not is_task_topic(topic, ch.type):
                ignored.append(topic)
    streams = list(keys.values())
    clock = next(iter([s for s in streams if s.kind == "state"] + [s for s in streams if s.kind == "action"]
                      + [s for s in streams if s.kind == "camera"]), None)
    frames = 0
    for bag in bags:
        counts: dict[str, int] = {}
        for fp in bag:
            with fp.open("rb") as f:
                for topic, ch in _channels(f)[0].items():
                    counts[topic] = counts.get(topic, 0) + ch.count
                    if is_task_topic(topic, ch.type) and len(tasks) < MAX_TASKS:
                        for _, msg in _messages(f, topic):
                            text = str(getattr(msg, "data", "") or "")
                            if text not in tasks:
                                tasks.append(text)
        if bag is not bags[0]:
            for topic in keys:
                if topic not in counts:
                    problems.append(f"{bag[0].name}: no {topic} (the first episode has it)")
        frames += counts.get(clock.key, 0) if clock else 0
    return Dataset(path=str(p), format="ros2", version="mcap", episodes=len(bags), frames=frames,
                   fps=clock.fps if clock else None, layout="topic names", streams=streams, keys=keys, tasks=tasks,
                   problems=problems, ignored=ignored)
