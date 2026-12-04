# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The expert's own demonstration, from a processed skill, as LeRobot and ROS 2 MCAP (research S0).

This is the auto-labelled human data TT-Robotics produces before any robot is involved: the working hand's
3D path and keypoints, the grip, the gaze target, the objects detected, and the steps the models
found, frame by frame at the capture rate. Inputs are the skill's own files: `skill.json` (steps),
`tracks.json` (2D detections, in the video's pixels) and `twin.json` (the 3D twin: the camera's frame
turned y up and z towards the camera, metres as estimated from one camera, origin at the median hand
position). The video itself is never included.

    demo = demonstration(skill, tracks, twin)          # per-frame arrays and annotations
    write_lerobot(demo, out, version="v3.0")           # one episode
    write_mcap(demo, out / "demonstration.mcap")       # ROS 2 types

LeRobot features: `observation.state` (8: wrist x/y/z, wrist orientation quaternion x/y/z/w, thumb-index
aperture in metres), `observation.hand_keypoints` (21 x 3), `observation.gaze_target` (3),
`observation.tracked` (hand, gaze: 1 where the models saw it in this frame, 0 where the last value is
held), `annotation.step` (the skill step's index, -1 between steps), `action` (8: the next frame's state).
The wrist orientation is built from the wrist, index and pinky knuckles (x towards the fingers, z out of
the palm). MCAP carries the same per frame plus the object detections and the camera pose.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

SIDES = ("left", "right")
HUMAN_TOPICS = {
    **{f"/tt_robotics/hand/{s}/{what}": typ for s in SIDES
       for what, typ in (("keypoints", "geometry_msgs/msg/PoseArray"), ("wrist", "geometry_msgs/msg/PoseStamped"))},
    "/tt_robotics/gaze/target": "geometry_msgs/msg/PointStamped",
    "/tt_robotics/detections": "vision_msgs/msg/Detection2DArray",
    "/tt_robotics/step": "std_msgs/msg/String",
    "/tt_robotics/skill": "std_msgs/msg/String",
    "/tf_static": "tf2_msgs/msg/TFMessage",
}
FRAME = "twin"
CAMERA_FRAME = "camera_optical"      # OpenCV axes: x right, y down, z forward
_CAMERA_IN_TWIN = (1.0, 0.0, 0.0, 0.0)   # the twin is the camera frame turned 180 degrees about x


class NoMotion(ValueError):
    """The skill has no tracked hand to export."""


def _orientation(lm: np.ndarray, side: str) -> np.ndarray:
    """(x, y, z, w) of a hand frame from 21 landmarks: x wrist -> knuckles, z out of the palm."""
    from .ros2 import _quat_from_matrix

    w, index, pinky = lm[0], lm[5], lm[17]
    a, b = index - w, pinky - w
    x = a + b
    x /= np.linalg.norm(x) or 1.0
    z = np.cross(a, b) if side == "right" else np.cross(b, a)
    z -= x * float(z @ x)
    z /= np.linalg.norm(z) or 1.0
    y = np.cross(z, x)
    return np.asarray(_quat_from_matrix(np.stack([x, y, z], axis=1)), dtype=np.float64)


def _held(values: list, n: int, shape: tuple) -> tuple[np.ndarray, np.ndarray]:
    """Per-frame values where present, else the last one seen (the first one before it is seen); and the mask."""
    seen = np.array([v is not None for v in values], dtype=bool)
    out = np.zeros((n, *shape))
    if seen.any():
        last = np.asarray(values[int(np.argmax(seen))], dtype=np.float64)
        for i, v in enumerate(values):
            if v is not None:
                last = np.asarray(v, dtype=np.float64)
            out[i] = last
    return out, seen


def _hand_pose(lm: np.ndarray, side: str) -> np.ndarray:
    """Wrist position, orientation (x, y, z, w) and thumb-index aperture: the 8 numbers of the state."""
    return np.concatenate([lm[0], _orientation(lm, side), [np.linalg.norm(lm[4] - lm[8])]])


