# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Write the dataset fixtures `tt robotics dataset validate` is tested on (a few KB each; README.md says which
policy each one matches). From the repository root:

    .venv/bin/python tests/fixtures/datasets/make.py [OUT_DIR]

The frames are flat colours with a moving square and the values are seeded noise: they have the shape of real data
(DROID's cameras, state and actions for GR00T N1.7; X-VLA's three views), not its content.
"""
from __future__ import annotations

import io
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
FPS = 15
DROID_STATE = {"eef_9d": 9, "gripper_position": 1, "joint_position": 7}
DROID_CAMERAS = ("exterior_image_1_left", "wrist_image_left")


def frame(w: int, h: int, i: int, colour: tuple[int, int, int], fmt: str = "PNG") -> bytes:
    a = np.zeros((h, w, 3), dtype=np.uint8)
    a[:] = colour
    x, y = (i * 3) % max(1, w - 8), (i * 2) % max(1, h - 8)
    a[y:y + 8, x:x + 8] = (255, 255, 255)
    buf = io.BytesIO()
    Image.fromarray(a).save(buf, format=fmt)
    return buf.getvalue()


def values(rng: np.random.Generator, n: int, width: int) -> np.ndarray:
    return np.cumsum(rng.normal(0, 0.01, (n, width)), axis=0).astype(np.float32)


def lerobot(out: Path, version: str, steps: int, episodes: list[str], cameras: dict[str, tuple[int, int]],
            vectors: dict[str, int], fps: int, seed: int) -> Path:
    from tt_robotics_sim.datasets import lerobot as lr

    rng = np.random.default_rng(seed)
    names = {k: [f"{k.rsplit('.', 1)[-1]}_{i}" for i in range(w)] for k, w in vectors.items()}
    schema = lr.Schema(fps=fps, robot_type="fixture", names=names,
                       images={k: (h, w) for k, (w, h) in cameras.items()},
                       notes={"fixture": "tests/fixtures/datasets/make.py"})
    eps = []
    for e, task in enumerate(episodes):
        feats = {k: values(rng, steps, w) for k, w in vectors.items()}
        imgs = {k: [frame(w, h, i, (40 + 60 * c, 90, 140 - 40 * e)) for i in range(steps)]
                for c, (k, (w, h)) in enumerate(cameras.items())}
        eps.append(lr.Episode(feats, task, images=imgs))
    shutil.rmtree(out, ignore_errors=True)
    return (lr.write_v3 if version == "v3.0" else lr.write_v21)(out, schema, eps)


def mcap(path: Path, steps: int, cameras: dict[str, tuple[str, int, int]], vectors: dict[str, tuple[str, int]],
         task: str | None, fps: int, seed: int) -> dict[str, int]:
    """One episode as an MCAP file. cameras: topic -> (message type, width, height); vectors: topic -> (type,
    width). Returns {topic: count}."""
    from mcap_ros2.writer import Writer
    from tt_robotics_sim.datasets import ros2

    rng = np.random.default_rng(seed)
    counts: dict[str, int] = {}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        w = Writer(f)
        types = {t: typ for t, (typ, _, _) in cameras.items()} | {t: typ for t, (typ, _) in vectors.items()}
        if task is not None:
            types["/task"] = "std_msgs/String"
        schemas = {t: w.register_msgdef(typ, ros2.msgdef(typ)) for t, typ in types.items()}

        def put(topic: str, msg: dict, ns: int) -> None:
            w.write_message(topic, schemas[topic], msg, log_time=ns, publish_time=ns, sequence=counts.get(topic, 0))
            counts[topic] = counts.get(topic, 0) + 1

        if task is not None:
            put("/task", {"data": task}, 0)
        data = {t: values(rng, steps, width) for t, (_, width) in vectors.items()}
        for i in range(steps):
            ns = round(i * 1e9 / fps)
            hdr = {"stamp": {"sec": ns // 10**9, "nanosec": ns % 10**9}, "frame_id": "base"}
            for c, (t, (typ, cw, ch)) in enumerate(cameras.items()):
                if typ == "sensor_msgs/CompressedImage":
                    put(t, {"header": hdr, "format": "png", "data": frame(cw, ch, i, (40 + 60 * c, 90, 140))}, ns)
                else:
                    raw = np.full((ch, cw, 3), (40 + 60 * c, 90, 140), dtype=np.uint8).tobytes()
                    put(t, {"header": hdr, "height": ch, "width": cw, "encoding": "rgb8", "is_bigendian": 0,
                            "step": cw * 3, "data": raw}, ns)
            for t, (typ, width) in vectors.items():
                row = [float(x) for x in data[t][i]]
                if typ == "sensor_msgs/JointState":
                    put(t, {"header": hdr, "name": [f"joint_{j}" for j in range(width)], "position": row,
                            "velocity": [], "effort": []}, ns)
                elif typ == "std_msgs/Float64":
                    put(t, {"data": row[0]}, ns)
                else:
                    put(t, {"layout": {"dim": [{"label": t.rsplit("/", 1)[-1], "size": width, "stride": width}],
                                       "data_offset": 0}, "data": row}, ns)
        w.finish()
    return counts


def rosbag2(out: Path, name: str, steps: int, fps: int, **kw) -> Path:
    """A rosbag2 directory: metadata.yaml and one MCAP file."""
    import yaml

    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    file = f"{name}_0.mcap"
    counts = mcap(out / file, steps, fps=fps, **kw)
    types = {t: typ for t, (typ, *_) in {**kw["cameras"], **kw["vectors"]}.items()} | {"/task": "std_msgs/String"}
    dur = round((steps - 1) * 1e9 / fps)
    meta = {"rosbag2_bagfile_information": {
        "version": 5, "storage_identifier": "mcap", "relative_file_paths": [file],
        "duration": {"nanoseconds": dur}, "starting_time": {"nanoseconds_since_epoch": 0},
        "message_count": sum(counts.values()),
        "topics_with_message_count": [{"topic_metadata": {"name": t, "type": types[t].replace("/", "/msg/", 1),
                                                          "serialization_format": "cdr", "offered_qos_profiles": ""},
                                       "message_count": n} for t, n in counts.items()],
        "compression_format": "", "compression_mode": "",
        "files": [{"path": file, "starting_time": {"nanoseconds_since_epoch": 0}, "duration": {"nanoseconds": dur},
                   "message_count": sum(counts.values())}]}}
    (out / "metadata.yaml").write_text(yaml.safe_dump(meta, sort_keys=False))
    return out


def main(out: Path = HERE) -> None:
    droid_cams = {f"observation.images.{c}": (128, 72) for c in DROID_CAMERAS}             # 16:9, as DROID's
    droid_vec = ({f"observation.state.{g}": w for g, w in DROID_STATE.items()}
                 | {f"action.{g}": w for g, w in DROID_STATE.items()})
    lerobot(out / "lerobot-v3-droid", "v3.0", 16, ["put the marker in the cup", "open the top drawer"],
            droid_cams, droid_vec, FPS, seed=1)
    lerobot(out / "lerobot-v21-mismatch", "v2.1", 16, ["pick up the block"],
            {"observation.images.exterior_image_1_left": (96, 72), "observation.images.top": (128, 72)},
            {"observation.state.eef_9d": 9, "observation.state.joint_position": 6,
             "action.gripper_position": 1, "action.joint_position": 6}, FPS, seed=2)
    lerobot(out / "lerobot-v3-xvla", "v3.0", 8, ["push the T"],
            {"observation.images.image": (64, 64), "observation.images.image2": (64, 64),
             "observation.images.image3": (64, 64)}, {"observation.state": 8, "action": 20}, 30, seed=3)
    rosbag2(out / "ros2-droid", "ros2-droid", 16, FPS,
            cameras={f"/{c}/image_raw/compressed": ("sensor_msgs/CompressedImage", 128, 72) for c in DROID_CAMERAS},
            vectors={"/observation/state/eef_9d": ("std_msgs/Float64MultiArray", 9),
                     "/observation/state/gripper_position": ("std_msgs/Float64MultiArray", 1),
                     "/observation/state/joint_position": ("sensor_msgs/JointState", 7),
                     "/action/eef_9d": ("std_msgs/Float64MultiArray", 9),
                     "/action/gripper_position": ("std_msgs/Float64", 1),
                     "/action/joint_position": ("std_msgs/Float64MultiArray", 7)},
            task="put the marker in the cup", seed=4)
    mcap(out / "ros2-mismatch.mcap", 16, fps=FPS,
         cameras={"/camera/color/image_raw": ("sensor_msgs/Image", 64, 64)},
         vectors={"/joint_states": ("sensor_msgs/JointState", 9), "/joint_command": ("std_msgs/Float64MultiArray", 7)},
         task=None, seed=5)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
