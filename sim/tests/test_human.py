# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The expert's own demonstration (research S0) as LeRobot and ROS 2 MCAP, from a synthetic processed skill."""

import json

import numpy as np
import pytest

from tt_robotics_sim.datasets import human
from tt_robotics_sim.datasets import lerobot as lr

N = 30
GAP = range(10, 13)          # the right hand is lost here; its last pose is held


def _hand(at) -> list[list[float]]:
    """A right hand, palm down, fingers along +x: the wrist at `at`."""
    lm = np.zeros((21, 3))
    lm[1:5] = [[0.02, 0, -0.03], [0.04, 0, -0.05], [0.05, 0, -0.06], [0.06, 0, -0.07]]          # thumb
    for j, z in zip((5, 9, 13, 17), (-0.03, -0.01, 0.01, 0.03)):                              # knuckles
        lm[j:j + 4] = [[0.09 + 0.025 * k, 0, z] for k in range(4)]
    return (lm + np.asarray(at)).round(4).tolist()


def _path(i: int) -> list[float]:
    return [0.01 * i, 0.05, -0.2 + 0.005 * i]


@pytest.fixture(scope="module")
def skill():
    frames, tframes = [], []
    for i in range(N):
        t = round(i * 0.1, 1)
        right = None if i in GAP else _hand(_path(i))
        left = _hand([-0.3, 0.0, -0.2]) if i < 5 else None
        gaze = {"origin": [0, 0.4, 0.1], "target": [0.2, 0.0, -0.3], "label": "vase"} if i % 2 == 0 else None
        frames.append({"t": t, "body": None, "hands": {"left": left, "right": right}, "gaze": gaze, "objects": []})
        tframes.append({"t": t, "objects": [{"label": "vase", "score": 0.9, "box": [100.0, 200.0, 180.0, 400.0]}]
                        if i >= 3 else []})
    twin = {"fps": 10, "frames": frames, "up": [0, 1, 0],
            "camera": {"f": 900.0, "cx": 640.0, "cy": 360.0, "person_depth_m": 1.4, "position": [-0.2, 0.3, 1.0]}}
    tracks = {"fps": 10.0, "width": 1280, "height": 720, "frames": tframes}
    sk = {"id": "sk_human", "title": "Place flowers in a vase",
          "steps": [{"index": 1, "title": "Pick up the flowers", "t_start": 0.5, "t_end": 1.5},
                    {"index": 2, "title": "Put them in the vase", "t_start": 2.0, "t_end": 2.6}]}
    return sk, tracks, twin


@pytest.fixture(scope="module")
def demo(skill):
    return human.demonstration(*skill)


def test_the_working_hand_its_path_and_grip(demo):
    assert demo["side"] == "right" and len(demo["t"]) == N and demo["fps"] == 10
    seen = [i for i in range(N) if i not in GAP]
    assert np.allclose(demo["state"][seen, :3], [_path(i) for i in seen], atol=1e-4)
    assert np.allclose(demo["state"][:, 7], np.linalg.norm(np.subtract([0.06, 0, -0.07], [0.165, 0, -0.03])), atol=1e-4)
    assert np.allclose(demo["action"][:-1], demo["state"][1:]) and np.allclose(demo["action"][-1], demo["state"][-1])


def test_wrist_orientation_palm_down_fingers_along_x(demo):
    # x towards the fingers (+x), z out of the palm (-y), so y = z cross x = +z: a +90 degree turn about x.
    q = demo["state"][0, 3:7]
    want = np.array([np.sqrt(0.5), 0, 0, np.sqrt(0.5)])
    assert np.allclose(q, want, atol=1e-4) or np.allclose(q, -want, atol=1e-4)
    assert np.allclose(np.linalg.norm(demo["state"][:, 3:7], axis=1), 1.0)


def test_quaternion_sign_stays_continuous(skill):
    """A hand turning a full circle about y: q and -q are the same rotation, and the state never jumps between them."""
    sk, tracks, twin = skill
    frames = []
    for i, f in enumerate(twin["frames"]):
        a = 2 * np.pi * i / (N - 1)
        R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
        frames.append({**f, "hands": {"left": None, "right": (np.asarray(_hand([0, 0, 0])) @ R.T).tolist()}})
    q = human.demonstration(sk, tracks, {**twin, "frames": frames})["state"][:, 3:7]
    assert (np.einsum("ij,ij->i", q[1:], q[:-1]) > 0.9).all()
    assert q[0] @ q[-1] < 0          # a full turn ends at -q: continuous, not snapped back


def test_a_lost_hand_holds_its_last_pose_and_says_so(demo):
    assert not demo["visible"][list(GAP)].any() and demo["visible"].sum() == N - len(GAP)
    for i in GAP:
        assert np.array_equal(demo["keypoints"][i], demo["keypoints"][GAP.start - 1])
    assert demo["gaze_seen"].sum() == N // 2 and np.allclose(demo["gaze"][1], [0.2, 0.0, -0.3])


def test_steps_and_detections_line_up_with_the_frames(demo):
    step = demo["step"]
    assert set(np.flatnonzero(step == 1)) == set(range(5, 15)) and set(np.flatnonzero(step == 2)) == set(range(20, 26))
    assert (step[[0, 4, 15, 19, 26, 29]] == -1).all()
    assert [len(d) for d in demo["detections"][:4]] == [0, 0, 0, 1]
    assert demo["detections"][3][0]["label"] == "vase" and demo["image_size"] == [1280, 720]


