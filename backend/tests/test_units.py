# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Pure-logic tests: JSON extraction, step segmentation, practice alignment and hints, verification math."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from tt_robotics.learn.practice import hint, subsequence_dtw
from tt_robotics.models.llm import extract_json
from tt_robotics.perception.timeline import LiveSegmenter, carried_intervals, segment_steps
from tt_robotics.pipeline import geometry


def test_extract_json_tolerates_fences_and_prose():
    assert extract_json('Sure!\n```json\n{"a": [1, 2]}\n```\nDone') == {"a": [1, 2]}
    assert extract_json('Here: {"t": "a } inside", "n": {"x": 1}} trailing') == {"t": "a } inside", "n": {"x": 1}}
    with pytest.raises(ValueError):
        extract_json("no json here")


def _hand(side, x, y, closed=False):
    # 21 landmarks around (x, y): wrist at the bottom, fingertips spread (open) or tucked (closed).
    lm = [[x, y + 40]]
    reach = 20 if closed else 70
    for k in range(20):
        finger = k // 4
        lm.append([x - 30 + finger * 15, y + 40 - (k % 4 + 1) * reach / 4])
    lm[9] = [x, y]  # middle MCP sets the palm size
    return {"side": side, "score": 0.95, "bbox": [x - 60, y - 60, x + 60, y + 80], "lm2d": lm, "world": [[0, 0, 0]] * 21}


def _frames_cup_left_to_right(n=60):
    frames = []
    for i in range(n):
        t = i / 10
        if i < 15:
            cup_x, hand_x = 300, 700
        elif i < 45:  # carried from x=300 to x=900
            cup_x = 300 + (i - 15) * 20
            hand_x = cup_x
        else:
            cup_x, hand_x = 900, 700
        frames.append({"t": t, "size": [1280, 720],
                       "hands": [_hand("right", hand_x, 420, closed=15 <= i < 45)],
                       "objects": [{"label": "cup", "score": 0.9, "box": [cup_x - 40, 380, cup_x + 40, 460]},
                                   {"label": "bowl", "score": 0.9, "box": [860, 400, 1000, 480]}],
                       "gaze": {"x": cup_x, "y": 420, "target": "cup"}})
    return frames


def test_carried_object_becomes_a_step():
    frames = _frames_cup_left_to_right()
    carried = carried_intervals(frames)
    assert carried and carried[0]["label"] == "cup"
    assert carried[0]["target"] == "bowl"
    steps = segment_steps(frames)
    assert len(steps) >= 1
    assert any("cup" in s["objects"] for s in steps)


def test_segment_steps_falls_back_to_thirds_without_signal():
    frames = [{"t": i / 10, "size": [1280, 720], "hands": [], "objects": []} for i in range(60)]
    steps = segment_steps(frames)
    assert len(steps) == 3
    assert steps[0]["t_start"] == 0.0


def test_live_segmenter_emits_grasp_release_and_step():
    seg = LiveSegmenter()
    events = []
    for f in _frames_cup_left_to_right(80):
        events += seg.update(f)
    kinds = [e.get("kind") for e in events if e["type"] == "event"]
    assert "grasp" in kinds and "release" in kinds
    assert any(e["type"] == "step" for e in events)


def test_subsequence_dtw_finds_the_matching_phase():
    ref = np.stack([np.array([i / 10, 0, 1, 0.5], dtype=np.float32) for i in range(20)])
    cost, j = subsequence_dtw(ref, ref[5:12])
    assert cost < 1e-5 and j == 11
    far, _ = subsequence_dtw(ref, ref[5:12] + 3)
    assert far > 1.0


def test_hints_speak_in_the_trainees_frame():
    expert = {"side": "right", "x": 0.0, "y": 0.5, "closure": 1.2, "pinch": 0.3, "object": "cup"}
    step = {"hand": "right", "tips": []}
    assert hint({**expert, "side": "left"}, expert, step) == "Use your right hand for this step."
    assert "your right" in hint({**expert, "x": 0.8}, expert, step)   # image +x is the trainee's own left
    assert "your left" in hint({**expert, "x": -0.8}, expert, step)
    assert hint({**expert, "closure": 1.9}, expert, step).startswith("Close your grip")


def _fake_vggt(S=4, drift=0.0, noise=0.0, seed=0):
    rng = np.random.default_rng(seed)
    pp = {"orig_w": 1280, "orig_h": 720, "resized_w": 518, "resized_h": 291, "scale_x": 518 / 1280, "scale_y": 291 / 720,
          "pad_left": 0, "pad_top": 113}
    f = 500.0
    K = np.array([[f, 0, 259], [0, f, 259], [0, 0, 1]], dtype=np.float32)
    v, u = np.mgrid[0:518, 0:518].astype(np.float32)
    depth0 = 2.0 + 0.5 * (v / 518)
    pts = np.stack([(u - 259) * depth0 / f, (v - 259) * depth0 / f, depth0], axis=-1)
    depth, wp, ext = [], [], []
    for i in range(S):
        t = np.array([drift * i, 0, 0], dtype=np.float32)
        ext.append(np.concatenate([np.eye(3, dtype=np.float32), t[:, None]], axis=1))
        Pc = pts + t
        d = Pc[..., 2] * (1 + noise * rng.standard_normal(Pc[..., 2].shape) * (i > 0))
        depth.append(d)
        wp.append(pts)
    return {"depth": np.stack(depth).astype(np.float32), "depth_conf": np.ones((S, 518, 518), np.float32),
            "world_points": np.stack(wp).astype(np.float32), "world_points_conf": np.ones((S, 518, 518), np.float32),
            "extrinsic": np.stack(ext), "intrinsic": np.stack([K] * S), "preprocess": {"per_view": [pp] * S}}