def demonstration(skill: dict, tracks: dict | None, twin: dict, side: str | None = None) -> dict:
    """Per-frame arrays of the expert's hands, gaze, detections and steps. `state`/`action` follow the working
    hand: `side`, or the one tracked in more frames."""
    frames = twin.get("frames") or []
    n = len(frames)
    hands = {}
    for s in SIDES:
        raw = [h if h and len(h) == 21 else None for h in ((f.get("hands") or {}).get(s) for f in frames)]
        kp, seen = _held(raw, n, (21, 3))
        if seen.any():
            pose = np.stack([_hand_pose(kp[i], s) for i in range(n)])
            for i in range(1, n):        # q and -q are one rotation: keep the sign continuous for learning
                if pose[i, 3:7] @ pose[i - 1, 3:7] < 0:
                    pose[i, 3:7] *= -1
            hands[s] = {"keypoints": kp, "seen": seen, "pose": pose}
    side = side or max(hands, key=lambda s: int(hands[s]["seen"].sum()), default="right")
    if side not in hands:
        raise NoMotion(f"skill {skill.get('id')} has no tracked {side} hand in its twin")
    fps = float(twin.get("fps") or 10)
    kp, visible, state = hands[side]["keypoints"], hands[side]["seen"], hands[side]["pose"]
    gaze, gaze_seen = _held([(f.get("gaze") or {}).get("target") for f in frames], n, (3,))
    action = np.concatenate([state[1:], state[-1:]], axis=0)
    times = np.array([float(f.get("t", i / fps)) for i, f in enumerate(frames)])
    steps = sorted(skill.get("steps") or [], key=lambda s: float(s.get("t_start") or 0))
    step_idx = np.full(n, -1.0)
    for s in steps:
        if s.get("t_start") is None or s.get("t_end") is None:
            continue
        step_idx[(times >= float(s["t_start"])) & (times < float(s["t_end"]))] = float(s.get("index", 0))
    detections = []
    by_t = {round(float(f.get("t", 0)), 2): f for f in (tracks or {}).get("frames") or []}
    for t in times:
        tf = by_t.get(round(float(t), 2)) or {}
        detections.append([{"label": o.get("label"), "score": float(o.get("score") or 0), "box": o.get("box")}
                           for o in tf.get("objects") or [] if o.get("box")])
    return {"skill_id": skill.get("id"), "title": skill.get("title") or "Recorded skill", "side": side, "fps": fps,
            "t": times, "state": state, "action": action, "keypoints": kp, "visible": visible, "hands": hands, "gaze": gaze,
            "gaze_seen": gaze_seen, "step": step_idx, "steps": steps,
            "detections": detections, "camera": twin.get("camera"),
            "image_size": [(tracks or {}).get("width"), (tracks or {}).get("height")]}


STATE_NAMES = ["wrist_x", "wrist_y", "wrist_z", "wrist_qx", "wrist_qy", "wrist_qz", "wrist_qw", "grip_aperture_m"]
KEYPOINT_NAMES = [f"{j}.{c}" for j in ("wrist", "thumb_cmc", "thumb_mcp", "thumb_ip", "thumb_tip", "index_mcp",
                                       "index_pip", "index_dip", "index_tip", "middle_mcp", "middle_pip", "middle_dip",
                                       "middle_tip", "ring_mcp", "ring_pip", "ring_dip", "ring_tip", "pinky_mcp",
                                       "pinky_pip", "pinky_dip", "pinky_tip") for c in ("x", "y", "z")]


def write_lerobot(demo: dict, out, version: str = "v3.0") -> Path:
    from . import lerobot as lr

    schema = lr.Schema(
        fps=round(demo["fps"]), robot_type="human_hand",
        names={"observation.state": STATE_NAMES, "observation.hand_keypoints": KEYPOINT_NAMES,
               "observation.gaze_target": ["x", "y", "z"], "observation.tracked": ["hand", "gaze"],
               "annotation.step": ["step_index"], "action": [f"next_{n}" for n in STATE_NAMES]},
        notes={"source": "TT-Robotics' auto-labelled human demonstration (no video): hands, gaze and objects from the "
                         "perception models, steps from the skill",
               "frame": "the skill's 3D twin: the camera's frame turned y up and z towards the camera, metres "
                        "(estimated from one camera), origin at the median hand position",
               "side": demo["side"], "skill_id": demo["skill_id"],
               "steps": [{"index": s.get("index"), "title": s.get("title"), "t_start": s.get("t_start"),
                          "t_end": s.get("t_end")} for s in demo["steps"]]})
    ep = lr.Episode({"observation.state": demo["state"], "observation.hand_keypoints": demo["keypoints"].reshape(-1, 63),
                     "observation.gaze_target": demo["gaze"],
                     "observation.tracked": np.stack([demo["visible"], demo["gaze_seen"]], axis=1).astype(np.float32),
                     "annotation.step": demo["step"][:, None],
                     "action": demo["action"]}, demo["title"])
    return (lr.write_v3 if version == "v3.0" else lr.write_v21)(out, schema, [ep])


