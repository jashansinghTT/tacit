# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt robotics dataset convert` (DEVSTACK-686): a ROS 2 bag to a LeRobot dataset (to train on it), or a LeRobot
dataset to ROS 2 MCAP files (to replay or inspect it with ROS tools and Foxglove), written with the simulator's
writers and checked after writing.

Names carry over: a camera `wrist` is `observation.images.wrist` in LeRobot and `/observation/images/wrist/compressed`
in ROS; a state group `arm` is `observation.state.arm` and `/observation/state/arm`; an action group `arm` is
`action.arm` and `/action/arm`; a lone vector named `state` or `action` is LeRobot's own `observation.state` or
`action`. `--map FIELD=KEY[a:b]` (as in `dataset validate`) names or slices a field on the way; the keys it reads are
not written again under their own names.

ROS 2 to LeRobot: each bag is an episode. Its frames are the messages of the first state topic (else the first action
topic, else the first camera); every other topic gives its latest message at or before each frame (sample and hold),
and frames before every topic has a message are dropped. LeRobot to ROS 2: one `episode_NNNNNN.mcap` per episode, at
the dataset's timestamps, written as each episode is read. Camera frames are PNG or JPEG images; a LeRobot video
camera is decoded (`video.Videos`) and written as JPEG. A conversion that fails leaves no destination behind.
"""
from __future__ import annotations

import io
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from .read import Dataset, Stream, Unsupported, read

FORMATS = ("lerobot", "lerobot-v21", "mcap")
ROS_TYPES = {"camera": "sensor_msgs/CompressedImage", "vector": "std_msgs/Float64MultiArray",
             "task": "std_msgs/String"}


class ConvertError(ValueError):
    """The conversion cannot be done as asked (the destination exists, nothing to write, a missing task)."""


def _id(s: Stream) -> str:
    """A stream's key in an Episode: a state and an action group may share a name."""
    return f"{s.kind}.{s.name}"


@dataclass
class Episode:
    """One episode in memory: per stream (`_id`), its values per frame ([frames, width]) or its encoded frames."""

    task: str | None                                    # None: the bag has no task topic ("" is an empty instruction)
    times: np.ndarray                                   # seconds from the episode's start, one per frame
    vectors: dict[str, np.ndarray] = field(default_factory=dict)
    frames: dict[str, list[bytes]] = field(default_factory=dict)


@dataclass
class ConvertResult:
    ok: bool
    to: str
    src: dict                                           # the source's Dataset.to_dict()
    dst: dict                                           # the written dataset, read back
    episodes: int
    frames: int
    dropped: int                                        # frames dropped at episode starts (ROS 2: sample and hold)
    problems: list[str]                                 # what the check after writing found
    names: dict[str, str]                               # source key (and slice) -> written key or topic
    elapsed_s: float
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"ok": self.ok, "to": self.to, "src": self.src, "dst": self.dst, "episodes": self.episodes,
                "frames": self.frames, "dropped": self.dropped, "problems": self.problems, "names": self.names,
                "elapsed_s": self.elapsed_s, "notes": self.notes}


# ------------------------------------------------------------------------------------------------ what is written

def default_dst(src: str | Path, to: str) -> Path:
    """Where a conversion goes when no destination is given: next to the source, named after it and the format."""
    src = Path(src).expanduser()
    return src.parent / f"{src.stem if src.is_file() else src.name}-{to}"


def plan(ds: Dataset, maps: dict | None = None) -> list[Stream]:
    """The streams to write, each named as it will be: --map's fields, then every stream whose key no map reads.
    Raises validate.MapError, or ConvertError when two streams would get one name or nothing is left to write."""
    from .validate import mapped

    out = [mapped(ds, fld, *spec) for fld, spec in (maps or {}).items()]
    taken = {s.key for s in out}
    out += [s for s in ds.streams if s.key not in taken]
    seen: set[tuple[str, str]] = set()
    for s in out:
        if (s.kind, s.name) in seen:
            raise ConvertError(f"two {s.kind} streams would both be named {s.name}: rename one with --map")
        seen.add((s.kind, s.name))
    if not any(s.kind in ("state", "action") for s in out):
        raise ConvertError("nothing to write: the dataset has no state or action vectors")
    return out


def lerobot_key(s: Stream) -> str:
    if s.kind == "camera":
        return f"observation.images.{s.name}"
    if s.kind == "state":
        return "observation.state" if s.name == "state" else f"observation.state.{s.name}"
    return "action" if s.name == "action" else f"action.{s.name}"


