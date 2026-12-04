# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import json
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("mcap_ros2")

from tt_robotics_sim import task  # noqa: E402
from tt_robotics_sim.dataset import build  # noqa: E402
from tt_robotics_sim.datasets import ros2  # noqa: E402


@pytest.fixture(scope="module")
def exported(tmp_path_factory, sort2):
    root = tmp_path_factory.mktemp("mcap")
    ds = build(task.v1_spec(sort2), root / "ds", episodes=3, workers=1, dart=False)  # DECISIONS 36: privileged, nominal, no DART: a few episodes never depend on luck
    res = ros2.write_dataset(root / "ds", root / "mcap")
    return ds, res, root


def test_msgdefs_carry_their_dependencies():
    d = ros2.msgdef("tf2_msgs/TFMessage")
    assert d.startswith("geometry_msgs/TransformStamped[] transforms")
    for dep in ("std_msgs/Header", "builtin_interfaces/Time", "geometry_msgs/Transform",
                "geometry_msgs/Vector3", "geometry_msgs/Quaternion", "geometry_msgs/TransformStamped"):
        assert f"MSG: {dep}\n" in d, dep


def test_one_file_per_successful_episode(exported):
    ds, res, root = exported
    assert res["episodes"] == ds["kept"] and len(res["files"]) == ds["kept"]
    assert sorted(p.name for p in (root / "mcap").iterdir()) == [f"episode_{i:06d}.mcap" for i in range(ds["kept"])]


def test_round_trip_decodes_every_message(exported):
    ds, res, root = exported
    z = np.load(root / "ds" / "episodes.npz")
    first = int(np.argmax(z["success"]))
    n = int(z["ends"][first] - z["starts"][first])
    rb = ros2.read_back(res["files"][0]["path"])
    assert rb["ok"], rb["errors"]
    assert rb["counts"]["/joint_states"] == n and rb["counts"]["/tf"] == n
    assert rb["counts"]["/tt_robotics/joint_command"] == n and rb["counts"]["/tt_robotics/gripper_command"] == n
    assert rb["counts"]["/tt_robotics/episode"] == rb["counts"]["/tt_robotics/task"] == rb["counts"]["/tf_static"] == 1
    assert rb["counts"] == res["files"][0]["messages"]        # everything written is read back
    js = rb["first"]["/joint_states"]
    assert list(js.name)[:2] == ["panda_joint1", "panda_joint2"] and len(js.position) == 9
    assert np.allclose(js.position, z["qpos"][z["starts"][first]], atol=1e-6)
    tf = rb["first"]["/tf"]
    names = [t.child_frame_id for t in tf.transforms]
    assert names == ["panda_tcp", "object/bracket", "object/bolt"]
    q = tf.transforms[0].transform.rotation
    assert abs(q.x ** 2 + q.y ** 2 + q.z ** 2 + q.w ** 2 - 1) < 1e-6
    meta = json.loads(rb["first"]["/tt_robotics/episode"].data)
    assert meta["success"] and meta["seed"] == int(z["seeds"][first]) and meta["simulation_only"]
    assert rb["first"]["/tt_robotics/task"].data.startswith("Put the bracket")


def test_read_back_reports_a_broken_file(exported, tmp_path):
    _, res, _ = exported
    bad = tmp_path / "bad.mcap"
    bad.write_bytes(Path(res["files"][0]["path"]).read_bytes()[:500])
    rb = ros2.read_back(bad)
    assert not rb["ok"] and rb["errors"]


def test_tcp_quaternion_matches_rotation():
    from tt_robotics_sim.ik import top_down

    for yaw in (-2.0, 0.0, 0.7, 3.0):
        R = top_down(yaw)
        x, y, z, w = ros2._quat_from_matrix(R)
        # Rebuild the matrix from the quaternion.
        Q = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        assert np.allclose(Q, R, atol=1e-9)