def test_consistency_separates_rigid_from_drifting_scenes():
    times = [1.0, 2.0, 3.0, 4.0]
    real = geometry.consistency(_fake_vggt(), [], times)
    fake = geometry.consistency(_fake_vggt(noise=0.25, seed=3), [], times)
    assert real["score"] > 0.9 and geometry.verdict(real["score"]) == "verified"
    assert fake["score"] < real["score"] and geometry.verdict(fake["score"]) == "suspect"
    json.dumps(real)


def test_reflex_curls_open_vs_fist_and_movement_file():
    from tt_robotics import reflex
    # A straight hand: every finger's points on a line from the wrist.
    straight = [[0.0, 0.0, 0.0]]
    for k in range(5):
        d = np.array([0.3 * (k - 2), 1.0, 0.0]) / np.linalg.norm([0.3 * (k - 2), 1.0, 0.0])
        for j in range(1, 5):
            straight.append((0.03 * j * d).tolist())
    c_open = reflex.curls(straight)
    assert max(c_open) == 0.0
    # Curl every finger: each bone turns 75 degrees from the last one.
    bent = [[0.0, 0.0, 0.0]]
    for k in range(5):
        p, ang = np.zeros(3), 0.0
        for j in range(1, 5):
            p = p + 0.03 * np.array([0.0, np.cos(ang), -np.sin(ang)])
            bent.append((p + [0.02 * (k - 2), 0, 0]).tolist())
            ang += np.deg2rad(75)
    c_fist = reflex.curls(bent)
    assert all(v > 0.5 for v in c_fist[1:])
    track = {"frames": [[0.0, *c_open], [0.5, *c_fist], [1.0, *c_fist], [1.5, *c_open]], "hand": "right"}
    steps = reflex.movement_steps(track)
    assert steps[-1]["pose"] == [0.15] * 5 and all(max(s["pose"]) <= reflex.GUIDE_MAX for s in steps)
    src = reflex.movement_file("Sort the cup", "test", steps)
    ns: dict = {}
    exec(compile(src, "movement.py", "exec"), ns)  # the generated module must be valid Reflex input
    assert ns["TITLE"] == "Sort the cup" and len(ns["steps"]()) == len(steps)
    assert reflex.movement_name("sk_ab12cd", 2) == "tt_robotics_sk_ab12cd_step2"


def test_merge_groups_follows_covers_and_falls_back():
    from tt_robotics.pipeline.process import merge_groups
    obs = [{"index": i, "t_start": float(i), "t_end": i + 0.8} for i in range(1, 6)]
    written = [{"index": 1, "covers": [1, 2], "title": "A"}, {"index": 2, "covers": [3], "title": "B"},
               {"index": 3, "covers": [5], "title": "C"}]
    groups = merge_groups(written, obs)
    # A written step covering several observed steps stays one step over all of them (no copied titles or whys).
    assert [w["title"] for w, _ in groups] == ["A", "B", "C"]
    assert [[s["index"] for s in g] for _, g in groups] == [[1, 2], [3, 4], [5]]   # 4, unclaimed, joined B
    fallback = merge_groups([{"index": 1, "title": "A"}], obs)
    assert len(fallback) == 5 and fallback[0][0]["title"] == "A" and fallback[1][0] == {}


async def test_tts_gate_serves_interactive_before_batch():
    import asyncio
    from tt_robotics.models.speech import _Gate
    gate, order = _Gate(), []

    async def use(name, prio, hold=0.02):
        await gate.acquire(prio)
        order.append(name)
        await asyncio.sleep(hold)
        gate.release()

    await gate.acquire(gate.BATCH)          # a narration line holds the voice
    tasks = [asyncio.create_task(use("batch-2", gate.BATCH)), asyncio.create_task(use("batch-3", gate.BATCH))]
    await asyncio.sleep(0)
    tasks.append(asyncio.create_task(use("coach", gate.INTERACTIVE)))
    await asyncio.sleep(0)
    gate.release()
    await asyncio.gather(*tasks)
    assert order == ["coach", "batch-2", "batch-3"]
    assert gate.waiting() == {"live_sessions": 0, "listen": 0, "interactive": 0, "batch": 0, "busy": False}


