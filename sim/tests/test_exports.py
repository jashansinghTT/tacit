# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import json

import pytest

from tt_robotics_sim import task
from tt_robotics_sim.control import Unsupported
from tt_robotics_sim.dataset import build
from tt_robotics_sim.exports import export
from tt_robotics_sim.train import TrainConfig, train


@pytest.fixture(scope="module")
def made(tmp_path_factory, sort2):
    root = tmp_path_factory.mktemp("exports")
    build(task.v1_spec(sort2), root / "ds", episodes=3, workers=1, dart=False)  # DECISIONS 36: privileged, nominal, no DART: a few episodes never depend on luck
    train(root / "ds", root / "run", TrainConfig(steps=10, seeds=(0,), batch=64, warmup=2, val_every=5, log_every=5,
                                                 threads=1, sim_val_every=0))
    return root


@pytest.mark.parametrize("fmt", ["lerobot", "lerobot-v21", "npz", "mcap"])
def test_dataset_formats_validate(made, tmp_path, fmt):
    if fmt == "mcap":
        pytest.importorskip("mcap_ros2")
    res = export(made / "ds", fmt, tmp_path / fmt)
    assert res["validation"]["ok"], res["validation"]
    assert res["files"] and res["format"] == fmt
    if fmt == "mcap":
        assert res["validation"]["detail"]["files_read_back"] == len(res["files"])
        assert {t["topic"] for t in res["topics"]} >= {"/joint_states", "/tf"}


def test_onnx_from_a_run(made, tmp_path):
    pytest.importorskip("onnxruntime")
    res = export(made / "run", "onnx", tmp_path / "onnx")
    assert res["validation"]["ok"] and res["validation"]["detail"]["max_abs_err"] <= 1e-4
    side = json.loads((tmp_path / "onnx" / "policy.onnx.json").read_text())
    assert side["observation"]["mode"] == "privileged"           # the policy says what it was trained on


def test_wrong_source_kind_and_gr00t(made, tmp_path):
    with pytest.raises(ValueError, match="training run"):
        export(made / "ds", "onnx", tmp_path / "x")
    with pytest.raises(ValueError, match="dataset"):
        export(made / "run", "mcap", tmp_path / "y")
    with pytest.raises(Unsupported):
        export(made / "ds", "gr00t", tmp_path / "z")
