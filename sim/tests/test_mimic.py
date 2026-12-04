# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Demonstrations generated from the expert's own motion (tt_robotics_sim.mimic), from a synthetic processed skill."""

import json

import numpy as np
import pytest

from tt_robotics_sim import mimic, task
from tt_robotics_sim.dataset import build
from tt_robotics_sim.randomize import variation

FPS = 10
CYCLE = 4.0          # s per grasp-carry-release cycle


def _hand(at, aperture):
    """A right hand, palm down, fingers along +x, wrist at `at`, thumb tip `aperture` from the index tip."""
    lm = np.zeros((21, 3))
    for j, z in zip((5, 9, 13, 17), (-0.03, -0.01, 0.01, 0.03)):
        lm[j:j + 4] = [[0.09 + 0.025 * k, 0, z] for k in range(4)]
    lm[1:4] = [[0.02, 0, -0.03], [0.04, 0, -0.05], [0.05, 0, -0.06]]
    lm[4] = lm[8] + [0.0, 0.0, -aperture]
    return (lm + np.asarray(at)).tolist()


def _wrist(tc: float, k: int) -> tuple[np.ndarray, float]:
    """Cycle k at time tc: reach, close, carry over an arc, release (twin frame: metres, y up)."""
    rest, grasp, release = np.array([0.0, 0.15, -0.3]), np.array([-0.2 + 0.05 * k, 0.0, -0.35]), np.array([0.2, 0.02, -0.4])
    if tc < 1.5:
        return rest + (grasp - rest) * tc / 1.5, 0.06
    if tc < 1.8:
        return grasp, 0.015
    if tc < 3.4:
        a = (tc - 1.8) / 1.6
        return grasp + (release - grasp) * a + [0, 0.12 * np.sin(np.pi * a), 0], 0.015
    return release + (rest - release) * (tc - 3.4) / 0.6, 0.06


@pytest.fixture(scope="module")
def skill():
    frames, steps = [], []
    for k in range(3):
        for i in range(int(CYCLE * FPS)):
            w, ap = _wrist(i / FPS, k)
            frames.append({"t": round(k * CYCLE + i / FPS, 2), "body": None, "gaze": None, "objects": [],
                           "hands": {"left": None, "right": _hand(w, ap)}})
        steps.append({"index": k + 1, "title": "Put the part in the bin", "t_start": k * CYCLE + 1.5,
                      "t_end": k * CYCLE + 3.5})
    twin = {"fps": FPS, "frames": frames, "camera": {"position": [0.0, 0.4, 1.0]}}
    return {"id": "sk_mimic", "title": "Put the part in the bin", "steps": steps}, None, twin


@pytest.fixture(scope="module")
def program(sort2):
    return sort2[:2]                      # pick one part, place it in a bin


@pytest.fixture(scope="module")
def source(skill, program):
    return mimic.source_from_skill(*skill, program)


def test_the_source_has_one_cycle_per_step_cut_at_the_grasp_and_release(source):
    assert source["side"] == "right" and source["tasks"] == 1 and len(source["cycles"]) == 3
    assert 0.015 < source["aperture_threshold_m"] < 0.06
    for k, c in enumerate(source["cycles"]):
        _, g, r = c["t"]
        assert c["task"] == 0 and c["step"] == k + 1
        assert abs(g - (k * CYCLE + 1.5)) <= 0.3 and abs(r - (k * CYCLE + 3.4)) <= 0.4, c["t"]
        assert len(c["reach"]) >= 3 and len(c["carry"]) >= 3
        assert c["reach"][-1] == c["carry"][0]                    # cut at the grasp
        carry = np.asarray(c["carry"])
        assert carry[:, 2].max() > carry[0, 2] + 0.03             # the arc survives retargeting


