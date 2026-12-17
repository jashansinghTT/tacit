# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt robotics dataset validate` (DEVSTACK-686.1): LeRobot datasets and ROS 2 bags against a policy's spec, every
mismatch named by field. Fixtures: tests/fixtures/datasets (made by its make.py) and the policy recordings in
tests/fixtures/policy."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

pytest.importorskip("pyarrow")                     # the Adapt stage reads datasets with the robot extra
pytest.importorskip("mcap_ros2")

from tt_robotics.cli import app  # noqa: E402
from tt_robotics.robotics.data import read as rd  # noqa: E402
from tt_robotics.robotics.data import validate as v  # noqa: E402
from tt_robotics.robotics.policy.spec import describe  # noqa: E402
from typer.testing import CliRunner  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
DS = REPO / "tests" / "fixtures" / "datasets"
POL = REPO / "tests" / "fixtures" / "policy"
N17 = POL / "GR00T-N1.7-3B-p150"
XVLA = POL / "xvla-base-p150"
runner = CliRunner()


def _check(dataset: str | Path, spec: Path = N17, maps: list[str] | None = None) -> v.ValidationReport:
    info, policy, notes = v.load_spec(spec)
    return v.validate(rd.read(DS / dataset), info, policy, v.parse_maps(maps), notes=notes)


def _problems(r: v.ValidationReport) -> set[tuple[str, str]]:
    return {(e.field, e.problem) for e in r.errors}


# ------------------------------------------------------------------------------------------------ reading

def test_a_lerobot_v3_dataset_is_read_from_its_metadata_and_first_row():
    ds = rd.read(DS / "lerobot-v3-droid")
    assert (ds.format, ds.version, ds.episodes, ds.frames, ds.fps, ds.layout) == \
        ("lerobot", "v3.0", 2, 32, 15.0, "feature names")
    assert [(c.name, c.width, c.height, c.encoding) for c in ds.cameras] == \
        [("exterior_image_1_left", 128, 72, "image"), ("wrist_image_left", 128, 72, "image")]
    assert [(s.name, s.width) for s in ds.state] == [("eef_9d", 9), ("gripper_position", 1), ("joint_position", 7)]
    assert [(s.key, s.width) for s in ds.actions] == [("action.eef_9d", 9), ("action.gripper_position", 1),
                                                       ("action.joint_position", 7)]
    assert isinstance(ds.cameras[0].sample, bytes) and len(ds.state[2].sample) == 7
    assert ds.tasks == ["put the marker in the cup", "open the top drawer"] and ds.problems == []


def test_a_lerobot_v21_dataset_and_a_lone_state_vector():
    ds = rd.read(DS / "lerobot-v21-mismatch")
    assert (ds.version, ds.episodes, ds.frames) == ("v2.1", 1, 16)
    assert {c.name: (c.width, c.height) for c in ds.cameras} == {"exterior_image_1_left": (96, 72), "top": (128, 72)}
    x = rd.read(DS / "lerobot-v3-xvla")
    assert [(s.key, s.name, s.width) for s in x.state + x.actions] == \
        [("observation.state", "state", 8), ("action", "action", 20)]


def test_gr00t_modality_json_names_the_groups_as_slices(tmp_path):
    root = shutil.copytree(DS / "lerobot-v3-xvla", tmp_path / "ds")
    (root / "meta" / "modality.json").write_text(json.dumps({
        "state": {"arm": {"start": 0, "end": 6}, "gripper": {"start": 6, "end": 8}},
        "action": {"ee": {"start": 0, "end": 20}},
        "video": {"front": {"original_key": "observation.images.image"}},
        "annotation": {"human.task_description": {"original_key": "task_index"}}}))
    ds = rd.read(root)
    assert ds.layout == "meta/modality.json"
    assert [(s.name, s.source) for s in ds.streams] == [
        ("front", "observation.images.image"), ("arm", "observation.state[0:6]"),
        ("gripper", "observation.state[6:8]"), ("ee", "action[0:20]")]
    (root / "meta" / "modality.json").write_text(json.dumps({"state": {"arm": {"start": 0, "end": 9}}}))
    assert rd.read(root).problems == ["meta/modality.json: state.arm is [0:9] of observation.state, which has 8 values"]


def test_a_broken_lerobot_layout_is_a_problem_not_a_crash(tmp_path):
    root = shutil.copytree(DS / "lerobot-v3-droid", tmp_path / "ds")
    (root / "meta" / "stats.json").unlink()                      # LeRobot's bookkeeping: a note, the data still fits
    ds = rd.read(root)
    assert ds.problems == [] and ds.bookkeeping == ["meta/stats.json is missing"]
    assert _check(tmp_path / "ds").ok
    (root / "data" / "chunk-000" / "file-000.parquet").unlink()   # the frames themselves: a problem
    ds = rd.read(root)
    assert "data/chunk-000/file-000.parquet is missing" in ds.problems
    r = v.validate(ds, *v.load_spec(N17)[:2])
    assert not r.ok and ("dataset", "data/chunk-000/file-000.parquet is missing") in _problems(r)
    res = runner.invoke(app, ["dataset", "validate", str(root), "--spec", str(N17), "--json"])
    assert res.exit_code == 1 and json.loads(res.stdout)["error"]["cause"] == "The dataset has 1 layout problem"


def test_repeated_layout_problems_are_one_line_and_flags_are_not_numbers(tmp_path):
    assert v.grouped(["meta/x is missing", "ep 0 has no stats", "ep 1 has no stats", "ep 2 has no stats"]) == \
        ["meta/x is missing", "ep 0 has no stats (and 2 more like it)"]
    assert v.grouped([f"ep {i} has no stats" for i in range(20)]) == ["ep 0 has no stats (and more like it)"]
    root = shutil.copytree(DS / "lerobot-v21-mismatch", tmp_path / "ds")
    info = json.loads((root / "meta" / "info.json").read_text())
    info["features"]["next.done"] = {"dtype": "bool", "shape": [1], "names": None}     # LeRobot's episode-end flag
    (root / "meta" / "info.json").write_text(json.dumps(info))
    import pyarrow as pa
    import pyarrow.parquet as pq
    f = root / "data" / "chunk-000" / "episode_000000.parquet"
    t = pq.read_table(f)
    pq.write_table(t.append_column("next.done", pa.array([False] * (t.num_rows - 1) + [True])), f)
    ds = rd.read(root)
    assert ds.problems == [] and "next.done" in ds.ignored