def test_choosing_the_other_hand_and_refusals(skill):
    sk, tracks, twin = skill
    assert human.demonstration(sk, tracks, twin, side="left")["visible"].sum() == 5
    with pytest.raises(human.NoMotion):
        human.demonstration(sk, tracks, {**twin, "frames": [{**f, "hands": {"left": None, "right": None}}
                                                           for f in twin["frames"]]})
    with pytest.raises(human.NoMotion, match="no 3D twin"):
        human.export(sk, tracks, None, "lerobot", "/nonexistent")
    with pytest.raises(ValueError, match="lerobot, lerobot-v21 or mcap"):
        human.export(sk, tracks, twin, "onnx", "/nonexistent")


@pytest.mark.parametrize("fmt, version", [("lerobot", "v3.0"), ("lerobot-v21", "v2.1")])
def test_lerobot_export_validates(skill, demo, tmp_path, fmt, version):
    res = human.export(*skill, fmt, tmp_path / fmt)
    assert res["validation"]["ok"], res["validation"]
    assert res["frames"] == N and res["side"] == "right" and res["tracked"] == {"hand": 0.9, "gaze": 0.5}
    info = json.loads((tmp_path / fmt / "meta" / "info.json").read_text())
    assert info["codebase_version"] == version and info["robot_type"] == "human_hand" and info["total_frames"] == N
    feats = info["features"]
    assert feats["observation.state"]["names"] == human.STATE_NAMES
    assert feats["observation.hand_keypoints"]["shape"] == [63] and feats["observation.tracked"]["shape"] == [2]
    assert info["tt_robotics"]["skill_id"] == "sk_human" and [s["index"] for s in info["tt_robotics"]["steps"]] == [1, 2]
    assert not any(p.endswith(".mp4") for p in res["files"])


@pytest.mark.parametrize("fmt, mode", [("lerobot", "v3"), ("lerobot-v21", "v21")])
def test_lerobot_loads_the_human_dataset(skill, demo, tmp_path, fmt, mode):
    from test_datasets_lerobot import _run_check

    human.export(*skill, fmt, tmp_path / "ds")
    got = _run_check(mode, tmp_path / "ds")
    assert got["episodes"] == 1 and got["frames"] == N and got["fps"] == 10
    assert np.allclose(got["frame0"]["observation.state"], demo["state"][0], atol=1e-6)
    assert got["task0"] == "Place flowers in a vase"
    assert {"observation.hand_keypoints", "observation.tracked", "annotation.step"} <= set(got["keys"])


def test_mcap_export_round_trips(skill, demo, tmp_path):
    pytest.importorskip("mcap_ros2")
    from mcap.reader import make_reader
    from mcap_ros2.decoder import DecoderFactory

    res = human.export(*skill, "mcap", tmp_path / "mc", meta={"consent_checked": "motion_data"})
    assert res["validation"]["ok"], res["validation"]
    counts = {t["topic"]: t["messages"] for t in res["topics"]}
    seen = N - len(GAP)          # a hand is published only in the frames it was tracked
    assert counts == {"/tt_robotics/hand/right/keypoints": seen, "/tt_robotics/hand/right/wrist": seen,
                      "/tt_robotics/hand/left/keypoints": 5, "/tt_robotics/hand/left/wrist": 5, "/tt_robotics/gaze/target": N // 2,
                      "/tt_robotics/detections": N, "/tt_robotics/step": 2, "/tt_robotics/skill": 1, "/tf_static": 1}
    first: dict = {}
    with open(tmp_path / "mc" / "demonstration.mcap", "rb") as f:
        for _, channel, message, msg in make_reader(f, decoder_factories=[DecoderFactory()]).iter_decoded_messages():
            first.setdefault(channel.topic, (message.log_time, msg))
    _, wrist = first["/tt_robotics/hand/right/wrist"]
    p, o = wrist.pose.position, wrist.pose.orientation
    assert wrist.header.frame_id == human.FRAME
    assert np.allclose([p.x, p.y, p.z, o.x, o.y, o.z, o.w], demo["state"][0, :7], atol=1e-9)
    _, kp = first["/tt_robotics/hand/left/keypoints"]
    assert len(kp.poses) == 21 and np.isclose(kp.poses[0].position.x, -0.3)
    t_step, step = first["/tt_robotics/step"]
    assert json.loads(step.data)["title"] == "Pick up the flowers" and t_step == int(0.5e9)
    _, det = first["/tt_robotics/detections"]
    assert det.header.frame_id == human.CAMERA_FRAME and det.detections == []
    tf = first["/tf_static"][1].transforms[0]
    assert (tf.header.frame_id, tf.child_frame_id) == (human.FRAME, human.CAMERA_FRAME)
    assert [tf.transform.rotation.x, tf.transform.rotation.w] == [1.0, 0.0]
    skill_msg = json.loads(first["/tt_robotics/skill"][1].data)
    assert skill_msg["skill_id"] == "sk_human" and skill_msg["consent_checked"] == "motion_data"


def test_mcap_without_steps_or_a_second_hand(skill, tmp_path):
    pytest.importorskip("mcap_ros2")
    sk, tracks, twin = skill
    one_hand = {**twin, "frames": [{**f, "hands": {**f["hands"], "left": None}} for f in twin["frames"]]}
    res = human.export({**sk, "steps": []}, tracks, one_hand, "mcap", tmp_path / "mc")
    assert res["validation"]["ok"], res["validation"]
    counts = {t["topic"]: t["messages"] for t in res["topics"]}
    assert counts["/tt_robotics/hand/left/wrist"] == 0 and counts["/tt_robotics/step"] == 0
    assert counts["/tt_robotics/hand/right/wrist"] == N - len(GAP)