def ros_topic(s: Stream) -> str:
    if s.kind == "camera":
        return f"/observation/images/{s.name}/compressed"
    if s.kind == "state":
        return "/observation/state" if s.name == "state" else f"/observation/state/{s.name}"
    return "/action" if s.name == "action" else f"/action/{s.name}"


# ------------------------------------------------------------------------------------------------ reading episodes

def _png(arr: np.ndarray) -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    return buf.getvalue()


def _ros_frame(msg) -> bytes:
    """An Image or CompressedImage message as an encoded frame."""
    if hasattr(msg, "width") and hasattr(msg, "encoding"):
        enc = str(msg.encoding).lower()
        chans = {"rgb8": 3, "bgr8": 3, "rgba8": 4, "bgra8": 4, "mono8": 1, "8uc1": 1, "8uc3": 3}.get(enc)
        if chans is None:
            raise Unsupported(f"camera frames in {msg.encoding} are not converted",
                              "Publish rgb8, bgr8 or mono8 frames")
        h, w = int(msg.height), int(msg.width)
        a = np.frombuffer(bytes(msg.data), dtype=np.uint8).reshape(h, int(msg.step))[:, :w * chans]
        a = a.reshape(h, w, chans) if chans > 1 else a.reshape(h, w)
        if enc.startswith("bgr"):
            a = a[..., [2, 1, 0] + ([3] if chans == 4 else [])]
        return _png(np.ascontiguousarray(a))
    return bytes(msg.data)


def _ros_values(msg) -> list[float]:
    for attr in ("position", "data"):
        v = getattr(msg, attr, None)
        if v is not None:
            return [float(x) for x in v] if hasattr(v, "__len__") else [float(v)]
    return []


def ros_episodes(ds: Dataset, streams: list[Stream], task: str | None, stop=None):
    """Each bag of `ds` as an Episode on the frames of its clock topic (sample and hold). Yields (Episode, dropped)."""
    from mcap.reader import make_reader
    from mcap_ros2.decoder import DecoderFactory

    from .read import _bags, is_task_topic

    clock = next(iter([s for s in streams if s.kind == "state"] + [s for s in streams if s.kind == "action"]
                      + [s for s in streams if s.kind == "camera"]))
    topics = sorted({s.key for s in streams})
    for bag in _bags(Path(ds.path)):
        msgs: dict[str, list[tuple[int, Any]]] = {t: [] for t in topics}
        tasks: list[str] = []
        factory, decoders = DecoderFactory(), {}
        for fp in bag:
            with fp.open("rb") as f:
                for sch, ch, msg in make_reader(f).iter_messages(log_time_order=True):
                    if stop is not None:
                        stop()
                    want = ch.topic in msgs
                    is_task = sch is not None and is_task_topic(ch.topic, sch.name)
                    if not (want or is_task):
                        continue
                    if ch.id not in decoders:
                        decoders[ch.id] = factory.decoder_for(ch.message_encoding, sch)
                    decoded = decoders[ch.id](msg.data)
                    if is_task:
                        tasks.append(str(decoded.data))
                    if want:
                        msgs[ch.topic].append((msg.log_time, decoded))
        times = [t for t, _ in msgs[clock.key]]
        if not times:
            continue
        cursor = {t: 0 for t in topics}
        last: dict[str, Any] = {}
        rows: list[tuple[int, dict]] = []
        dropped = 0
        for t in times:
            for topic in topics:
                m, i = msgs[topic], cursor[topic]
                while i < len(m) and m[i][0] <= t:
                    last[topic] = m[i][1]
                    i += 1
                cursor[topic] = i
            if len(last) < len(topics):
                dropped += 1
                continue
            rows.append((t, dict(last)))
        if not rows:
            yield None, dropped
            continue
        t0 = rows[0][0]
        ep = Episode(task=task if task is not None else (tasks[0] if tasks else None),
                     times=np.array([(t - t0) / 1e9 for t, _ in rows]))
        for s in streams:
            if s.kind == "camera":
                ep.frames[_id(s)] = [_ros_frame(r[s.key]) for _, r in rows]
            else:
                vals = np.array([_ros_values(r[s.key]) for _, r in rows], dtype=np.float64)
                ep.vectors[_id(s)] = vals[:, s.start:s.end] if s.start is not None else vals
        yield ep, dropped