def test_a_rosbag2_directory_is_read_from_its_topics():
    ds = rd.read(DS / "ros2-droid")
    assert (ds.format, ds.episodes, ds.frames, ds.layout) == ("ros2", 1, 16, "topic names")
    assert ds.fps == pytest.approx(15.0)
    assert [(c.name, c.width, c.height) for c in ds.cameras] == \
        [("exterior_image_1_left", 128, 72), ("wrist_image_left", 128, 72)]
    assert [(s.key, s.name, s.width) for s in ds.state] == [
        ("/observation/state/eef_9d", "eef_9d", 9), ("/observation/state/gripper_position", "gripper_position", 1),
        ("/observation/state/joint_position", "joint_position", 7)]
    assert [(s.name, s.width) for s in ds.actions] == [("eef_9d", 9), ("gripper_position", 1), ("joint_position", 7)]
    assert ds.tasks == ["put the marker in the cup"]


def test_topic_names_decide_cameras_actions_and_instructions():
    assert rd._topic_camera("/cameras/wrist_left/image_raw/compressed") == "wrist_left"
    assert rd._topic_camera("/camera/color/image_raw") == "camera"
    assert rd._topic_camera("/observation/images/image/compressed") == "image"     # as convert writes LeRobot's
    assert rd._topic_camera("/robot/images/wrist") == "wrist"
    assert rd._topic_kind("/tt_robotics/joint_command") == "action"
    assert rd._topic_kind("/robot/cmd_vel") == "action"
    assert rd._topic_kind("/joint_states") == "state"
    ds = rd.read(DS / "ros2-mismatch.mcap")
    assert [(s.kind, s.name, s.width) for s in ds.streams] == [
        ("camera", "camera", 64), ("state", "joint_states", 9), ("action", "joint_command", 7)]
    assert ds.cameras[0].encoding == "sensor_msgs/msg/Image" and ds.tasks == []


def test_a_directory_of_mcap_files_is_one_episode_each(tmp_path):
    for i in range(3):
        shutil.copy(DS / "ros2-mismatch.mcap", tmp_path / f"episode_{i:06d}.mcap")
    ds = rd.read(tmp_path)
    assert (ds.episodes, ds.frames) == (3, 48)
    nested = tmp_path / "bags"
    for i in range(2):
        shutil.copytree(DS / "ros2-droid", nested / f"ep{i}")
    assert rd.read(nested).episodes == 2


def test_ros1_and_sqlite_bags_say_how_to_convert(tmp_path):
    (tmp_path / "run.bag").write_bytes(b"#ROSBAG V2.0\n")
    with pytest.raises(rd.Unsupported) as e:
        rd.read(tmp_path / "run.bag")
    assert "ROS 1" in str(e.value) and "rosbags-convert" in e.value.next_step
    bag = tmp_path / "bag"
    bag.mkdir()
    (bag / "metadata.yaml").write_text("rosbag2_bagfile_information:\n  storage_identifier: sqlite3\n")
    with pytest.raises(rd.Unsupported, match="sqlite3"):
        rd.read(bag)
    (tmp_path / "notes.txt").write_text("hi")
    with pytest.raises(rd.NotADataset):
        rd.read(tmp_path / "notes.txt")


# ------------------------------------------------------------------------------------------------ the check

def test_the_matching_datasets_fit_gr00t_n17():
    for name in ("lerobot-v3-droid", "ros2-droid"):
        r = _check(name)
        assert r.ok and r.errors == [] and r.unused == [], (name, r.errors)
        assert all(row.ok for row in r.fields)
        assert [row.field for row in r.fields] == [
            "images.exterior_image_1_left", "images.wrist_image_left", "state.eef_9d", "state.gripper_position",
            "state.joint_position", "instruction", "actions.eef_9d", "actions.gripper_position",
            "actions.joint_position"]
        assert r.policy["name"] == "GR00T-N1.7-3B-p150"
        assert "2 cameras (2 frames each at steps [-15, 0]" in r.policy["takes"]


def test_a_lerobot_mismatch_is_named_field_by_field():
    r = _check("lerobot-v21-mismatch")
    assert not r.ok
    assert _problems(r) == {
        ("images.wrist_image_left", "missing camera"), ("images.exterior_image_1_left", "wrong frame size"),
        ("state.gripper_position", "missing state group"), ("state.joint_position", "wrong state width"),
        ("actions.eef_9d", "missing action group"), ("actions.joint_position", "wrong action width")}
    size = next(e for e in r.errors if e.problem == "wrong frame size")
    assert size.got == "96x72" and "[1.686, 1.814]" in size.expected
    missing = next(e for e in r.errors if e.field == "images.wrist_image_left")
    assert "observation.images.top" in missing.got
    width = next(e for e in r.errors if e.field == "state.joint_position")
    assert (width.expected, width.got) == (7, 6)
    assert r.unused == ["observation.images.top"]
    ok = {row.field for row in r.fields if row.ok}
    assert ok == {"state.eef_9d", "instruction", "actions.gripper_position"}


def test_a_ros_bag_mismatch_and_map_pairs_differently_named_topics():
    r = _check("ros2-mismatch.mcap")
    assert ("instruction", "missing instruction") in _problems(r)
    assert ("state.joint_position", "missing state group") in _problems(r)
    r = _check("ros2-mismatch.mcap", maps=["images.exterior_image_1_left=/camera/color/image_raw",
                                           "state.joint_position=/joint_states[0:7]",
                                           "actions.joint_position=/joint_command"])
    rows = {row.field: row for row in r.fields}
    assert rows["state.joint_position"].ok and rows["state.joint_position"].source == "/joint_states[0:7]"
    assert rows["actions.joint_position"].ok and rows["actions.joint_position"].paired == "--map"
    assert ("images.exterior_image_1_left", "wrong frame size") in _problems(r)    # 64x64 is square, N1.7 wants 16:9
    assert "/joint_states" not in r.unused


def test_a_lone_vector_pairs_with_a_lone_group_whatever_its_name():
    r = _check("lerobot-v3-xvla", XVLA)
    assert r.ok, r.errors
    assert not any("timing_ms" in n or "demo request" in n for n in r.notes)    # the adapter's notes are not ours
    rows = {row.field: row for row in r.fields}
    assert rows["actions.actions"].source == "action" and rows["actions.actions"].paired == "only one"
    assert rows["state.state"].paired == "name"
    assert r.policy["contract"] == "reduced"
    r = _check("ros2-mismatch.mcap", XVLA)
    assert ("state.state", "wrong state width") in _problems(r)      # /joint_states has 9, X-VLA's base takes 8