def write_mcap(demo: dict, path, meta: dict | None = None) -> dict:
    """One MCAP file of the demonstration. Returns {path, messages: {topic: count}}."""
    from mcap_ros2.writer import Writer

    from .ros2 import _short, _stamp, _tf, msgdef

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    counts = {t: 0 for t in HUMAN_TOPICS}
    with path.open("wb") as f:
        w = Writer(f)
        schemas = {t: w.register_msgdef(_short(typ), msgdef(_short(typ))) for t, typ in HUMAN_TOPICS.items()}

        def put(topic, msg, ns):
            w.write_message(topic, schemas[topic], msg, log_time=ns, publish_time=ns, sequence=counts[topic])
            counts[topic] += 1

        put("/tt_robotics/skill", {"data": json.dumps({"skill_id": demo["skill_id"], "title": demo["title"], "side": demo["side"],
                                                  "fps": demo["fps"], "frame": FRAME, "image_size": demo["image_size"],
                                                  **(meta or {})})}, 0)
        cam = (demo.get("camera") or {}).get("position")
        tfs = [_tf(0, CAMERA_FRAME, cam, _CAMERA_IN_TWIN) | {"header": {"stamp": _stamp(0), "frame_id": FRAME}}] if cam else []
        put("/tf_static", {"transforms": tfs}, 0)
        steps = list(demo["steps"])
        t0 = float(demo["t"][0]) if len(demo["t"]) else 0.0
        for i, t in enumerate(demo["t"]):
            ns = round((float(t) - t0) * 1e9)
            hdr = {"stamp": _stamp(ns), "frame_id": FRAME}

            def pose(p, q=(0.0, 0.0, 0.0, 1.0)):
                return {"position": {"x": float(p[0]), "y": float(p[1]), "z": float(p[2])},
                        "orientation": {"x": float(q[0]), "y": float(q[1]), "z": float(q[2]), "w": float(q[3])}}

            for side, h in demo["hands"].items():
                if h["seen"][i]:
                    st = h["pose"][i]
                    put(f"/tt_robotics/hand/{side}/keypoints", {"header": hdr, "poses": [pose(p) for p in h["keypoints"][i]]}, ns)
                    put(f"/tt_robotics/hand/{side}/wrist", {"header": hdr, "pose": pose(st[:3], st[3:7])}, ns)
            if demo["gaze_seen"][i]:
                g = demo["gaze"][i]
                put("/tt_robotics/gaze/target", {"header": hdr, "point": {"x": float(g[0]), "y": float(g[1]), "z": float(g[2])}}, ns)
            dets = []
            for k, d in enumerate(demo["detections"][i]):
                x1, y1, x2, y2 = (float(v) for v in d["box"])
                dets.append({"header": {"stamp": _stamp(ns), "frame_id": CAMERA_FRAME},
                             "results": [{"hypothesis": {"class_id": str(d["label"]), "score": d["score"]},
                                          "pose": {"pose": pose((0, 0, 0)), "covariance": [0.0] * 36}}],
                             "bbox": {"center": {"position": {"x": (x1 + x2) / 2, "y": (y1 + y2) / 2}, "theta": 0.0},
                                      "size_x": x2 - x1, "size_y": y2 - y1}, "id": str(k)})
            put("/tt_robotics/detections", {"header": {"stamp": _stamp(ns), "frame_id": CAMERA_FRAME}, "detections": dets}, ns)
            while steps and float(steps[0].get("t_start") or 0) <= float(t):
                s = steps.pop(0)
                put("/tt_robotics/step", {"data": json.dumps({k: s.get(k) for k in ("index", "title", "t_start", "t_end",
                                                                               "instruction", "why")})}, ns)
        w.finish()
    return {"path": str(path), "messages": counts}


def export(skill: dict, tracks: dict | None, twin: dict | None, fmt: str, out, meta: dict | None = None) -> dict:
    """The demonstration in `fmt` (lerobot, lerobot-v21, mcap) under `out`, validated."""
    from .lerobot import validate

    if not twin or not twin.get("frames"):
        raise NoMotion(f"skill {skill.get('id')} has no 3D twin to export (process its video first)")
    demo = demonstration(skill, tracks, twin)
    out = Path(out)
    res: dict = {"format": fmt, "path": str(out), "frames": len(demo["t"]), "side": demo["side"], "fps": demo["fps"],
                 "tracked": {"hand": round(float(demo["visible"].mean()), 4),
                             "gaze": round(float(demo["gaze_seen"].mean()), 4)}}
    if fmt in ("lerobot", "lerobot-v21"):
        write_lerobot(demo, out, "v3.0" if fmt == "lerobot" else "v2.1")
        v = validate(out)
        res["validation"] = {"ok": v["ok"], "detail": v}
    elif fmt == "mcap":
        from .ros2 import read_back

        w = write_mcap(demo, out / "demonstration.mcap", meta)
        written = {t: c for t, c in w["messages"].items() if c}      # a hand never seen, a skill without steps: no topic
        rb = read_back(w["path"], {t: HUMAN_TOPICS[t] for t in written})
        res["topics"] = [{"topic": t, "type": typ, "messages": rb["counts"].get(t, 0)} for t, typ in HUMAN_TOPICS.items()]
        ok = rb["ok"] and rb["counts"] == written
        res["validation"] = {"ok": ok, "detail": {"read_back": rb["errors"], "written": w["messages"]}}
    else:
        raise ValueError(f"a human demonstration exports as lerobot, lerobot-v21 or mcap, not {fmt!r}")
    res["files"] = sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file())
    return res