def test_steps_that_do_not_match_the_program_are_refused(skill, sort2):
    sk, tracks, twin = skill
    with pytest.raises(mimic.NoSource, match="3 steps do not line up with its 2 pick-and-place tasks"):
        mimic.source_from_skill(sk, tracks, twin, sort2)
    with pytest.raises(mimic.NoSource, match="no steps"):
        mimic.source_from_skill({**sk, "steps": []}, tracks, twin, sort2[:2])


def test_warp_keeps_the_shape_and_moves_the_ends():
    seg = np.array([[0.0, 0.0, 0.1], [0.1, 0.0, 0.2], [0.2, 0.0, 0.1]])
    out = mimic.warp(seg, [0.5, 0.0, 0.3], [0.6, 0.1, 0.05])
    assert np.allclose(out[0], [0.5, 0.0, 0.3]) and np.allclose(out[-1], [0.6, 0.1, 0.05])
    assert out[1, 2] > (out[0, 2] + out[-1, 2]) / 2               # the bump is still there
    low = mimic.warp(seg, [0.5, 0.0, 0.0], [0.6, 0.1, 0.0], floor=lambda p: np.full(len(p), 0.04))
    assert low[:, 2].min() == pytest.approx(0.04)


def test_the_reach_ends_straight_down_from_above_the_part():
    path = np.array([[0.3, 0.2, 0.2], [0.4, 0.05, 0.1], [0.43, 0.01, 0.03], [0.45, 0.0, 0.02]])
    out = mimic.pregrasp(path, [0.45, 0.0, 0.02], top=0.04)
    assert np.allclose(out[-1], [0.45, 0.0, 0.02]) and np.allclose(out[-2][:2], [0.45, 0.0])
    assert out[-2][2] >= 0.04 + mimic.CLEARANCE and len(out) == 4    # the two points within 4 cm are dropped


def test_generated_episodes_succeed_and_follow_the_expert(source, program):
    spec = task.v1_spec(program)
    eps = [mimic.generate_episode(spec["program"], s, source, variation(spec, "train", s))
           for s in range(1_000_000, 1_000_010)]
    assert sum(e["success"] for e in eps) >= 8, [e["success"] for e in eps]
    assert {c for e in eps for c in e["cycles"]} == {0, 1, 2}     # every source cycle gets used
    e = eps[0]
    assert len(e["obs"]) == len(e["tgt_pos"]) == len(e["q_cmd"]) and e["sigma"] == 0.0
    assert set(np.unique(e["grip"])) == {0.0, 1.0}


@pytest.mark.parametrize("source_kind", ["human", "mix"])
def test_a_human_dataset_builds_validates_and_says_where_it_came_from(tmp_path, source, program, source_kind):
    spec = task.v1_spec(program, "sk_mimic")
    m = build(spec, tmp_path / "ds", episodes=6, workers=2, source=source_kind, human=source)
    assert m["source"] == source_kind and m["lerobot_validated"] and m["kept"] >= 4
    assert m["dart"] == (source_kind == "mix")                   # DART noise is only ever the scripted half's
    assert set(m["by_source"]) == ({"human"} if source_kind == "human" else {"human", "scripted"})
    assert m["human"]["skill_id"] == "sk_mimic" and len(m["human"]["by_cycle"]) == 3
    assert json.loads((tmp_path / "ds" / "human_source.json").read_text())["cycles"] == source["cycles"]
    meta = json.loads((tmp_path / "ds" / "meta.json").read_text())
    kinds = [e["source"] for e in meta["episodes"]]
    assert kinds == (["human"] * 6 if source_kind == "human" else ["scripted", "human"] * 3)
    info = json.loads((tmp_path / "ds" / "lerobot" / "meta" / "info.json").read_text())
    assert "expert's own recorded motion" in info["tt_robotics"]["source"]


def test_a_human_dataset_needs_the_demonstrations(tmp_path, program):
    with pytest.raises(ValueError, match="needs the expert's demonstrations"):
        build(task.v1_spec(program), tmp_path / "ds", episodes=2, source="human")