def test_maps_that_name_nothing_are_usage_errors():
    ds = rd.read(DS / "ros2-mismatch.mcap")
    info = v.load_spec(N17)[0]
    bad = {"images.nope=/camera/color/image_raw": "has no field images.nope",
           "state.joint_position=/nope": "the dataset has no /nope",
           "state.joint_position=/camera/color/image_raw": "is a camera",
           "images.wrist_image_left=/joint_states": "is a vector",
           "state.joint_position=/joint_states[0:10]": "has 9 values",
           "images.wrist_image_left=/camera/color/image_raw[0:2]": "cannot be sliced"}
    for item, says in bad.items():
        with pytest.raises(v.MapError, match=says.replace("[", r"\[")):
            v.validate(ds, info, maps=v.parse_maps([item]))
    for item in ("joint_position=/joint_states", "state.x", "state.x=/a[3:1]"):
        with pytest.raises(v.MapError):
            v.parse_maps([item])


def test_the_frame_rate_is_checked_when_the_policy_gives_one():
    info = v.load_spec(N17)[0]
    info.inputs.fps = 30.0
    r = v.validate(rd.read(DS / "lerobot-v3-droid"), info)
    assert ("fps", "wrong frame rate") in _problems(r)
    assert next(row for row in r.fields if row.field == "fps").found == "15 fps"


def test_every_spec_kind_reads_the_same_inputs(tmp_path):
    rec_info, _, _ = v.load_spec(N17)
    info_file = tmp_path / "info.json"
    info_file.write_text((N17 / "info.json").read_text())
    spec_file = tmp_path / "spec.json"
    spec_file.write_text(json.dumps(describe(rec_info, url="recorded").to_dict()))
    from_info, pol, _ = v.load_spec(info_file)
    from_spec, _, notes = v.load_spec(spec_file)
    for i in (from_info, from_spec):
        assert i.inputs.cameras == rec_info.inputs.cameras
        assert i.inputs.state_groups == rec_info.inputs.state_groups
        assert i.inputs.action_groups == rec_info.inputs.action_groups
        assert i.inputs.frames_per_camera == 2 and i.inputs.video_delta_indices == [-15, 0]
    assert pol["url"] == f"file:{info_file}"
    assert notes and "not checked" in notes[0]                       # spec --json gives frame sizes in words only
    xvla_file = tmp_path / "xvla-info.json"
    xvla_file.write_text((XVLA / "info.json").read_text())
    info, pol, _ = v.load_spec(xvla_file)
    assert pol["contract"] == "reduced" and info.inputs.cameras == ["image", "image2", "image3"]
    (tmp_path / "other.json").write_text("{}")
    with pytest.raises(v.SpecError):
        v.load_spec(tmp_path / "other.json")
    (tmp_path / "empty").mkdir()
    with pytest.raises(v.SpecError):
        v.load_spec(tmp_path / "empty")                               # a directory without info.json


def test_the_check_reads_no_model_by_name():
    """No per-model code (v3 D8): no name, attribute or string in the code names a model (prose may)."""
    import ast

    for name in ("read.py", "validate.py", "convert.py"):       # finetune.py's FAMILIES is data about model families
        path = REPO / "backend/tt_robotics/robotics/data" / name
        tree = ast.parse(path.read_text())
        docs = {id(n.body[0].value) for n in ast.walk(tree)
                if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef)) and n.body
                and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
        words = [n.id for n in ast.walk(tree) if isinstance(n, ast.Name)]
        words += [n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)]
        words += [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                  and id(n) not in docs]
        for w in words:
            assert not any(m in w.lower() for m in ("gr00t", "xvla", "x-vla", "groot")), (path.name, w)


# ------------------------------------------------------------------------------------------------ the command

def test_validate_prints_each_field_and_exits_0_when_it_fits():
    res = runner.invoke(app, ["dataset", "validate", str(DS / "lerobot-v3-droid"), "--spec", str(N17)])
    assert res.exit_code == 0, res.output
    import re
    assert re.search(r"✓\s+images\.wrist_image_left\s+observation\.images\.wrist_image_left: 128x72", res.stdout)
    assert "The dataset fits GR00T-N1.7-3B-p150" in res.stdout


def test_validate_json_on_a_mismatch_exits_1_with_the_report_and_a_card():
    res = runner.invoke(app, ["dataset", "validate", str(DS / "lerobot-v21-mismatch"), "--spec", str(N17), "--json"])
    assert res.exit_code == 1
    out = json.loads(res.stdout)
    assert out["ok"] is False and len(out["errors"]) == 6 and len(out["fields"]) == 9
    assert out["error"]["cause"] == "6 fields of the dataset do not fit GR00T-N1.7-3B-p150"
    assert "state.joint_position: wrong state width; expected 7; got 6" in out["error"]["detail"].splitlines()
    assert out["command"].endswith(f"dataset validate {DS / 'lerobot-v21-mismatch'} --spec {N17}")
    assert out["dataset"]["summary"] == "LeRobot v2.1: 1 episode, 16 frames, 15 fps"


def test_validate_maps_render_as_one_option():
    res = runner.invoke(app, ["dataset", "validate", str(DS / "ros2-mismatch.mcap"), "--spec", str(XVLA), "--json",
                              "--map", "state.state=/joint_states[0:8]", "--map",
                              "images.image=/camera/color/image_raw,actions.actions=/joint_command"])
    out = json.loads(res.stdout)
    rows = {r["field"]: r for r in out["fields"]}
    assert rows["state.state"]["ok"] and rows["images.image"]["ok"]
    assert ("actions.actions", "wrong action width") in {(e["field"], e["problem"]) for e in out["errors"]}
    pairs = "state.state=/joint_states[0:8],images.image=/camera/color/image_raw,actions.actions=/joint_command"
    assert f"--map '{pairs}'" in out["command"]