def lerobot_episodes(ds: Dataset, streams: list[Stream], task: str | None, stop=None):
    """Each episode of a LeRobot dataset; frames of video cameras are decoded (JPEG). Yields (Episode, 0)."""

    from .read import _lerobot_tasks
    from .video import VideoError, Videos

    root = Path(ds.path)
    videos = Videos(root) if any(s.kind == "camera" and s.encoding == "video" for s in streams) else None
    task_names = _lerobot_tasks(root)
    keys = sorted({s.key for s in streams if not (s.kind == "camera" and s.encoding == "video")})
    try:
        yield from _lerobot_rows(root, streams, keys, task, task_names, videos, stop)
    except VideoError as e:
        raise Unsupported(str(e), "Check the dataset's videos/ folder, or convert a copy without that camera "
                                  "(--map only the cameras you need)") from None
    finally:
        if videos is not None:
            videos.close()


def _lerobot_rows(root, streams, keys, task, task_names, videos, stop):
    import pyarrow.parquet as pq

    for path in sorted((root / "data").glob("**/*.parquet")):
        if stop is not None:
            stop()
        have = pq.ParquetFile(path).schema_arrow.names
        t = pq.read_table(path, columns=[k for k in [*keys, "timestamp", "episode_index", "task_index"] if k in have])
        epi = t.column("episode_index").to_numpy()
        for e in np.unique(epi):
            rows = t.take(np.nonzero(epi == e)[0])
            ti = int(rows.column("task_index")[0].as_py()) if "task_index" in rows.column_names else 0
            ep = Episode(task=task if task is not None else (task_names[ti] if ti < len(task_names) else ""),
                         times=rows.column("timestamp").to_numpy().astype(np.float64))
            for s in streams:
                if s.kind == "camera" and s.encoding == "video":
                    ep.frames[_id(s)] = videos.frames(s.key, int(e), rows.num_rows)
                    continue
                col = rows.column(s.key)
                if s.kind == "camera":
                    ep.frames[_id(s)] = [x["bytes"] for x in col.to_pylist()]
                else:
                    vals = np.array([np.ravel(np.asarray(x, dtype=np.float64)) for x in col.to_pylist()])
                    ep.vectors[_id(s)] = vals[:, s.start:s.end] if s.start is not None else vals
            yield ep, 0


# ------------------------------------------------------------------------------------------------ writing

def _write_lerobot(dst: Path, version: str, fps: float, streams: list[Stream], episodes: list[Episode],
                   robot_type: str, source: str) -> None:
    from tt_robotics_sim.datasets import lerobot as lr

    vec = [s for s in streams if s.kind != "camera"]
    cams = [s for s in streams if s.kind == "camera"]
    names = {lerobot_key(s): [f"{s.name}_{i}" for i in range(s.width)] for s in vec}
    schema = lr.Schema(fps=round(fps), robot_type=robot_type, names=names,
                       images={lerobot_key(s): (s.height or s.width, s.width) for s in cams},
                       notes={"converted_from": source})
    eps = [lr.Episode({lerobot_key(s): ep.vectors[_id(s)] for s in vec}, ep.task,
                      images={lerobot_key(s): ep.frames[_id(s)] for s in cams}) for ep in episodes]
    (lr.write_v3 if version == "v3.0" else lr.write_v21)(dst, schema, eps)