def test_sentence_split_and_wav_concat():
    import io, wave
    from tt_robotics.models.speech import _concat_wavs, _sentences
    assert _sentences("Step 1. Pick up the cup. Hold it by the body so it does not slip.") == \
        ["Step 1. Pick up the cup.", "Hold it by the body so it does not slip."]
    def wav(n):
        b = io.BytesIO()
        with wave.open(b, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(b"\x01\x00" * n)
        return b.getvalue()
    out = _concat_wavs([wav(1600), wav(3200)])
    with wave.open(io.BytesIO(out)) as w:
        assert w.getnframes() == 1600 + 3200 + int(16000 * 0.12)



def test_audit_compare_marks_done_missing_and_order():
    from tt_robotics.learn.audit import compare
    skill = {"steps": [{"index": 1, "title": "cup", "t_start": 0.0, "t_end": 2.0, "objects": ["cup"], "hand": "right"},
                       {"index": 2, "title": "bowl", "t_start": 2.0, "t_end": 4.0, "objects": ["bowl"], "hand": "right"},
                       {"index": 3, "title": "spoon", "t_start": 4.0, "t_end": 6.0, "objects": ["spoon"], "hand": "right"}]}
    frames = _frames_cup_left_to_right(60)
    run_steps = [{"t_start": 0.0, "t_end": 2.0, "objects": ["cup"], "hand": "right"},
                 {"t_start": 2.0, "t_end": 4.0, "objects": ["bowl"], "hand": "right"}]
    rep = compare(skill, frames, frames, run_steps)
    statuses = [r["status"] for r in rep["steps"]]
    assert statuses[0] == "done" and statuses[1] == "done" and statuses[2] == "missing"
    assert rep["summary"]["missing"] == 1


# --------------------------------------------------------------------------------------------------------
# Perception: steps are hand-object interactions
# --------------------------------------------------------------------------------------------------------
PERCEPTION = Path(__file__).parent / "fixtures" / "perception"


def _pose(right_wrist, left_wrist, body_x=640.0):
    """An expert facing the camera: their right shoulder and wrist on the image's left (shoulder width 160 px)."""
    lm = [[body_x, 120.0, 0.9]] + [[body_x, 200.0, 0.5]] * 32
    lm[11], lm[12] = [body_x + 80, 200.0, 0.9], [body_x - 80, 200.0, 0.9]      # left, right shoulder
    lm[15], lm[16] = [*left_wrist, 0.9], [*right_wrist, 0.9]                    # left, right wrist
    lm[23], lm[24] = [body_x + 60, 420.0, 0.9], [body_x - 60, 420.0, 0.9]
    return {"lm2d": lm, "world": [[0, 0, 0]] * 33}


def _frames_insert_three_times():
    """The right hand goes from the chest to the opening of a tall vase on the expert's right three times (2 s each,
    3 s apart); the left hand rests on a bottle all along. MediaPipe's label calls the right hand 'left'."""
    frames = []
    vase = {"label": "vase", "score": 0.95, "box": [200, 400, 300, 700]}
    bottle = {"label": "bottle", "score": 0.9, "box": [740, 420, 800, 560]}
    for i in range(160):
        t = i / 10
        phase = t % 5.0
        at_vase = 0.5 <= t < 15 and 1.0 <= phase < 3.0
        rx, ry = (250, 300) if at_vase else (600, 450)
        right = _hand("left", rx, ry)             # mislabelled on purpose
        left = _hand("right", 770, 450)
        frames.append({"t": t, "size": [1280, 720], "hands": [right, left],
                       "pose": _pose((rx, ry + 40), (770, 490)), "objects": [vase, bottle], "gaze": None})
    return frames


def test_fix_sides_follows_the_pose_wrists():
    from tt_robotics.perception.interactions import fix_sides
    f = _frames_insert_three_times()[15]
    fixed = fix_sides(f)
    assert [h["side"] for h in fixed["hands"]] == ["right", "left"]
    assert [h["side"] for h in f["hands"]] == ["left", "right"]           # the input frame is not changed


def test_repeated_insertions_are_one_step_each():
    steps = segment_steps(_frames_insert_three_times())
    assert len(steps) == 3
    for k, s in enumerate(steps, 1):
        assert s["action"] == "insert" and s["hand"] == "right"
        assert (s["object"], s["to"]) == (None, "vase") and (s["repeat"], s["repeats"]) == (k, 3)   # DECISIONS 35
        assert s["draft"].startswith("Push the item held in the right hand into the vase")
    assert all(a["t_end"] < b["t_start"] for a, b in zip(steps, steps[1:]))   # never overlapping
    assert abs(steps[0]["t_start"] - 1.0) <= 0.3 and abs(steps[0]["t_end"] - 2.9) <= 0.3


def test_an_insert_never_names_the_container_as_what_went_in():
    """DECISIONS 35 (the real jars run wrote "Insert Jar into Jar"): `to` is the container; `object` is another track
    seen in that hand, else None; two instances of one label are told apart."""
    from types import SimpleNamespace

    from tt_robotics.perception.timeline import Episode, _insert_parts
    def track(tid, label, box):
        return SimpleNamespace(id=tid, label=label, rest_box=lambda: box)

    jar, jar2, flower = track(1, "cup", [100, 500, 170, 590]), track(2, "cup", [300, 500, 370, 590]), track(3, "item", [120, 380, 150, 500])
    jar_again = track(4, "cup", [110, 498, 178, 592])   # the same jar, tracked a second time (IoU 0.8)

    def ep(track, side, secs):
        return Episode(side, track, 0, 10, 0.0, secs, 10)

    weight = lambda e: e.t1 - e.t0  # noqa: E731
    names = {1: "cup in front of you", 2: "cup on your left", 3: "item"}
    # the same track only: nothing else seen in the hand
    assert _insert_parts(jar, [ep(jar, "right", 2.0)], "right", names, weight) == (None, "cup in front of you")
    # the held item seen in that hand; one in the other hand does not count
    assert _insert_parts(jar, [ep(jar, "right", 2.0), ep(flower, "right", 0.7)], "right", names, weight) == ("item", "cup in front of you")
    assert _insert_parts(jar, [ep(jar, "right", 2.0), ep(flower, "left", 0.7)], "right", names, weight) == (None, "cup in front of you")
    # another instance of the same label: an insert, named apart (by position, or "other" when the names match)
    assert _insert_parts(jar, [ep(jar, "right", 2.0), ep(jar2, "right", 0.8)], "right", names, weight) == ("cup on your left", "cup in front of you")
    same = {1: "cup", 2: "cup"}
    assert _insert_parts(jar, [ep(jar, "both", 2.0), ep(jar2, "left", 0.8)], "both", same, weight) == ("cup", "other cup")
    # a second track of the container itself is not what went in
    names[4] = "cup in front of you"
    assert _insert_parts(jar, [ep(jar, "right", 2.0), ep(jar_again, "right", 0.8)], "right", names, weight) == (None, "cup in front of you")


def test_live_segmenter_closes_the_same_steps():
    seg = LiveSegmenter()
    events = [e for f in _frames_insert_three_times() for e in seg.update(f)]
    steps = [e["step"] for e in events if e["type"] == "step"]
    grasps = [e for e in events if e.get("kind") == "grasp"]
    assert len(steps) == 3 and len(grasps) == 3
    assert all(s["action"] == "insert" and s["hand"] == "right" and s["objects"][0] == "vase" for s in steps)
    assert all(g["hand"] == "right" for g in grasps)        # the resting left hand never opens a step


def test_the_object_that_moves_is_the_step_object():
    """In clutter the hand touches three cups; the one it lifts is the step's object."""
    frames = []
    for i in range(80):
        t = i / 10
        lifting = 20 <= i < 50
        y = 430 - (min(i, 35) - 20) * 10 if lifting else 460      # the middle cup goes up 150 px and back down
        cups = [{"label": "cup", "score": 0.9, "box": [x - 30, 430, x + 30, 490]} for x in (560, 720)]
        cups.append({"label": "cup", "score": 0.9, "box": [610, y - 30, 670, y + 30]})
        hx, hy = (640, y) if 15 <= i < 55 else (900, 300)
        frames.append({"t": t, "size": [1280, 720], "hands": [_hand("right", hx, hy - 40)],
                       "pose": _pose((900, 300), (hx, hy)), "objects": cups, "gaze": None})
    from tt_robotics.perception.timeline import interaction_steps
    steps = interaction_steps(frames)
    assert len(steps) >= 1
    s = max(steps, key=lambda s: s["i_end"] - s["i_start"])
    assert s["object"] == "cup in front of you" and s["hand"] == "left"
    assert s["kind"] in ("lift_return", "pick", "lift")


def test_tracker_keeps_an_object_that_is_carried_and_put_back():
    from tt_robotics.perception.interactions import ObjectTracker
    tr = ObjectTracker(scale=160)
    ids = []
    for i in range(40):
        t = i / 10
        if i < 10 or i >= 30:                     # on the bench, then put back 20 px off
            box = [400 + (20 if i >= 30 else 0), 400, 460 + (20 if i >= 30 else 0), 460]
        elif 12 <= i < 28 and i % 4 == 0:         # carried up through the air, seen only now and then
            box = [400, 400 - (i - 10) * 15, 460, 460 - (i - 10) * 15]
        else:
            ids.append(None)
            tr.update(i, t, [], [])
            continue
        hand = np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2])
        present = tr.update(i, t, [{"label": "cup", "score": 0.9, "box": box}], [hand])
        ids.append(next(trk.id for trk, _ in present if trk.boxes.get(i)))
    seen = {x for x in ids if x is not None}
    assert seen == {0}, ids


