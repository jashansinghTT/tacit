# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""ROS 2 MCAP export (rosbag2's default storage since Iron): one file per episode, standard types.

Written with `mcap-ros2-support` (no ROS installation needed); `ros2 bag play`, Foxglove and
`mcap_ros2` read it. Topics (all in the robot base frame `world`, metres, radians, z up):

| Topic | Type | Content |
|---|---|---|
| `/joint_states` | `sensor_msgs/msg/JointState` | 7 arm + 2 finger joint positions, every control step (30 Hz) |
| `/tt_robotics/joint_command` | `std_msgs/msg/Float64MultiArray` | the 7 joint targets commanded that step |
| `/tt_robotics/gripper_command` | `std_msgs/msg/Float64` | 1 closes, 0 opens |
| `/tf` | `tf2_msgs/msg/TFMessage` | `world` -> `panda_tcp` and `world` -> each object |
| `/tf_static` | `tf2_msgs/msg/TFMessage` | `world` -> each bin, once |
| `/tt_robotics/phase` | `std_msgs/msg/String` | the task monitor's phase, when it changes |
| `/tt_robotics/task` | `std_msgs/msg/String` | the instruction, once |
| `/tt_robotics/episode` | `std_msgs/msg/String` | JSON: seed, success, length, task hash, source, once |

Install the `data` extra (`mcap`, `mcap-ros2-support`) to use it.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

FPS = 30
SEP = "\n" + "=" * 80 + "\n"

_DEFS = {
    "builtin_interfaces/Time": "int32 sec\nuint32 nanosec",
    "std_msgs/Header": "builtin_interfaces/Time stamp\nstring frame_id",
    "std_msgs/String": "string data",
    "std_msgs/Float64": "float64 data",
    "std_msgs/MultiArrayDimension": "string label\nuint32 size\nuint32 stride",
    "std_msgs/MultiArrayLayout": "std_msgs/MultiArrayDimension[] dim\nuint32 data_offset",
    "std_msgs/Float64MultiArray": "std_msgs/MultiArrayLayout layout\nfloat64[] data",
    "sensor_msgs/JointState": ("std_msgs/Header header\nstring[] name\nfloat64[] position\nfloat64[] velocity\n"
                               "float64[] effort"),
    "geometry_msgs/Vector3": "float64 x\nfloat64 y\nfloat64 z",
    "geometry_msgs/Quaternion": "float64 x\nfloat64 y\nfloat64 z\nfloat64 w",
    "geometry_msgs/Transform": "geometry_msgs/Vector3 translation\ngeometry_msgs/Quaternion rotation",
    "geometry_msgs/TransformStamped": ("std_msgs/Header header\nstring child_frame_id\n"
                                       "geometry_msgs/Transform transform"),
    "tf2_msgs/TFMessage": "geometry_msgs/TransformStamped[] transforms",
    # Camera frames (dataset convert)
    "sensor_msgs/CompressedImage": "std_msgs/Header header\nstring format\nuint8[] data",
    "sensor_msgs/Image": ("std_msgs/Header header\nuint32 height\nuint32 width\nstring encoding\nuint8 is_bigendian\n"
                          "uint32 step\nuint8[] data"),
    # The human demonstration (datasets/human.py)
    "geometry_msgs/Point": "float64 x\nfloat64 y\nfloat64 z",
    "geometry_msgs/Pose": "geometry_msgs/Point position\ngeometry_msgs/Quaternion orientation",
    "geometry_msgs/PoseStamped": "std_msgs/Header header\ngeometry_msgs/Pose pose",
    "geometry_msgs/PoseArray": "std_msgs/Header header\ngeometry_msgs/Pose[] poses",
    "geometry_msgs/PointStamped": "std_msgs/Header header\ngeometry_msgs/Point point",
    "geometry_msgs/PoseWithCovariance": "geometry_msgs/Pose pose\nfloat64[36] covariance",
    "vision_msgs/Point2D": "float64 x\nfloat64 y",
    "vision_msgs/Pose2D": "vision_msgs/Point2D position\nfloat64 theta",
    "vision_msgs/BoundingBox2D": "vision_msgs/Pose2D center\nfloat64 size_x\nfloat64 size_y",
    "vision_msgs/ObjectHypothesis": "string class_id\nfloat64 score",
    "vision_msgs/ObjectHypothesisWithPose": ("vision_msgs/ObjectHypothesis hypothesis\n"
                                             "geometry_msgs/PoseWithCovariance pose"),
    "vision_msgs/Detection2D": ("std_msgs/Header header\nvision_msgs/ObjectHypothesisWithPose[] results\n"
                                "vision_msgs/BoundingBox2D bbox\nstring id"),
    "vision_msgs/Detection2DArray": "std_msgs/Header header\nvision_msgs/Detection2D[] detections",
}
_DEPS = {
    "std_msgs/Header": ["builtin_interfaces/Time"],
    "std_msgs/MultiArrayLayout": ["std_msgs/MultiArrayDimension"],
    "std_msgs/Float64MultiArray": ["std_msgs/MultiArrayLayout"],
    "sensor_msgs/JointState": ["std_msgs/Header"],
    "geometry_msgs/Transform": ["geometry_msgs/Vector3", "geometry_msgs/Quaternion"],
    "geometry_msgs/TransformStamped": ["std_msgs/Header", "geometry_msgs/Transform"],
    "tf2_msgs/TFMessage": ["geometry_msgs/TransformStamped"],
    "sensor_msgs/CompressedImage": ["std_msgs/Header"],
    "sensor_msgs/Image": ["std_msgs/Header"],
    "geometry_msgs/Pose": ["geometry_msgs/Point", "geometry_msgs/Quaternion"],
    "geometry_msgs/PoseStamped": ["std_msgs/Header", "geometry_msgs/Pose"],
    "geometry_msgs/PoseArray": ["std_msgs/Header", "geometry_msgs/Pose"],
    "geometry_msgs/PointStamped": ["std_msgs/Header", "geometry_msgs/Point"],
    "geometry_msgs/PoseWithCovariance": ["geometry_msgs/Pose"],
    "vision_msgs/Pose2D": ["vision_msgs/Point2D"],
    "vision_msgs/BoundingBox2D": ["vision_msgs/Pose2D"],
    "vision_msgs/ObjectHypothesisWithPose": ["vision_msgs/ObjectHypothesis", "geometry_msgs/PoseWithCovariance"],
    "vision_msgs/Detection2D": ["std_msgs/Header", "vision_msgs/ObjectHypothesisWithPose", "vision_msgs/BoundingBox2D"],
    "vision_msgs/Detection2DArray": ["std_msgs/Header", "vision_msgs/Detection2D"],
}
TOPICS = {
    "/joint_states": "sensor_msgs/msg/JointState",
    "/tt_robotics/joint_command": "std_msgs/msg/Float64MultiArray",
    "/tt_robotics/gripper_command": "std_msgs/msg/Float64",
    "/tf": "tf2_msgs/msg/TFMessage",
    "/tf_static": "tf2_msgs/msg/TFMessage",
    "/tt_robotics/phase": "std_msgs/msg/String",
    "/tt_robotics/task": "std_msgs/msg/String",
    "/tt_robotics/episode": "std_msgs/msg/String",
}