def _write_mcap_episode(path: Path, streams: list[Stream], ep: Episode) -> None:
    from mcap_ros2.writer import Writer
    from tt_robotics_sim.datasets import ros2

    with path.open("wb") as f:
        w = Writer(f)
        schemas = {t: w.register_msgdef(t, ros2.msgdef(t)) for t in ROS_TYPES.values()}
        seq: dict[str, int] = {}

        def put(topic: str, kind: str, msg: dict, ns: int) -> None:
            w.write_message(topic, schemas[ROS_TYPES[kind]], msg, log_time=ns, publish_time=ns,
                            sequence=seq.get(topic, 0))
            seq[topic] = seq.get(topic, 0) + 1

        put("/task", "task", {"data": ep.task or ""}, 0)
        for k, secs in enumerate(ep.times):
            ns = round(float(secs) * 1e9)
            hdr = {"stamp": {"sec": ns // 10**9, "nanosec": ns % 10**9}, "frame_id": "base"}
            for s in streams:
                if s.kind == "camera":
                    data = ep.frames[_id(s)][k]
                    fmt = "jpeg" if data[:2] == b"\xff\xd8" else "png"
                    put(ros_topic(s), "camera", {"header": hdr, "format": fmt, "data": data}, ns)
                else:
                    row = [float(x) for x in ep.vectors[_id(s)][k]]
                    dim = [{"label": s.name, "size": len(row), "stride": len(row)}]
                    put(ros_topic(s), "vector", {"layout": {"dim": dim, "data_offset": 0}, "data": row}, ns)
        w.finish()


def convert(src: str | Path, dst: str | Path, to: str, maps: dict | None = None, task: str | None = None,
            fps: float | None = None, ui=None, stop=None) -> ConvertResult:
    """Convert the dataset at `src` to `to` (lerobot, lerobot-v21, mcap) at `dst`, then read `dst` back and check it.
    Raises ConvertError, Unsupported, read.NotADataset."""
    t0 = time.monotonic()
    if to not in FORMATS:
        raise ConvertError(f"--to {to}: write lerobot, lerobot-v21 or mcap")
    dst = Path(dst).expanduser()
    if dst.exists() and (dst.is_file() or any(dst.iterdir())):
        raise ConvertError(f"{dst} exists and is not empty: name a new directory")
    ds = read(src)
    if ds.problems:
        raise ConvertError(f"{src} has problems of its own: {'; '.join(ds.problems[:3])}"
                           " (tt robotics dataset validate shows them all)")
    if (ds.format == "lerobot") == to.startswith("lerobot"):
        raise ConvertError(f"{src} is already {'a LeRobot dataset' if ds.format == 'lerobot' else 'ROS 2 MCAP'}")
    streams = plan(ds, maps)
    names = {s.source: (lerobot_key(s) if to.startswith("lerobot") else ros_topic(s)) for s in streams}
    try:
        return _convert(ds, src, dst, to, streams, names, task, fps, ui, stop, t0)
    except BaseException:
        import shutil
        shutil.rmtree(dst, ignore_errors=True)            # it was new or empty: leave nothing half-written
        raise


def _convert(ds: Dataset, src, dst: Path, to: str, streams: list[Stream], names: dict, task, fps, ui, stop,
             t0: float) -> ConvertResult:
    reader = ros_episodes if ds.format == "ros2" else lerobot_episodes
    episodes: list[Episode] = []                          # kept for LeRobot (one write); MCAP is written as it goes
    n_eps = frames = dropped = 0
    for ep, d in reader(ds, streams, task, stop):
        dropped += d
        if ep is None:
            continue
        if to == "mcap":
            dst.mkdir(parents=True, exist_ok=True)
            _write_mcap_episode(dst / f"episode_{n_eps:06d}.mcap", streams, ep)
        else:
            episodes.append(ep)
        n_eps += 1
        frames += len(ep.times)
        if ui is not None and (n_eps <= 5 or n_eps % 50 == 0):
            ui.note(f"episode {n_eps}: {len(ep.times)} frames")
    if not n_eps:
        raise ConvertError(f"{src}: no episode has a frame where every stream has a value")
    notes: list[str] = []
    if to.startswith("lerobot"):
        if any(ep.task is None for ep in episodes):
            raise ConvertError(f"{src} has no task topic (task, instruction or prompt): pass --task TEXT")
        rate = fps or ds.fps
        if not rate:
            raise ConvertError(f"{src}: the frame rate is unknown: pass --fps N")
        if abs(rate - round(rate)) > 0.05:
            notes.append(f"LeRobot keeps an integer frame rate (timestamps are frame_index / fps): {rate:g} fps is "
                         f"written as {round(rate)}.")
        _write_lerobot(dst, "v3.0" if to == "lerobot" else "v2.1", rate, streams, episodes,
                       robot_type="ros2" if ds.format == "ros2" else "unknown", source=str(src))
    out = read(dst)
    problems = list(out.problems)
    if to == "mcap":
        from tt_robotics_sim.datasets import ros2
        topics = {ros_topic(s): ROS_TYPES["camera" if s.kind == "camera" else "vector"].replace("/", "/msg/", 1)
                  for s in streams}
        for fp in sorted(dst.glob("*.mcap")):
            problems += [f"{fp.name}: {e}" for e in ros2.read_back(fp, topics)["errors"]]
    if dropped:
        notes.append(f"{dropped} frame{'s' if dropped != 1 else ''} at episode starts dropped: not every topic had a "
                     "message yet.")
    return ConvertResult(ok=not problems, to=to, src=ds.to_dict(), dst=out.to_dict(), episodes=n_eps,
                         frames=frames, dropped=dropped, problems=problems, names=names,
                         elapsed_s=round(time.monotonic() - t0, 2), notes=notes)