def test_walking_contacts_do_not_make_steps():
    from tt_robotics.perception.interactions import body_scale
    from tt_robotics.perception.timeline import walking
    frames = [{"t": i / 10, "size": [1280, 720], "hands": [], "objects": [],
               "pose": _pose((0, 0), (0, 0), body_x=300 + 12 * i)} for i in range(30)]   # 120 px/s = 0.75 widths/s
    assert walking(frames, body_scale(frames)).mean() > 0.8
    still = [{**f, "pose": _pose((0, 0), (0, 0))} for f in frames]
    assert not walking(still, body_scale(still)).any()


def _eval_module():
    import importlib.util
    path = Path(__file__).resolve().parents[1] / "tools" / "eval_steps.py"
    spec = importlib.util.spec_from_file_location("eval_steps", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_eval_matches_steps_one_to_one_by_time_overlap():
    ev = _eval_module()
    gt = [{"t": [0, 4], "hand": "right", "objects": ["black vase"]}, {"t": [10, 14], "hand": "both", "objects": ["stems"]}]
    det = [{"t_start": 1, "t_end": 5, "hand": "right", "objects": ["vase"], "draft": ""},
           {"t_start": 1.5, "t_end": 4.5, "hand": "left", "objects": [], "draft": ""},
           {"t_start": 20, "t_end": 22, "hand": "left", "objects": [], "draft": ""}]
    r = ev.score(det, gt)
    assert (r["matched"], r["precision"], r["recall"]) == (1, 0.333, 0.5)
    assert r["hand_agree"] == 1.0 and r["objects_agree"] == 1.0


@pytest.mark.parametrize("clip", ["vase", "jars"])
def test_sample_clips_meet_the_step_quality_bar(clip):
    """The merge gate of the perception card, on the real tracks of the two sample clips (compact copies)."""
    import gzip
    ev = _eval_module()
    with gzip.open(PERCEPTION / f"{clip}.tracks.json.gz", "rt") as fh:
        frames = json.load(fh)["frames"]
    gt = json.loads((PERCEPTION / "ground_truth.json").read_text())[f"smp_{clip}"]["steps"]
    r = ev.score(segment_steps(frames), gt)
    assert r["precision"] >= 0.7 and r["recall"] >= 0.7, r
    if clip == "vase":
        assert r["hand_agree"] == 1.0                  # the insertions are the expert's right hand


def test_writer_gets_the_action_target_and_repeat():
    from tt_robotics.pipeline.writer import _timeline_summary
    steps = segment_steps(_frames_insert_three_times())
    tl = _timeline_summary({"source": {"duration": 16.0}, "qa": [], "title_hint": "Stems in a vase"}, steps, ["vase"])
    s = tl["steps"][1]
    assert s["action"] == "insert" and s["target"] == "vase" and s["repeat"] == "2 of 3" and s["hand"] == "right"
    assert tl["task_goal"] == "Stems in a vase"


def test_the_task_goal_is_the_users_title_unless_it_is_a_placeholder():
    from tt_robotics.pipeline.writer import task_goal
    assert task_goal({"title": "QA inspection of welds", "title_locked": True}) == "QA inspection of welds"   # a real word in a plant
    assert task_goal({"title": "Hand Positioning", "title_hint": "Arranging dried stems in a vase"}) == "Arranging dried stems in a vase"
    assert task_goal({"title_hint": "New skill"}) is None and task_goal({"title_hint": "IMG_2041.mp4"}) is None and task_goal({}) is None


def test_repeated_steps_that_copied_one_why_become_one_step():
    from tt_robotics.pipeline.process import merge_groups, merge_repeats
    obs = [{"index": i, "t_start": float(i), "t_end": i + 0.8, "action": "insert", "object": "item", "to": "vase"} for i in range(1, 6)]
    obs.append({"index": 6, "t_start": 6.0, "t_end": 6.8, "action": "pick", "object": "vase", "to": None})
    why = "Ensures the flower is placed inside the vase."
    written = [{"index": i, "covers": [i], "title": f"Insert {o} Flower", "instruction": "Push the flower into the vase.", "why": why}
               for i, o in enumerate(["First", "Second", "Third", "Fourth", "Fifth"], 1)]
    written.append({"index": 6, "covers": [6], "title": "Lift the vase", "why": why})   # same why, other action: kept apart
    out = merge_repeats(merge_groups(written, obs))
    assert [(w["title"], [s["index"] for s in g]) for w, g in out] == [("Insert Flower (5×)", [1, 2, 3, 4, 5]), ("Lift the vase", [6])]
    assert out[0][0]["instruction"] == "Push the flower into the vase. Repeat for each of the 5."
    good = merge_repeats(merge_groups([{"index": 1, "covers": [1, 2, 3, 4, 5], "title": "Insert each stem into the vase", "why": why}],
                                      obs[:5]))
    assert good[0][0]["title"] == "Insert each stem into the vase"   # the writer's own merge keeps its title


async def test_shared_whys_are_rewritten_once_and_kept_only_if_distinct(monkeypatch):
    from tt_robotics.models import llm
    from tt_robotics.pipeline import writer
    st = {"title": "Check candle jars", "steps": [{"index": 1, "title": "Lift jar", "why": "Keep it safe."},
                                                  {"index": 2, "title": "Smell jar", "why": "keep it safe"},
                                                  {"index": 3, "title": "Set jar down", "why": "So it does not tip."}]}
    assert writer.shared_whys(st) == [1, 2]
    calls = []

    async def fake(msgs, max_tokens=0):
        calls.append(msgs[-1]["content"])
        return {"whys": [{"index": 1, "why": "Lifting lets you see the label and the wax."},
                         {"index": 2, "why": "The scent shows whether the fragrance load is right."}]}, {}

    monkeypatch.setattr(llm, "chat_json", fake)
    out = await writer.distinct_whys(st)
    assert [s["why"] for s in out["steps"]] == ["Lifting lets you see the label and the wax.",
                                                "The scent shows whether the fragrance load is right.", "So it does not tip."]
    assert len(calls) == 1 and "Smell jar" in calls[0] and "Set jar down" not in calls[0]
    assert await writer.distinct_whys(out) is out and len(calls) == 1   # nothing shared: no call


async def test_a_check_goal_without_checks_gets_them_in_one_more_call(monkeypatch):
    """The real jars run: "Check candle jars" came back with steps but no checks."""
    from tt_robotics.models import llm
    from tt_robotics.models.base import ModelUnavailable
    from tt_robotics.pipeline import writer
    st = {"title": "Check candle jars", "steps": [{"index": 1, "title": "Pick up jar", "instruction": "Lift the jar and hold it up."}]}
    calls = []

    async def fake(msgs, max_tokens=0):
        calls.append(msgs[-1]["content"])
        return {"checks": ["The wax is level and has no cracks.", " ", "The label is straight and readable."]}, {}

    monkeypatch.setattr(llm, "chat_json", fake)
    out = await writer.ensure_checks(st, "Check candle jars")
    assert out["checks"] == ["The wax is level and has no cracks.", "The label is straight and readable."]
    assert len(calls) == 1 and "Task goal (the expert's own words): Check candle jars" in calls[0] and "Lift the jar" in calls[0]
    assert await writer.ensure_checks(out, "Check candle jars") is out                     # it has checks: no call
    assert await writer.ensure_checks(st, "Place flowers in a vase") is st                 # not a check: no call
    assert await writer.ensure_checks(st, None) is st and len(calls) == 1
    assert (await writer.ensure_checks(st, "QA inspection of welds"))["checks"] and len(calls) == 2

    async def down(msgs, max_tokens=0):
        from tt_robotics.config import endpoints
        raise ModelUnavailable(endpoints()["llm"], "connection refused")

    monkeypatch.setattr(llm, "chat_json", down)
    assert await writer.ensure_checks(st, "Inspect the welds") is st                       # the model down: unchanged


async def test_the_checks_backstop_keeps_as_many_checks_as_it_asks_for(monkeypatch):
    from tt_robotics.models import llm
    from tt_robotics.pipeline import writer

    async def eight(msgs, max_tokens=0):
        assert "At most 6 checks" in msgs[-1]["content"]
        return {"checks": [f"Check {k}. Passes if fine." for k in range(8)]}, {}

    monkeypatch.setattr(llm, "chat_json", eight)
    assert len((await writer.ensure_checks({"title": "Inspect welds", "steps": []}, "Inspect welds"))["checks"]) == 6


def test_normalize_program_pairs_picks_with_places():
    from tt_robotics.robot.lab import normalize_program
    assert normalize_program([{"op": "pick", "object": "knife"}, {"op": "pick", "object": "cup"}]) == [
        {"op": "pick", "object": "knife"}, {"op": "place", "target": "tray"},
        {"op": "pick", "object": "cup"}, {"op": "place", "target": "tray"}]
    assert normalize_program([{"op": "place", "target": "bin"}, {"op": "pick", "object": "cup"},
                              {"op": "place", "target": "bowl"}, {"op": "pick", "object": "fork"}]) == [
        {"op": "pick", "object": "cup"}, {"op": "place", "target": "bowl"},
        {"op": "pick", "object": "fork"}, {"op": "place", "target": "bowl"}]


async def test_priority_gate_lets_live_frames_jump_offline_work():
    import asyncio
    from tt_robotics.models.base import PriorityGate
    gate, order = PriorityGate(capacity=1), []

    async def call(name, prio):
        await gate.acquire(prio)
        order.append(name)
        await asyncio.sleep(0.01)
        gate.release()

    await gate.acquire(2)   # a VGGT call holds the chip
    tasks = [asyncio.create_task(call("batch", 1)), asyncio.create_task(call("vggt", 2))]
    await asyncio.sleep(0)
    tasks.append(asyncio.create_task(call("live", 0)))
    await asyncio.sleep(0)
    gate.release()
    await asyncio.gather(*tasks)
    assert order == ["live", "batch", "vggt"] and gate.snapshot() == {"inflight": 0, "waiting": 0}


def test_program_names_lose_location_words():
    from tt_robotics.robot.lab import clean_name, normalize_program
    assert clean_name("cup in front of you") == "cup" and clean_name("vase on your right") == "vase"
    assert clean_name("the item") == "part" and clean_name("bottle beside the carafe") == "bottle"
    assert normalize_program([{"op": "pick", "object": "the item"}, {"op": "place", "target": "vase on your right"}]) == [
        {"op": "pick", "object": "part"}, {"op": "place", "target": "vase"}]



async def test_narration_waits_while_a_capture_is_open():
    import asyncio
    from tt_robotics.models.speech import _Gate
    gate = _Gate()
    gate.session_opened()
    waiter = asyncio.create_task(gate.wait_quiet(max_wait=5))
    await asyncio.sleep(0.05)
    assert not waiter.done()          # narration holds while the expert is recording
    gate.session_closed()
    await asyncio.wait_for(waiter, 1)


async def test_narration_holds_off_while_someone_talks_to_the_tutor():
    import asyncio
    import time
    from tt_robotics.models.speech import _Gate
    gate = _Gate()
    gate.HOLD_S = 0.3
    await gate.wait_quiet(max_wait=5)            # nobody has talked yet: no wait
    await gate.acquire(gate.INTERACTIVE)        # the tutor speaks
    gate.release()
    t0 = time.monotonic()
    await gate.wait_quiet(max_wait=5)
    assert time.monotonic() - t0 >= 0.25        # narration waited for a follow-up question
    t0 = time.monotonic()
    await gate.acquire(gate.BATCH)              # narration itself does not extend the hold
    gate.release()
    await gate.wait_quiet(max_wait=5)
    assert time.monotonic() - t0 < 0.1
    gate.person_active()
    await asyncio.wait_for(gate.wait_quiet(max_wait=0.1), 1)   # never past max_wait


def test_episode_count_reads_both_meta_formats(tmp_path):
    import json
    from tt_robotics.exchange.market import _count_episodes
    (tmp_path / "meta.json").write_text(json.dumps({"episodes": [{"i": 0}, {"i": 1}, {"i": 2}]}))
    assert _count_episodes(tmp_path) == 3
    (tmp_path / "meta.json").write_text(json.dumps({"episodes": 7}))
    assert _count_episodes(tmp_path) == 7


async def test_quiz_is_retried_and_broken_questions_dropped(monkeypatch):
    from tt_robotics.models import llm
    from tt_robotics.pipeline import writer
    answers = [{"quiz": [], "safety": ["Hold the base"]},
               {"quiz": [{"q": "Why?", "choices": ["a", "b"], "answer": 1, "explain": "b"},
                         {"q": "One choice", "choices": ["a"], "answer": 0},
                         {"q": "Out of range", "choices": ["a", "b"], "answer": 5}]}]

    async def fake(msgs, max_tokens=0, **kw):
        return answers.pop(0), {"model": "gpt-oss-20b"}
    monkeypatch.setattr(llm, "chat_json", fake)
    out, _ = await writer.write_quiz({"title": "T", "steps": []})
    assert [q["q"] for q in out["quiz"]] == ["Why?"] and out["safety"] == ["Hold the base"] and not answers


async def test_a_missing_quiz_is_filled_in_the_background(monkeypatch):
    from tt_robotics.pipeline import process, writer
    store = {"sk_q1": {"id": "sk_q1", "title": "T", "steps": [{"index": 1, "title": "A"}], "quiz": [], "safety": []}}
    monkeypatch.setattr(process, "load_skill", lambda sid: json.loads(json.dumps(store[sid])) if sid in store else None)
    monkeypatch.setattr(process, "save_skill", lambda sk: store.__setitem__(sk["id"], sk))
    tries = []

    async def fake_quiz(structure):
        tries.append(structure["steps"])
        ok = {"quiz": [{"q": "Why?", "choices": ["a", "b"], "answer": 0, "explain": ""}], "safety": ["s"]}
        return (ok if len(tries) > 1 else {"quiz": [], "safety": []}), None
    monkeypatch.setattr(writer, "write_quiz", fake_quiz)
    await process.fill_quiz("sk_q1", tries=3, wait=0)
    assert len(tries) == 2 and store["sk_q1"]["quiz"][0]["q"] == "Why?" and store["sk_q1"]["safety"] == ["s"]


def test_gr00t_calls_from_the_sim_count_on_the_box():
    from tt_robotics.models.base import stats
    from tt_robotics.robot.lab import note_gr00t
    before = stats("gr00t").calls
    note_gr00t({"type": "gr00t", "ms": 112.5})
    note_gr00t({"type": "state", "ms": 3})
    assert stats("gr00t").calls == before + 1 and stats("gr00t").latencies[-1] == 112.5


def test_quiz_choices_are_shuffled_with_the_answer():
    from tt_robotics.pipeline.writer import valid_quiz
    qs = valid_quiz([{"q": f"Why {i}?", "choices": ["right", "wrong a", "wrong b"], "answer": 0} for i in range(6)])
    assert all(q["choices"][q["answer"]] == "right" for q in qs)
    assert any(q["answer"] != 0 for q in qs)
    assert valid_quiz([{"q": "Why 1?", "choices": ["right", "wrong a", "wrong b"], "answer": 0}])[0] == qs[1]   # stable


# --------------------------------------------------------------------------------------------------------
# Live speed: the chip gate, and steps at low and uneven frame rates
# --------------------------------------------------------------------------------------------------------
async def test_chip_gate_puts_live_first_and_caps_offline_while_live():
    import asyncio
    from tt_robotics.models.vision import BATCH, LIVE, ChipGate
    gate, order = ChipGate(batch=2, live=4, batch_live=1, live_window=1.0), []

    async def use(name, prio, hold=0.05):
        async with gate.slot(prio):
            order.append(name)
            await asyncio.sleep(hold)

    # offline work alone may hold two slots
    batch = [asyncio.create_task(use(f"b{k}", BATCH)) for k in range(4)]
    await asyncio.sleep(0.01)
    assert gate.snapshot()["batch_inflight"] == 2 and gate.snapshot()["waiting"] == 2
    # a live frame's four calls go at once, past the waiting offline work
    live = [asyncio.create_task(use(f"l{k}", LIVE)) for k in range(4)]
    await asyncio.sleep(0.01)
    assert gate.snapshot()["live_inflight"] == 4 and order[2:6] == ["l0", "l1", "l2", "l3"]
    await asyncio.gather(*batch, *live)
    # while live is flowing, offline work gets one slot
    batch = [asyncio.create_task(use(f"c{k}", BATCH)) for k in range(3)]
    await asyncio.sleep(0.01)
    assert gate.snapshot()["batch_inflight"] == 1 and gate.snapshot()["batch_cap"] == 1
    await asyncio.gather(*batch)


def test_live_steps_survive_low_fps_and_stalls():
    """3 fps, and no frame at all for 1.5 s while the hand travels to the vase: each insertion still closes."""
    frames = [f for f in _frames_insert_three_times()[::3]
              if not any(start - 1.6 <= f["t"] < start - 0.1 for start in (1.0, 6.0, 11.0))]
    seg = LiveSegmenter()
    steps = [e["step"] for f in frames for e in seg.update(f) if e["type"] == "step"]
    last = seg.finish(frames[-1]["t"])
    steps += [last] if last else []
    assert len(steps) == 3 and all(s["action"] == "insert" and s["hand"] == "right" for s in steps)
    assert len(segment_steps(frames)) == 3       # the offline segmentation of the same frames agrees


def test_a_hand_not_seen_does_not_let_go_but_a_hand_seen_elsewhere_does():
    from tt_robotics.perception.timeline import _runs
    times = [i / 10 for i in range(60)]
    contact = [("vase", False, False) if t < 2.0 or t >= 3.5 else None for t in times]
    hidden = [not (2.0 <= t < 3.5) for t in times]             # the hand is not detected in the gap
    assert len(_runs(contact, times, hidden)) == 1
    elsewhere = [True] * len(times)                            # seen all along, away from the vase in the gap
    assert len(_runs(contact, times, elsewhere)) == 2


def _fake_frame(t: float) -> dict:
    return {"t": round(t, 3), "hands": [], "pose": None, "head": None, "gaze": None, "objects": [], "size": [640, 360],
            "timing_ms": {}, "served_by": [], "unavailable": []}


def _fake_analysis(monkeypatch, fail_begin=(), fail_finish=()):
    """frame.begin / frame.finish stand-ins: random chip delays, so later frames could finish first."""
    import asyncio
    import random
    from tt_robotics.perception import frame
    rng, began = random.Random(7), []

    async def begin(rgb, t, runner, kinds=frame.KINDS, priority=0):
        await asyncio.sleep(0.001)
        if round(t, 3) in fail_begin:
            raise RuntimeError(f"MediaPipe failed on {t}")
        began.append(round(t, 3))
        return {"t": t}

    async def finish(started):
        await asyncio.sleep(rng.uniform(0.0, 0.02))
        if round(started["t"], 3) in fail_finish:
            raise RuntimeError(f"chip call failed on {started['t']}")
        return _fake_frame(started["t"])
    monkeypatch.setattr(frame, "begin", begin)
    monkeypatch.setattr(frame, "finish", finish)
    return began


async def test_live_analyzer_keeps_order_and_flushes_the_last_frame(monkeypatch):
    from tt_robotics.perception.frame import LiveAnalyzer
    _fake_analysis(monkeypatch, fail_begin={0.5}, fail_finish={0.8})
    la, out, errors = LiveAnalyzer(mp_runner=None), [], []
    for k in range(10):
        try:
            f = await la.push(None, k / 10)
        except RuntimeError as e:
            errors.append(str(e))
            continue
        if f is not None:
            out.append(f["t"])
    last = await la.flush()
    out.append(last["t"])
    # every frame but the two that failed, in order, the last one only from the flush
    assert out == [0.0, 0.1, 0.2, 0.3, 0.4, 0.6, 0.7, 0.9]
    assert len(errors) == 2 and await la.flush() is None


async def test_capture_drains_the_frame_in_flight_before_saving(monkeypatch):
    import asyncio
    from tt_robotics.live import capture

    class Runner:
        def __init__(self, video=True):
            pass

        def close(self):
            pass

    class Ws:
        def __init__(self):
            self.sent = []

        async def send_json(self, msg):
            self.sent.append(msg)
    monkeypatch.setattr(capture, "MediaPipeRunner", Runner)
    monkeypatch.setattr(capture, "decode_jpeg", lambda data: (_ for _ in ()).throw(ValueError("corrupt"))
                        if data == b"bad" else np.zeros((360, 640, 3), np.uint8))
    _fake_analysis(monkeypatch)
    ws = Ws()
    s = capture.CaptureSession(ws, "sk_test")
    s.loop_task = asyncio.create_task(s.analysis_loop())
    for k in range(12):
        s.latest = (k / 10, b"bad" if k == 4 else b"jpeg")
        s.new_frame.set()
        await asyncio.sleep(0.03)
    await s.drain()
    ts = [f["t"] for f in s.frames]
    assert ts == sorted(ts) and ts[-1] == 1.1          # in order, and the frame in flight at stop made it
    assert 0.4 not in ts and len(ts) >= 8               # the corrupt frame was skipped, the rest went on
    assert any(m["type"] == "error" and "corrupt" in m["message"] for m in ws.sent)
    assert s.loop_task.done()


def test_cohost_members_share_one_decode_per_frame():
    """models/cohost-vision: the decode cache returns PIL's own pixels, decodes a frame once however many
    members (and threads) ask, and fails on bad bytes exactly as PIL does."""
    import importlib.util
    import io
    import threading

    from PIL import Image, UnidentifiedImageError
    path = Path(__file__).resolve().parents[2] / "models" / "cohost-vision" / "adapters" / "cohost_vision" / "common.py"
    spec = importlib.util.spec_from_file_location("cohost_common", path)
    common = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(common)
    buf = io.BytesIO()
    Image.fromarray((np.arange(240 * 320 * 3) % 251).astype(np.uint8).reshape(240, 320, 3)).save(buf, "JPEG", quality=88)
    data = buf.getvalue()
    want = np.asarray(Image.open(io.BytesIO(data)).convert("RGB"))

    # three members' server modules, each after ``from PIL import Image``
    members = [type(f"Member{k}", (), {"Image": Image}) for k in range(3)]
    Member = members[0]
    for m in members:
        common.share_decodes(m)
    got = []

    def decode(m):
        im = m.Image.open(io.BytesIO(data))
        im.load()
        got.append(np.asarray(im.convert("RGB")))
    threads = [threading.Thread(target=decode, args=(m,)) for m in members * 2]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(got) == 6 and all(np.array_equal(g, want) for g in got)
    assert common.DECODES.misses == 1 and common.DECODES.hits == 5
    with pytest.raises(UnidentifiedImageError):
        Member.Image.open(io.BytesIO(b"not an image"))
    assert Member.Image.BILINEAR == Image.BILINEAR          # everything else is PIL's own


async def test_both_hands_of_a_frame_go_in_one_request_when_hamer_serves_it(monkeypatch):
    """vision.hamer_hands: one /predict_hands call for two hands when the HaMeR image serves it (a rejected box is
    that hand's error only), else one /predict per hand; the same answer per hand either way."""
    import respx

    from tt_robotics.models import vision
    from tt_robotics.models.base import ModelUnavailable
    fx = json.loads((Path(__file__).parent / "fixtures" / "hamer" / "response.json").read_text())
    url = vision.endpoints()["hamer"].url
    hands = [([10.0, 20.0, 110.0, 120.0], True), ([300.0, 20.0, 400.0, 120.0], False)]
    for route in (False, True):
        monkeypatch.setattr(vision, "_HANDS_ROUTE", {"ok": False, "checked": -1e9})
        paths = {"/predict": {}, **({"/predict_hands": {}} if route else {})}
        with respx.mock(assert_all_called=False) as mock:
            mock.get(f"{url}/openapi.json").respond(json={"paths": paths})
            one = mock.post(f"{url}/predict").respond(json=fx)
            both = mock.post(f"{url}/predict_hands").respond(
                json={"hands": [fx, {"error": {"status": 400, "detail": "bbox lies entirely outside"}}]})
            out = await vision.hamer_hands("AAAA", 0.5, hands, priority=vision.LIVE)
            single = await vision.hamer_hands("AAAA", 0.5, hands[:1], priority=vision.LIVE)
        assert out[0][0] == vision._hand(fx, 0.5) and single[0][0] == vision._hand(fx, 0.5)
        if route:
            assert both.call_count == 1 and one.call_count == 1          # the single hand still uses /predict
            sent = json.loads(both.calls[0].request.content)
            assert [h["bbox"] for h in sent["hands"]] == [[5.0, 10.0, 55.0, 60.0], [150.0, 10.0, 200.0, 60.0]]
            assert [h["is_right"] for h in sent["hands"]] == [True, False] and sent["return_vertices"] is False
            assert isinstance(out[1], ModelUnavailable) and "HTTP 400" in str(out[1])
        else:
            assert both.call_count == 0 and one.call_count == 3
            assert out[1][0] == vision._hand(fx, 0.5)


async def test_a_busy_model_is_up_and_a_refused_one_is_down():
    import httpx
    import respx
    from tt_robotics.config import endpoints
    from tt_robotics.models import base
    key = "hamer"
    url = endpoints()[key].url + endpoints()[key].health
    with respx.mock(assert_all_called=False) as mock:
        route = mock.get(url)
        route.side_effect = [httpx.Response(200), httpx.ReadTimeout("busy"), httpx.ConnectError("refused"),
                             httpx.ReadTimeout("busy")]
        assert await base.health(key) is True
        assert await base.health(key) is True and base.stats(key).busy      # answered just now: busy, not down
        assert await base.health(key) is False                             # refused: down at once
        base.stats(key).ok_at -= base.BUSY_GRACE_S + 1
        assert await base.health(key) is False                             # only timeouts for too long: down


def test_the_first_spoken_piece_of_an_answer_is_a_clause():
    from tt_robotics.app import _sentence_cuts

    def pieces(text, clause):
        out = []
        for n in _sentence_cuts(text, clause):
            out.append(text[:n].strip())
            text = text[n:]
        return out
    text = "First, lift the stem gently by its base, then push it in. Check it stands straight. "
    assert pieces(text, True) == ["First, lift the stem gently by its base,", "then push it in.", "Check it stands straight."]
    assert pieces(text, False) == ["First, lift the stem gently by its base, then push it in.", "Check it stands straight."]


def test_the_tutor_uses_an_inferred_why_without_crediting_the_expert():
    from tt_robotics.pipeline.writer import tutor_messages
    skill = {"title": "Vase", "expert": {"name": "Maria Lopez"},
             "steps": [{"index": 1, "title": "Insert stem", "why": "So it stands upright.", "why_source": "inferred"}]}
    sys = tutor_messages(skill, "Why does the first step matter?")[0]["content"]
    assert "So it stands upright." in sys and "use it to answer why questions" in sys and "without crediting Maria" in sys