def msgdef(name: str) -> str:
    """A ROS 2 message definition with its dependencies, as rosbag2 stores it in MCAP schemas."""
    order: list[str] = []

    def walk(n: str) -> None:
        for d in _DEPS.get(n, []):
            walk(d)
            if d not in order:
                order.append(d)

    walk(name)
    return _DEFS[name] + "".join(f"{SEP}MSG: {d}\n{_DEFS[d]}" for d in order)


def _short(full: str) -> str:
    pkg, _, typ = full.split("/")
    return f"{pkg}/{typ}"


def _stamp(ns: int) -> dict:
    return {"sec": ns // 1_000_000_000, "nanosec": ns % 1_000_000_000}


def _quat_from_matrix(R: np.ndarray) -> tuple[float, float, float, float]:
    """(x, y, z, w) from a rotation matrix."""
    t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        return ((R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s, 0.25 * s)
    i = int(np.argmax(np.diag(R)))
    j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(1.0 + R[i, i] - R[j, j] - R[k, k]) * 2
    q = [0.0, 0.0, 0.0, 0.0]
    q[i] = 0.25 * s
    q[j] = (R[j, i] + R[i, j]) / s
    q[k] = (R[k, i] + R[i, k]) / s
    w = (R[k, j] - R[j, k]) / s
    return q[0], q[1], q[2], w


def _tf(ns: int, child: str, pos, quat_xyzw) -> dict:
    return {"header": {"stamp": _stamp(ns), "frame_id": "world"}, "child_frame_id": child,
            "transform": {"translation": {"x": float(pos[0]), "y": float(pos[1]), "z": float(pos[2])},
                          "rotation": {"x": float(quat_xyzw[0]), "y": float(quat_xyzw[1]), "z": float(quat_xyzw[2]),
                                       "w": float(quat_xyzw[3])}}}


def write_episode(path, ep: dict, *, joint_names: list[str], object_names: list[str], bins: list[dict],
                  phases: tuple, instruction: str, meta: dict) -> dict:
    """One episode (arrays as in `episodes.npz`) to `path`. Returns {path, messages: {topic: count}}."""
    from mcap_ros2.writer import Writer

    from ..ik import top_down

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    counts = {t: 0 for t in TOPICS}
    n = len(ep["qpos"])
    with path.open("wb") as f:
        w = Writer(f)
        schemas = {t: w.register_msgdef(_short(typ), msgdef(_short(typ))) for t, typ in TOPICS.items()}

        def put(topic: str, msg: dict, ns: int) -> None:
            w.write_message(topic, schemas[topic], msg, log_time=ns, publish_time=ns, sequence=counts[topic])
            counts[topic] += 1

        put("/tt_robotics/task", {"data": instruction}, 0)
        put("/tt_robotics/episode", {"data": json.dumps(meta)}, 0)
        put("/tf_static", {"transforms": [_tf(0, f"bin/{b['name']}", [b["pos"][0], b["pos"][1], 0.0], (0, 0, 0, 1))
                                          for b in bins]}, 0)
        last_phase = None
        for i in range(n):
            ns = int(round(i * 1e9 / FPS))
            hdr = {"stamp": _stamp(ns), "frame_id": "world"}
            put("/joint_states", {"header": hdr, "name": joint_names, "position": [float(v) for v in ep["qpos"][i]],
                                  "velocity": [], "effort": []}, ns)
            put("/tt_robotics/joint_command", {"layout": {"dim": [{"label": "joints", "size": 7, "stride": 7}],
                                                    "data_offset": 0},
                                         "data": [float(v) for v in ep["q_cmd"][i]]}, ns)
            put("/tt_robotics/gripper_command", {"data": float(ep["grip"][i])}, ns)
            tcp_q = _quat_from_matrix(top_down(float(ep["yaw"][i])))
            tfs = [_tf(ns, "panda_tcp", ep["tcp"][i], tcp_q)]
            for k, name in enumerate(object_names):
                o = ep["objects"][i][k]                       # x y z qw qx qy qz
                tfs.append(_tf(ns, f"object/{name}", o[:3], (o[4], o[5], o[6], o[3])))
            put("/tf", {"transforms": tfs}, ns)
            ph = phases[int(ep["phase"][i])]
            if ph != last_phase:
                put("/tt_robotics/phase", {"data": ph}, ns)
                last_phase = ph
        w.finish()
    return {"path": str(path), "messages": counts}


def write_dataset(dataset_dir, out_dir, include_failed: bool = False, limit: int | None = None, stop=None) -> dict:
    """Every (successful) episode of a dataset as `episode_NNNNNN.mcap`. Returns {files, topics, episodes}."""
    from ..control import check
    from ..demos import instruction
    from ..features import PHASES
    from ..program import parse_program
    from ..scene import ARM_JOINTS, FINGER_JOINTS
    from ..task import task_hash, validate

    d = Path(dataset_dir)
    spec = validate(json.loads((d / "task.json").read_text()))
    layout = parse_program(spec["program"])
    z = np.load(d / "episodes.npz")
    out = Path(out_dir)
    files = []
    keys = ("qpos", "q_cmd", "grip", "tcp", "yaw", "objects", "phase")
    k = 0
    for i, (s, e, ok, seed) in enumerate(zip(z["starts"], z["ends"], z["success"], z["seeds"])):
        if not ok and not include_failed:
            continue
        if limit is not None and k >= limit:
            break
        check(stop)
        ep = {key: z[key][s:e] for key in keys}
        meta = {"episode_index": k, "dataset_episode": i, "seed": int(seed), "success": bool(ok), "length": int(e - s),
                "task_hash": task_hash(spec), "source": "tt-robotics simulation (scripted expert, DART noise)",
                "observation": spec["observation"]["mode"], "simulation_only": True}
        files.append(write_episode(out / f"episode_{k:06d}.mcap", ep, joint_names=ARM_JOINTS + FINGER_JOINTS,
                                   object_names=[o.name for o in layout.objects], bins=spec["scene"]["bins"],
                                   phases=PHASES, instruction=instruction(layout), meta=meta))
        k += 1
    return {"files": files, "topics": TOPICS, "episodes": k}


def read_back(path, topics: dict | None = None) -> dict:
    """Decode every message of an MCAP file. Returns {ok, counts: {topic: n}, monotonic, errors, first: {...}}."""
    from mcap.reader import make_reader
    from mcap_ros2.decoder import DecoderFactory

    counts: dict[str, int] = {}
    last: dict[str, int] = {}
    errors: list[str] = []
    first: dict[str, object] = {}
    schemas: dict[str, str] = {}
    try:
        with open(path, "rb") as f:
            reader = make_reader(f, decoder_factories=[DecoderFactory()])
            for schema, channel, message, ros_msg in reader.iter_decoded_messages(log_time_order=False):
                topic = channel.topic
                counts[topic] = counts.get(topic, 0) + 1
                schemas[topic] = schema.name
                if message.log_time < last.get(topic, -1):
                    errors.append(f"{topic}: log time goes backwards at message {counts[topic]}")
                last[topic] = message.log_time
                if topic not in first:
                    first[topic] = ros_msg
    except Exception as e:  # noqa: BLE001 - reported, not raised: this is the validator
        errors.append(f"{type(e).__name__}: {e}")
    for topic, typ in (topics or TOPICS).items():
        if topic not in counts:
            errors.append(f"{topic} is missing")
        elif schemas[topic] != _short(typ):
            errors.append(f"{topic} has schema {schemas[topic]}, expected {_short(typ)}")
    return {"ok": not errors, "counts": counts, "errors": errors[:20], "first": first}