@pytest.mark.parametrize("args, code, cause", [
    (["--spec", str(N17), "--model", "http://x"], 2, "Give --model or --spec, not both"),
    (["--spec", str(N17), "--map", "nope"], 2, "--map names nothing"),
    (["--spec", str(DS / "lerobot-v3-droid" / "meta" / "info.json")], 2, "Not a policy spec"),
])
def test_validate_usage_errors_exit_2(args, code, cause):
    res = runner.invoke(app, ["dataset", "validate", str(DS / "lerobot-v3-droid"), *args, "--json"])
    assert res.exit_code == code and json.loads(res.stdout)["error"]["cause"] == cause, res.output


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every file")
def test_a_path_this_user_cannot_read_is_a_card_not_a_traceback(tmp_path):
    """Nate's QB2 test, finding 17: `dataset validate /tmp` ended in a PermissionError traceback (/tmp holds other
    users' directories). A directory it may not look into is no dataset; a dataset file it may not read says so."""
    other = tmp_path / "scan" / "someone-else"
    other.mkdir(parents=True)
    (other / "metadata.yaml").write_text("x")
    other.chmod(0o000)
    bag = tmp_path / "locked"
    bag.mkdir()
    shutil.copy(next((DS / "ros2-droid").rglob("*.mcap")), bag / "ep0.mcap")
    (bag / "ep0.mcap").chmod(0o000)
    try:
        res = runner.invoke(app, ["dataset", "validate", str(tmp_path / "scan"), "--spec", str(N17), "--json"])
        err = json.loads(res.stdout)["error"]
        assert res.exit_code == 2 and isinstance(res.exception, SystemExit), res.exception
        assert err["cause"] == f"{tmp_path / 'scan'} is not a dataset TT-Robotics can read"
        assert err["detail"].startswith("Not a LeRobot dataset")
        res = runner.invoke(app, ["dataset", "validate", str(bag), "--spec", str(N17)])
        assert res.exit_code == 2 and "Traceback" not in res.output and "Permission denied" in res.stderr
        with pytest.raises(rd.NotADataset, match="cannot read .*ep0.mcap: Permission denied"):
            rd.read(bag)
    finally:
        other.chmod(0o755)
        (bag / "ep0.mcap").chmod(0o644)


def test_validate_a_ros1_bag_exits_7_naming_the_converter(tmp_path):
    (tmp_path / "run.bag").write_bytes(b"#ROSBAG V2.0\n")
    res = runner.invoke(app, ["dataset", "validate", str(tmp_path / "run.bag"), "--spec", str(N17), "--json"])
    out = json.loads(res.stdout)
    assert res.exit_code == 7 and "rosbags-convert" in out["error"]["actions"][0]["label"]


class _Recording(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):  # noqa: N802
        f = self.server.dir / f"{self.path.strip('/')}.json"
        data = f.read_bytes() if f.is_file() else b'{"detail": "Not Found"}'
        self.send_response(200 if f.is_file() else 404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


@pytest.fixture()
def served():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Recording)
    srv.dir = XVLA
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def test_validate_against_a_served_policy(served, monkeypatch):
    res = runner.invoke(app, ["dataset", "validate", str(DS / "lerobot-v3-xvla"), "--model", served, "--json"])
    assert res.exit_code == 0, res.output
    out = json.loads(res.stdout)
    assert out["policy"]["url"] == served and out["policy"]["contract"] == "reduced"
    from tt_robotics.robotics import running
    monkeypatch.setattr(running, "running", lambda probe=True: [])
    res = runner.invoke(app, ["dataset", "validate", str(DS / "lerobot-v3-xvla"), "--json"])
    assert res.exit_code == 1 and json.loads(res.stdout)["error"]["cause"] == "No robotics policy is running"


# ------------------------------------------------------------------------------------------------ the fixtures

def test_the_fixtures_are_what_make_py_writes(tmp_path):
    spec = importlib.util.spec_from_file_location("make_fixtures", DS / "make.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["make_fixtures"] = mod
    spec.loader.exec_module(mod)
    mod.main(tmp_path)
    for name in ("lerobot-v3-droid", "lerobot-v21-mismatch", "lerobot-v3-xvla", "ros2-droid", "ros2-mismatch.mcap"):
        a, b = rd.read(DS / name).to_dict(), rd.read(tmp_path / name).to_dict()
        a.pop("path"), b.pop("path")
        assert a == b, name


# ------------------------------------------------------------------------------------------------ convert

from tt_robotics.robotics.data import convert as cv  # noqa: E402


def test_a_ros_bag_becomes_a_lerobot_dataset_that_still_fits(tmp_path):
    r = cv.convert(DS / "ros2-droid", tmp_path / "out", "lerobot")
    assert r.ok and (r.episodes, r.frames, r.dropped) == (1, 16, 0) and r.problems == []
    assert r.names["/observation/state/joint_position"] == "observation.state.joint_position"
    assert r.names["/wrist_image_left/image_raw/compressed"] == "observation.images.wrist_image_left"
    out = rd.read(tmp_path / "out")
    assert out.summary() == "LeRobot v3.0: 1 episode, 16 frames, 15 fps" and out.tasks == ["put the marker in the cup"]
    assert _check(tmp_path / "out").ok


def test_lerobot_to_mcap_and_back_keeps_values_frames_and_tasks(tmp_path):
    import numpy as np
    import pyarrow.parquet as pq

    cv.convert(DS / "lerobot-v3-droid", tmp_path / "mcap", "mcap")
    assert sorted(p.name for p in (tmp_path / "mcap").iterdir()) == ["episode_000000.mcap", "episode_000001.mcap"]
    mc = rd.read(tmp_path / "mcap")
    assert (mc.episodes, mc.frames) == (2, 32) and mc.tasks == ["put the marker in the cup", "open the top drawer"]
    r = cv.convert(tmp_path / "mcap", tmp_path / "back", "lerobot-v21")
    assert r.ok and r.dst["version"] == "v2.1" and _check(tmp_path / "back").ok
    a = pq.read_table(DS / "lerobot-v3-droid" / "data" / "chunk-000" / "file-000.parquet")
    b = pq.read_table(tmp_path / "back" / "data" / "chunk-000" / "episode_000001.parquet")
    first = a.filter(pq.ParquetFile(DS / "lerobot-v3-droid/data/chunk-000/file-000.parquet").read().column(
        "episode_index").to_numpy() == 1)
    assert np.allclose(np.array(first.column("observation.state.joint_position").to_pylist()),
                       np.array(b.column("observation.state.joint_position").to_pylist()), atol=1e-6)
    assert first.column("observation.images.wrist_image_left").to_pylist()[3]["bytes"] == \
        b.column("observation.images.wrist_image_left").to_pylist()[3]["bytes"]


def test_a_camera_named_image_survives_the_round_trip(tmp_path):
    cv.convert(DS / "lerobot-v3-xvla", tmp_path / "bag", "mcap")
    assert [c.name for c in rd.read(tmp_path / "bag").cameras] == ["image", "image2", "image3"]
    assert _check(tmp_path / "bag", XVLA).ok


def test_map_names_and_slices_on_the_way_and_raw_frames_become_png(tmp_path):
    from PIL import Image

    cv.convert(DS / "ros2-mismatch.mcap", tmp_path / "out", "lerobot", task="reach the cup", maps=v.parse_maps([
        "state.joint_position=/joint_states[0:7]", "state.gripper_position=/joint_states[7:9]",
        "actions.joint_position=/joint_command", "images.exterior_image_1_left=/camera/color/image_raw"]))
    out = rd.read(tmp_path / "out")
    assert [(s.key, s.width) for s in out.state + out.actions] == [
        ("observation.state.joint_position", 7), ("observation.state.gripper_position", 2),
        ("action.joint_position", 7)]
    cam = out.cameras[0]
    assert cam.key == "observation.images.exterior_image_1_left"
    assert Image.open(__import__("io").BytesIO(cam.sample)).size == (64, 64) and out.tasks == ["reach the cup"]


def test_a_bag_is_sampled_at_its_state_topic_and_early_frames_are_dropped(tmp_path):
    from mcap_ros2.writer import Writer
    from tt_robotics_sim.datasets import ros2

    with (tmp_path / "ep.mcap").open("wb") as f:
        w = Writer(f)
        arr = w.register_msgdef("std_msgs/Float64MultiArray", ros2.msgdef("std_msgs/Float64MultiArray"))
        layout = {"dim": [], "data_offset": 0}
        for i in range(10):                                           # state at 10 Hz from t=0
            w.write_message("/observation/state", arr, {"layout": layout, "data": [float(i)]}, log_time=i * 10**8)
        for i in range(3):                                            # commands at 3 Hz from t=0.25 s
            t = 25 * 10**7 + i * 333 * 10**6
            w.write_message("/action", arr, {"layout": layout, "data": [10.0 + i]}, log_time=t)
        w.finish()
    r = cv.convert(tmp_path / "ep.mcap", tmp_path / "out", "lerobot", task="hold")
    assert (r.frames, r.dropped) == (7, 3) and "3 frames at episode starts dropped" in r.notes[0]
    import pyarrow.parquet as pq
    t = pq.read_table(tmp_path / "out" / "data" / "chunk-000" / "file-000.parquet")
    assert t.column("observation.state").to_pylist() == [3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0]
    assert t.column("action").to_pylist() == [10.0, 10.0, 10.0, 11.0, 11.0, 11.0, 11.0]    # sample and hold


def test_convert_refuses_what_it_cannot_do(tmp_path):
    (tmp_path / "full").mkdir()
    (tmp_path / "full" / "x").write_text("x")
    cases = [((DS / "ros2-droid", tmp_path / "full", "lerobot"), "exists and is not empty"),
             ((DS / "ros2-droid", tmp_path / "a", "parquet"), "write lerobot, lerobot-v21 or mcap"),
             ((DS / "lerobot-v3-droid", tmp_path / "b", "lerobot-v21"), "already a LeRobot dataset"),
             ((DS / "ros2-mismatch.mcap", tmp_path / "c", "lerobot"), "pass --task TEXT")]
    for args, says in cases:
        with pytest.raises(cv.ConvertError, match=says):
            cv.convert(*args)
    with pytest.raises(cv.ConvertError, match="both be named joint_states"):
        cv.convert(DS / "ros2-mismatch.mcap", tmp_path / "d", "lerobot", task="t",
                   maps=v.parse_maps(["state.joint_states=/joint_command"]))


def test_a_video_camera_without_its_files_is_refused_with_the_reason(tmp_path):
    root = shutil.copytree(DS / "lerobot-v3-xvla", tmp_path / "ds")
    info = json.loads((root / "meta" / "info.json").read_text())
    info["features"]["observation.images.image"]["dtype"] = "video"          # says video, has no videos/ folder
    (root / "meta" / "info.json").write_text(json.dumps(info))
    with pytest.raises(cv.ConvertError, match="problems of its own"):
        cv.convert(root, tmp_path / "out", "mcap")
    res = runner.invoke(app, ["dataset", "convert", str(root), str(tmp_path / "out2"), "--to", "mcap", "--json"])
    assert res.exit_code == 1 and "does not say which video file" in json.loads(res.stdout)["error"]["detail"]


def test_convert_cli_json_and_its_next_step(tmp_path):
    res = runner.invoke(app, ["dataset", "convert", str(DS / "ros2-droid"), str(tmp_path / "out"), "--to", "lerobot",
                              "--json"])
    assert res.exit_code == 0, res.output
    out = json.loads(res.stdout)
    assert out["ok"] and out["episodes"] == 1 and out["dst"]["summary"].startswith("LeRobot v3.0")
    assert out["command"].endswith(f"dataset convert {DS / 'ros2-droid'} {tmp_path / 'out'} --to lerobot")
    assert out["next"].endswith(f"dataset validate {tmp_path / 'out'} --model MODEL")
    res = runner.invoke(app, ["dataset", "convert", str(DS / "ros2-droid"), str(tmp_path / "out"), "--to", "lerobot",
                              "--json"])
    assert res.exit_code == 1 and json.loads(res.stdout)["error"]["cause"] == "Cannot convert"


# ------------------------------------------------------------------------------------------------ finetune

from tt_robotics.cli.ui import Failure  # noqa: E402
from tt_robotics.robotics.data import finetune as ft  # noqa: E402


def _job(model="changh95/GR00T-N1.6-3B-p150", dataset=DS / "lerobot-v3-droid", **cfg):
    return ft.job_from_options(model, str(dataset), **cfg)


@pytest.mark.parametrize("model, family", [("changh95/GR00T-N1.6-3B-p150", "GR00T N1.x"),
                                           ("changh95/xvla-base-p150", "X-VLA"), ("changh95/RLDX-1-PT-p150", "RLDX-1")])
def test_every_robot_policy_says_fine_tuning_is_not_available_and_why(model, family):
    with pytest.raises(Failure) as e:
        ft.plan(_job(model))
    f = e.value
    assert f.code == 7 and f.cause == f"Fine-tuning {family} is not available on Tenstorrent hardware yet"
    assert "Q1 2027" in f.detail and f.evidence.startswith("What a job would need:")
    assert any(a.startswith("Meanwhile:") for a in f.actions)


def test_a_model_no_family_knows_and_bad_jobs_are_refused():
    with pytest.raises(Failure, match="No fine-tuning backend knows tacit/cohost-vision") as e:
        ft.plan(_job("tacit/cohost-vision"))
    assert e.value.code == 7
    for job, code, says in [({"kind": "train"}, 2, "Not a fine-tuning job"),
                            ({**_job(), "target": "gpu-host"}, 7, "run here only"),
                            (_job(lr=0.1), 2, "Unknown fine-tuning option: lr"),
                            (_job(dataset=REPO / "README.md"), 2, "Not a dataset"),
                            (ft.job_from_options("changh95/GR00T-N1.6-3B-p150", None), 2,
                             "names a model and a dataset")]:
        with pytest.raises(Failure, match=says) as e:
            ft.plan(job)
        assert e.value.code == code


def test_the_hardware_a_job_needs_is_written_down():
    rows = {r["name"]: r for r in ft.backends()}
    assert not any(r["available"] for r in rows.values())
    assert "48 GB" in rows["GR00T N1.x"]["needs"] and "at least 2 Blackhole chips" in rows["GR00T N1.x"]["needs"]
    assert "within one Blackhole chip" in rows["X-VLA"]["needs"]
    assert all("estimate" in r["needs"].lower() for r in rows.values() if r["params_b"])


@pytest.fixture()
def fake_backend(monkeypatch, tmp_path):
    """A backend that 'fine-tunes' X-VLA by writing a file, and a box with four chips where chip 0 is held."""
    from tt_robotics.robotics import chips

    calls = []

    def run(plan, ui):
        calls.append(plan.chips)
        (tmp_path / "ckpt.pt").write_text("x")
        return str(tmp_path / "ckpt.pt")

    monkeypatch.setattr(ft, "BACKENDS", [ft.Backend("fake", ("changh95/xvla-base-p150",), "a test", 2, run)])
    held = chips.Holder(0, "model", "tt-model-cohost-vision-p150")
    monkeypatch.setattr(chips, "chip_ids", lambda: [0, 1, 2, 3])
    monkeypatch.setattr(chips, "holders", lambda **kw: {0: held, 1: None, 2: None, 3: None})
    claims = []

    class _Claim:
        def __init__(self, c, label):
            claims.append(("claim", c, label))

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            claims.append(("release",))

    monkeypatch.setattr(chips, "claim", lambda c, label, **kw: _Claim(c, label))
    return calls, claims


def test_a_backend_runs_on_free_chips_it_claims_and_releases(fake_backend):
    calls, claims = fake_backend
    p = ft.plan(_job("changh95/xvla-base-p150", DS / "lerobot-v3-xvla"))
    assert p.chips == [1, 2] and p.job["inputs"]["config"]["chips"] == [1, 2]
    rec = ft.run(p)
    assert rec.state == "done" and rec.checkpoint.endswith("ckpt.pt") and calls == [[1, 2]]
    assert claims == [("claim", [1, 2], "finetune changh95/xvla-base-p150"), ("release",)]
    assert rec.job["outputs"]["checkpoint"] == rec.checkpoint
    rows = {r["name"]: r for r in ft.backends()}
    assert rows["X-VLA"]["available"] and rows["X-VLA"]["backend"] == "fake"


def test_a_job_never_takes_a_held_chip(fake_backend):
    with pytest.raises(Failure, match="needs 2 free chips") as e:
        ft.plan(_job("changh95/xvla-base-p150", DS / "lerobot-v3-xvla", chips=[0, 1]))
    assert "chip 0: tt-model-cohost-vision-p150" in e.value.detail and e.value.code == 1
    with pytest.raises(Failure, match="No chip 7"):
        ft.plan(_job("changh95/xvla-base-p150", DS / "lerobot-v3-xvla", chips="7"))


def test_finetune_cli_exits_7_with_the_job_and_lists_families():
    res = runner.invoke(app, ["finetune", "changh95/GR00T-N1.7-3B-p150", "--dataset", str(DS / "lerobot-v3-droid"),
                              "--steps", "100", "--json"])
    assert res.exit_code == 7
    out = json.loads(res.stdout)
    assert out["ok"] is False and out["family"]["name"] == "GR00T N1.x"
    assert out["job"]["inputs"] == {"model": "changh95/GR00T-N1.7-3B-p150", "dataset": str(DS / "lerobot-v3-droid"),
                                    "config": {"steps": 100}}
    res = runner.invoke(app, ["finetune", "--list", "--json"])
    assert res.exit_code == 0 and [r["name"] for r in json.loads(res.stdout)["families"]] == ["GR00T N1.x", "X-VLA",
                                                                                            "RLDX-1"]
    res = runner.invoke(app, ["finetune", "--list"])
    assert "not available here yet" in res.stdout and "Why not yet:" in res.stdout


# ------------------------------------------------------------------------------------------------ the API

@pytest.fixture()
def api(monkeypatch):
    """The Adapt router on a bare app; the job runner is faked and records the argv it would run."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from tt_robotics import jobs
    from tt_robotics.robotics.data.api import router

    ran = []
    monkeypatch.setattr(jobs, "run_command", lambda argv, kind: ran.append((argv, kind)) or
                        {"id": "job_1", "kind": kind, "cli": " ".join(argv[:-1])}, raising=False)
    a = FastAPI()
    a.include_router(router)
    c = TestClient(a)
    c.ran = ran
    return c


def test_the_adapt_routes_are_mounted_in_the_app():
    from tt_robotics.app import app as web

    assert {"/api/robotics/dataset/validate", "/api/robotics/dataset/convert", "/api/robotics/finetune"} <= \
        set(web.openapi()["paths"])


def test_api_validate_runs_the_command_the_page_shows(api, served):
    r = api.post("/api/robotics/dataset/validate", json={"path": str(DS / "lerobot-v3-xvla"), "model": served,
                                                         "map": ["state.state=observation.state"]})
    assert r.status_code == 200, r.json()
    argv, kind = api.ran[-1]
    assert kind == "validate" and argv == ["tt", "robotics", "dataset", "validate", str(DS / "lerobot-v3-xvla"),
                                           "--model", served, "--map", "state.state=observation.state", "--json"]
    assert r.json()["command"] == " ".join(argv[:-1])
    r = api.post("/api/robotics/dataset/validate", json={"path": str(DS / "lerobot-v3-droid"), "spec": str(N17)})
    assert r.status_code == 200 and api.ran[-1][0][-3:] == ["--spec", str(N17), "--json"]


def test_api_validate_refuses_before_a_job(api, monkeypatch):
    from tt_robotics.robotics import running

    monkeypatch.setattr(running, "running", lambda probe=True: [])
    cases = [({"path": ""}, 400, "bad_request"), ({"path": "relative/ds"}, 400, "bad_request"),
             ({"path": "/nowhere/ds"}, 404, "not_found"),
             ({"path": str(DS / "lerobot-v3-droid"), "model": "x", "spec": str(N17)}, 400, "bad_request"),
             ({"path": str(DS / "lerobot-v3-droid")}, 404, "no_policy")]
    for body, status, code in cases:
        r = api.post("/api/robotics/dataset/validate", json=body)
        assert (r.status_code, r.json()["error"]["code"]) == (status, code), body
    assert api.ran == []


def test_api_convert_defaults_dst_next_to_src_and_refuses_an_existing_one(api, tmp_path):
    src = shutil.copytree(DS / "ros2-droid", tmp_path / "bag")
    r = api.post("/api/robotics/dataset/convert", json={"src": str(src), "to": "lerobot-v21"})
    assert r.status_code == 200
    assert api.ran[-1] == (["tt", "robotics", "dataset", "convert", str(src), str(tmp_path / "bag-lerobot-v21"),
                            "--to", "lerobot-v21", "--json"], "convert")
    (tmp_path / "bag-lerobot-v21").mkdir()
    (tmp_path / "bag-lerobot-v21" / "x").write_text("x")
    r = api.post("/api/robotics/dataset/convert", json={"src": str(src), "to": "lerobot-v21"})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "exists")
    r = api.post("/api/robotics/dataset/convert", json={"src": str(src), "to": "hdf5"})
    assert r.status_code == 400


def test_api_finetune_lists_families_and_runs_the_command(api):
    r = api.get("/api/robotics/finetune")
    assert r.status_code == 200 and r.json()["command"] == "tt robotics finetune --list"
    assert [f["name"] for f in r.json()["families"]] == ["GR00T N1.x", "X-VLA", "RLDX-1"]
    r = api.post("/api/robotics/finetune", json={"model": "changh95/xvla-base-p150",
                                                 "dataset": str(DS / "lerobot-v3-xvla"), "chips": [2, 3]})
    assert r.status_code == 200 and api.ran[-1] == (
        ["tt", "robotics", "finetune", "changh95/xvla-base-p150", "--dataset", str(DS / "lerobot-v3-xvla"),
         "--chips", "2,3", "--json"], "finetune")


def test_convert_without_dst_writes_next_to_the_source(tmp_path):
    src = shutil.copytree(DS / "ros2-droid", tmp_path / "bag")
    res = runner.invoke(app, ["dataset", "convert", str(src), "--to", "lerobot", "--json"])
    assert res.exit_code == 0, res.output
    assert json.loads(res.stdout)["dst"]["path"] == str(tmp_path / "bag-lerobot")


# ------------------------------------------------------------------------------------------------ real-world layouts

def _video_dataset(tmp_path, version: str, cameras=("front",), steps=(6, 4), size=(64, 36)):
    """A LeRobot dataset whose cameras are mp4 videos, laid out as LeRobot writes them: v3.0 keeps every episode in one
    file with per-episode offsets in meta/episodes, v2.1 one file per episode. Frame i of episode e is grey 20*e+i."""
    import cv2
    import numpy as np
    import pyarrow as pa
    import pyarrow.parquet as pq
    from tt_robotics_sim.datasets import lerobot as lr

    schema = lr.Schema(fps=15, robot_type="test", names={"observation.state": ["a", "b"], "action": ["c"]})
    eps = [lr.Episode({"observation.state": np.zeros((n, 2)), "action": np.ones((n, 1))}, f"task {e}")
           for e, n in enumerate(steps)]
    root = (lr.write_v3 if version == "v3.0" else lr.write_v21)(tmp_path / f"video-{version}", schema, eps)
    info = json.loads((root / "meta" / "info.json").read_text())
    w, h = size
    for cam in cameras:
        key = f"observation.images.{cam}"
        info["features"][key] = {"dtype": "video", "shape": [h, w, 3], "names": ["height", "width", "channels"],
                                 "info": {"video.height": h, "video.width": w, "video.codec": "mp4v", "video.fps": 15}}

        def writer(path):
            path.parent.mkdir(parents=True, exist_ok=True)
            return cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 15, (w, h))

        if version == "v3.0":
            out = writer(root / "videos" / key / "chunk-000" / "file-000.mp4")
            for e, n in enumerate(steps):
                for i in range(n):
                    out.write(np.full((h, w, 3), 20 * e + i, np.uint8))
            out.release()
        else:
            for e, n in enumerate(steps):
                out = writer(root / "videos" / "chunk-000" / key / f"episode_{e:06d}.mp4")
                for i in range(n):
                    out.write(np.full((h, w, 3), 20 * e + i, np.uint8))
                out.release()
    if version == "v3.0":
        info["video_path"] = "videos/{video_key}/chunk-{chunk_index:03d}/file-{file_index:03d}.mp4"
        f = root / "meta" / "episodes" / "chunk-000" / "file-000.parquet"
        t = pq.read_table(f)
        starts = np.cumsum([0, *steps[:-1]]) / 15
        for cam in cameras:
            p = f"videos/observation.images.{cam}"
            t = t.append_column(f"{p}/chunk_index", pa.array([0] * len(steps), pa.int64()))
            t = t.append_column(f"{p}/file_index", pa.array([0] * len(steps), pa.int64()))
            t = t.append_column(f"{p}/from_timestamp", pa.array(starts.tolist(), pa.float64()))
            t = t.append_column(f"{p}/to_timestamp", pa.array((starts + np.array(steps) / 15).tolist(), pa.float64()))
        pq.write_table(t, f)
    else:
        info["video_path"] = "videos/chunk-{episode_chunk:03d}/{video_key}/episode_{episode_index:06d}.mp4"
    (root / "meta" / "info.json").write_text(json.dumps(info))
    return root


@pytest.mark.parametrize("version", ["v3.0", "v2.1"])
def test_video_cameras_are_read_from_their_first_real_frame(tmp_path, version):
    from PIL import Image

    root = _video_dataset(tmp_path, version)
    ds = rd.read(root)
    cam = ds.cameras[0]
    assert ds.problems == [] and (cam.name, cam.width, cam.height, cam.encoding) == ("front", 64, 36, "video")
    assert Image.open(__import__("io").BytesIO(cam.sample)).size == (64, 36)       # a decoded frame, not a blank


def test_a_video_whose_size_differs_from_its_metadata_is_a_problem(tmp_path):
    root = _video_dataset(tmp_path, "v3.0")
    info = json.loads((root / "meta" / "info.json").read_text())
    info["features"]["observation.images.front"]["shape"] = [180, 320, 3]
    (root / "meta" / "info.json").write_text(json.dumps(info))
    ds = rd.read(root)
    assert ds.problems == ["features.observation.images.front: meta/info.json says 320x180, its video is 64x36"]
    assert (ds.cameras[0].width, ds.cameras[0].height) == (64, 36)
    (root / "videos" / "observation.images.front" / "chunk-000" / "file-000.mp4").unlink()
    assert "is missing" in rd.read(root).problems[-1]


@pytest.mark.parametrize("version", ["v3.0", "v2.1"])
def test_video_frames_convert_to_mcap_per_episode(tmp_path, version):
    import cv2
    import numpy as np

    root = _video_dataset(tmp_path, version)
    r = cv.convert(root, tmp_path / "bag", "mcap")
    assert r.ok and (r.episodes, r.frames) == (2, 10)
    from mcap.reader import make_reader
    from mcap_ros2.decoder import DecoderFactory

    with (tmp_path / "bag" / "episode_000001.mcap").open("rb") as f:
        msgs = [m for _, ch, _, m in make_reader(f, decoder_factories=[DecoderFactory()]).iter_decoded_messages()
                if ch.topic == "/observation/images/front/compressed"]
    grey = [int(cv2.imdecode(np.frombuffer(bytes(m.data), np.uint8), cv2.IMREAD_GRAYSCALE).mean()) for m in msgs]
    assert len(msgs) == 4 and msgs[0].format == "jpeg"
    assert all(abs(g - want) <= 3 for g, want in zip(grey, [20, 21, 22, 23], strict=True))   # episode 1, in order


def test_a_failed_conversion_leaves_no_destination(tmp_path):
    root = _video_dataset(tmp_path, "v2.1")
    (root / "videos" / "chunk-000" / "observation.images.front" / "episode_000001.mp4").unlink()
    with pytest.raises(rd.Unsupported, match=r"episode_000001\.mp4 is missing"):
        cv.convert(root, tmp_path / "bag", "mcap")
    assert not (tmp_path / "bag").exists()


def _groot_style(tmp_path):
    """A GR00T-format LeRobot v2.1 dataset like Isaac-GR00T's droid_sample: one 17-value state and action sliced
    into DROID's groups by meta/modality.json, cameras named exterior_1_left / wrist_left, LeRobot's statistics and
    totals left out, and one episode without an instruction."""
    import numpy as np
    from tt_robotics_sim.datasets import lerobot as lr

    schema = lr.Schema(fps=15, robot_type="droid", names={"observation.state": [f"s{i}" for i in range(17)],
                                                          "action": [f"a{i}" for i in range(17)]},
                       images={"observation.images.exterior_1_left": (72, 128),
                               "observation.images.wrist_left": (72, 128)})
    png = make_png(128, 72)
    eps = [lr.Episode({"observation.state": np.zeros((5, 17)), "action": np.zeros((5, 17))}, task,
                      images={"observation.images.exterior_1_left": [png] * 5,
                              "observation.images.wrist_left": [png] * 5})
           for task in ("", "put the block in the bowl")]
    root = lr.write_v21(tmp_path / "groot", schema, eps)
    groups = {"eef_9d": [0, 9], "gripper_position": [9, 10], "joint_position": [10, 17]}
    (root / "meta" / "modality.json").write_text(json.dumps({
        "state": {g: {"start": a, "end": b} for g, (a, b) in groups.items()},
        "action": {g: {"start": a, "end": b} for g, (a, b) in groups.items()},
        "video": {c: {"original_key": f"observation.images.{c}"} for c in ("exterior_1_left", "wrist_left")},
        "annotation": {"language.language_instruction": {"original_key": "task_index"}}}))
    (root / "meta" / "episodes_stats.jsonl").unlink()
    info = json.loads((root / "meta" / "info.json").read_text())
    del info["total_tasks"]
    (root / "meta" / "info.json").write_text(json.dumps(info))
    return root


def make_png(w: int, h: int) -> bytes:
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (w, h), (90, 90, 90)).save(buf, format="PNG")
    return buf.getvalue()


def test_a_groot_format_dataset_fits_once_its_cameras_are_paired(tmp_path):
    root = _groot_style(tmp_path)
    ds = rd.read(root)
    assert ds.problems == [] and ds.layout == "meta/modality.json"
    assert any("episodes_stats" in b for b in ds.bookkeeping) and any("total_tasks" in b for b in ds.bookkeeping)
    r = _check(root)
    assert _problems(r) == {("images.exterior_image_1_left", "missing camera"),
                            ("images.wrist_image_left", "missing camera")}
    assert r.suggest == ["images.exterior_image_1_left=observation.images.exterior_1_left",
                         "images.wrist_image_left=observation.images.wrist_left"]
    pairs = r.suggest
    r = _check(root, maps=pairs)
    assert r.ok, r.errors
    assert any("1 of 2 task strings are empty" in n for n in r.notes)            # a note, not a misfit
    assert any("LeRobot's own loader would also want more in" in n for n in r.notes)
    res = runner.invoke(app, ["dataset", "validate", str(root), "--spec", str(N17), "--json"])
    out = json.loads(res.stdout)
    assert res.exit_code == 1 and out["suggest"] == pairs
    assert any("Pair the fields named differently" in a["label"] and "--map" in a["label"]
               for a in out["error"]["actions"])


def test_no_instruction_at_all_is_still_a_misfit(tmp_path):
    root = _groot_style(tmp_path)
    for f in ("tasks.jsonl", "episodes.jsonl"):
        p = root / "meta" / f
        p.write_text(p.read_text().replace("put the block in the bowl", ""))
    r = _check(root, maps=["images.exterior_image_1_left=observation.images.exterior_1_left",
                           "images.wrist_image_left=observation.images.wrist_left"])
    assert ("instruction", "missing instruction") in _problems(r)


def test_suggestions_need_a_close_name_and_for_a_vector_the_same_width(tmp_path):
    root = shutil.copytree(DS / "lerobot-v3-xvla", tmp_path / "ds")      # state (8), action (20), image/image2/image3
    r = _check(root, POL / "GR00T-N1.6-3B-p150")                          # waist (3) is no match for state (8)
    assert not any(p.startswith("state.") or p.startswith("actions.") for p in r.suggest), r.suggest


def test_an_empty_instruction_in_a_bag_is_kept_and_no_task_topic_is_refused(tmp_path):
    root = _groot_style(tmp_path)                                         # episode 0 has the empty task ""
    cv.convert(root, tmp_path / "bag", "mcap")
    r = cv.convert(tmp_path / "bag", tmp_path / "back", "lerobot-v21")   # "" is an instruction left empty, not none
    assert r.ok and rd.read(tmp_path / "back").tasks == ["", "put the block in the bowl"]
    with pytest.raises(cv.ConvertError, match="no task topic"):
        cv.convert(DS / "ros2-mismatch.mcap", tmp_path / "x", "lerobot")
