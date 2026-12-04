# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Demonstrations generated from the expert's own motion (research S2, source `human`; MimicGen-style).

The expert's video gives one or more examples of the task: each skill step is a grasp-carry-release cycle
of the working hand. From a processed skill (`skill.json`, `tracks.json`, `twin.json`):

1. `source_from_skill`: the working wrist's path is retargeted into the robot's workspace (`retarget.py`)
   and cut at the skill's steps into object-centric segments per program task: the reach (from the last
   release to the grasp) and the carry (from the grasp to the release). The thumb-index aperture places
   the grasp and the release near each step's start and end.
2. `generate_episode`: for a new scene (seed, split variation) each task takes one of its source cycles
   (chosen by the seed), warps the reach so it starts at the TCP and ends at the part's grasp point and the
   carry so it ends at the bin's release point (the shape in between is the expert's), and executes it with
   TT-Robotics' IK at the scripted expert's speeds. Two robot constraints apply on top of the expert's shape: a
   warped point never passes lower than CLEARANCE over another part or a bin wall (with the carried part
   hanging below the TCP), and the last 4 cm of a reach come straight down from above the part (a parallel
   gripper closes from above; a hand closes wherever it likes). The grasp orientation comes from the part (a
   hand gives no parallel-gripper yaw); the gripper closes at the end of the reach and opens at the end of the
   carry.
3. Only successful episodes are kept; the dataset reports the generation success rate (Wilson interval).
   Isaac Lab Mimic gets about 40% from teleoperated sources; expect less from one monocular video.

Labels are the generator's own commands (the warped waypoints), as the scripted expert's are.
"""

from __future__ import annotations

import math

import numpy as np

from .demos import _env_for, make_observer, max_steps
from .env import BIN_FLOOR, DT, HOME_TCP
from .expert import V_FINE, V_MAX, _step_toward, grasp_height, natural_yaw, place_yaw
from .features import PHASES, observe
from .ik import wrap_period
from .program import parse_program
from .retarget import retarget_wrist_path

FINE_ZONE = 0.05        # m: the last part of a reach or a carry runs at the expert's fine speed
CLEARANCE = 0.025       # m: what the fingertips, or a carried part's bottom, keep above anything they pass over
FINGER_HANG = 0.01      # m: fingertips below the TCP
CLOSE_STEPS = 12        # control steps the fingers get to close before the carry starts
OPEN_STEPS = 10         # control steps to open and back off after a release


class NoSource(ValueError):
    """The skill gives no usable demonstration for this program."""


# ------------------------------------------------------------------------------------------ source

def _smooth(a: np.ndarray, k: int = 5) -> np.ndarray:
    if len(a) < k:
        return a
    pad = k // 2
    return np.convolve(np.pad(a, pad, mode="edge"), np.ones(k) / k, mode="valid")


def _groups(steps: list[dict], n_tasks: int, skill_id) -> list[list[dict]]:
    """Which steps demonstrate which program task: one cycle per step for a one-task program, else the steps
    in order, one source demonstration per `n_tasks` consecutive steps."""
    if not steps:
        raise NoSource(f"skill {skill_id} has no steps to cut the demonstration at")
    if n_tasks == 1:
        return [[s] for s in steps]
    if len(steps) % n_tasks:
        raise NoSource(f"the skill's {len(steps)} steps do not line up with its {n_tasks} pick-and-place tasks "
                       "(one step per task, in order, is what the generator can follow)")
    return [steps[i:i + n_tasks] for i in range(0, len(steps), n_tasks)]


def source_from_skill(skill: dict, tracks: dict | None, twin: dict, program) -> dict:
    """The expert's demonstrations of `program`, as robot-frame segments. See the module docstring."""
    from .datasets.human import demonstration

    demo = demonstration(skill, tracks, twin)
    hand = demo["hands"][demo["side"]]
    seen = hand["seen"]
    t = demo["t"][seen]
    cx, cy, cz = (twin.get("camera") or {}).get("position") or (0.0, 0.0, 0.0)
    w = hand["keypoints"][seen, 0]
    cam = np.stack([w[:, 0] - cx, -(w[:, 1] - cy), -(w[:, 2] - cz)], axis=1)     # twin -> camera (OpenCV)
    path = retarget_wrist_path(cam, t)
    pts = np.asarray(path["points"])
    ap = _smooth(hand["pose"][seen, 7])
    steps = sorted((s for s in demo["steps"] if s.get("t_start") is not None and s.get("t_end") is not None),
                   key=lambda s: float(s["t_start"]))
    tasks = parse_program(program).tasks
    in_step = np.zeros(len(t), dtype=bool)
    for s in steps:
        in_step |= (t >= float(s["t_start"])) & (t < float(s["t_end"]))
    # Open versus closed: halfway between the aperture's median inside the steps and outside them.
    thr = float((np.median(ap[in_step]) + np.median(ap[~in_step])) / 2) if in_step.any() and (~in_step).any() \
        else float(np.median(ap))

    def idx(time: float) -> int:
        return int(np.clip(np.searchsorted(t, time), 0, len(t) - 1))

    cycles, prev_end = [], float(t[0])
    for gi, group in enumerate(_groups(steps, len(tasks), skill.get("id"))):
        for k, st in enumerate(group):
            t0, t1 = float(st["t_start"]), float(st["t_end"])
            a, b = idx(max(prev_end, t0 - 2.0)), idx(t0 + 1.0)
            opened = [i for i in range(a, b) if ap[i] >= thr and t[i] <= t0]
            g = (opened[-1] + 1) if opened else idx(t0)
            c, d = idx(t1 - 1.0), idx(t1 + 2.0)
            reopened = [i for i in range(max(c, g + 1), d) if ap[i] >= thr]
            r = reopened[0] if reopened else idx(t1)
            w0 = idx(prev_end)
            prev_end = float(t[r])
            if not (w0 < g < r) or g - w0 < 3 or r - g < 3:
                continue
            cycles.append({"source": gi, "task": k, "step": st.get("index"), "title": st.get("title"),
                           "t": [round(float(t[w0]), 2), round(float(t[g]), 2), round(float(t[r]), 2)],
                           "reach": pts[w0:g + 1].round(4).tolist(), "carry": pts[g:r + 1].round(4).tolist()})
    missing = sorted(set(range(len(tasks))) - {c["task"] for c in cycles})
    if missing:
        raise NoSource(f"skill {skill.get('id')}: no usable demonstration of program task(s) "
                       f"{', '.join(str(m + 1) for m in missing)} (the hand was not tracked through a grasp and a release)")
    return {"skill_id": skill.get("id"), "side": demo["side"], "fps": demo["fps"], "tasks": len(tasks),
            "aperture_threshold_m": round(thr, 4), "scale": path["scale"], "transform": path["transform"],
            "cycles": cycles}


# ------------------------------------------------------------------------------------------ generation

def warp(segment, start, end, floor=None) -> np.ndarray:
    """`segment` moved so it starts at `start` and ends at `end`: an offset blended along its arc length
    (the shape in between is kept), then raised to `floor(points)` (per point) where it would pass too low."""
    s = np.asarray(segment, dtype=float)
    seg = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))]
    lam = seg / seg[-1] if seg[-1] > 1e-9 else np.linspace(0.0, 1.0, len(s))
    out = s + np.outer(1 - lam, np.asarray(start) - s[0]) + np.outer(lam, np.asarray(end) - s[-1])
    if floor is not None:
        out[:, 2] = np.maximum(out[:, 2], floor(out))
    return out


def clearance_floor(env, moving: str, end, hang: float, into=None):
    """The lowest TCP height at each point so that what hangs below the TCP (`hang`: the fingertips, or a carried
    part's bottom) clears the other parts and the bins' walls by CLEARANCE, and never goes below `end`'s height.
    Exempt: near the part being grasped (`moving`, while reaching) and inside the destination bin (`into`), where
    the path must come down."""
    obstacles = []                                     # (centre xy, half extent, top z)
    for o in env.layout.objects:
        if o.name == moving:
            continue
        st, sp = env.object_state(o.name), env.spec(o.name)
        r = math.hypot(sp.size[0], sp.size[1]) if sp.kind == "box" else sp.size[0]
        obstacles.append((st.pos[:2], r, st.pos[2] + env.grasp_info(o.name).half_z))
    for t in env.layout.targets:
        obstacles.append((np.array(t.pos), t.inner_half + 0.01, BIN_FLOOR + t.wall_height))
    end = np.asarray(end, dtype=float)

    def floor(pts: np.ndarray) -> np.ndarray:
        out = np.full(len(pts), end[2])
        for i, p in enumerate(pts):
            if into is None and np.linalg.norm(p[:2] - end[:2]) < 0.04:
                continue                               # the last few cm of a reach come down onto the part
            if into is not None and np.all(np.abs(p[:2] - np.array(into.pos)) < into.inner_half - 0.02):
                continue                               # inside the destination bin: free to descend
            for c, r, top in obstacles:
                if np.all(np.abs(p[:2] - c) < r + 0.02):
                    out[i] = max(out[i], top + CLEARANCE + hang)
        return out
    return floor


def pregrasp(path: np.ndarray, grasp, top: float, radius: float = 0.04) -> np.ndarray:
    """The expert's reach until it comes within `radius` of the part, then straight down onto it from above
    the part's top: a parallel gripper closes from above, wherever the hand closed."""
    grasp = np.asarray(grasp, dtype=float)
    far = np.linalg.norm(path[:, :2] - grasp[:2], axis=1) >= radius
    keep = path[: (np.flatnonzero(far)[-1] + 1)] if far.any() else path[:1]
    above = np.array([grasp[0], grasp[1], max(top + CLEARANCE + FINGER_HANG, keep[-1][2], grasp[2])])
    return np.vstack([keep, above, grasp])


def resample(path: np.ndarray, fast: float = V_MAX * DT, fine: float = V_FINE * DT,
             fine_zone: float = FINE_ZONE) -> np.ndarray:
    """Waypoints along `path`, one per control step: the expert's travel speed, its fine speed near the end."""
    seg = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    total = seg[-1]
    if total < 1e-6:
        return path[-1:].copy()
    marks, s = [], 0.0
    while s < total:
        marks.append(s)
        s += fine if total - s < fine_zone else fast
    marks.append(total)
    return np.stack([np.interp(marks, seg, path[:, i]) for i in range(3)], axis=1)


class _Nowhere:
    """A destination without walls (put back down): no bin to descend into, nothing exempt."""

    pos = (1e9, 1e9)
    inner_half = 0.0


def generate_episode(program, seed: int, source: dict, variation: dict | None = None,
                     limit: int | None = None) -> dict:
    """One episode generated from the expert's demonstrations (the same record as `demos.collect_episode`)."""
    env = _env_for(program)
    env.variation = dict(variation or {})
    env.reset(seed)
    observer = make_observer(env.variation, env, seed)
    rng = np.random.default_rng(seed + 11)
    tasks = env.layout.tasks
    choice = []
    for k in range(len(tasks)):
        options = [i for i, c in enumerate(source["cycles"]) if c["task"] == k]
        choice.append(int(options[rng.integers(len(options))]))
    rec = {k: [] for k in ("obs", "tcp", "yaw", "tgt_pos", "tgt_yaw", "grip", "qpos", "q_cmd", "objects", "phase",
                           "task")}
    limit = limit or max_steps(env.layout)

    def step(target, yaw_goal: float, grip: float) -> bool:
        if len(rec["obs"]) >= limit:
            return False
        tcp, yaw = env.tcp_pos(), env.gripper_yaw()
        rec["obs"].append(observer(env) if observer is not None else observe(env))
        rec["tcp"].append(tcp)
        rec["yaw"].append(yaw)
        rec["tgt_pos"].append(np.asarray(target, dtype=float))
        rec["tgt_yaw"].append(yaw + wrap_period(yaw_goal - yaw, math.pi))
        rec["grip"].append(float(grip))
        rec["qpos"].append(env.qpos9())
        rec["objects"].append(np.array([np.concatenate([s.pos, s.quat]) for s in
                                        (env.object_state(o.name) for o in env.layout.objects)]).reshape(-1, 7))
        rec["phase"].append(PHASES.index(env.monitor.phase))
        rec["task"].append(env.monitor.index)
        env.step_ee(target, yaw_goal, grip)
        rec["q_cmd"].append(env.q_cmd.copy())
        return True

    def follow(waypoints, yaw_fn, grip: float) -> bool:
        """One waypoint per control step; wait (at most 15 steps each) while the arm lags behind."""
        for wp in waypoints:
            for _ in range(15):
                if not step(wp, yaw_fn(), grip):
                    return False
                if np.linalg.norm(env.tcp_pos() - wp) < 0.02:
                    break
        return True

    ok = True
    for k, task in enumerate(tasks):
        cyc = source["cycles"][choice[k]]
        name = task.object
        obj = env.object_state(name)
        grasp = np.array([obj.pos[0], obj.pos[1], grasp_height(env, name)])
        yaw_grasp = env.grasp_yaw(name, natural_yaw(obj.pos))
        reach = resample(pregrasp(warp(cyc["reach"], env.tcp_pos(), grasp, clearance_floor(env, name, grasp, FINGER_HANG)),
                                  grasp, top=obj.pos[2] + env.grasp_info(name).half_z))
        ok = follow(reach, lambda y=yaw_grasp: y, 0.0)
        for _ in range(30):                        # settle on the grasp point and yaw
            if not ok or (np.linalg.norm(env.tcp_pos() - grasp) < 0.006
                          and abs(wrap_period(yaw_grasp - env.gripper_yaw(), math.pi)) < 0.08):
                break
            ok = step(grasp, yaw_grasp, 0.0)
        for _ in range(CLOSE_STEPS):
            ok = ok and step(grasp, yaw_grasp, 1.0)
        if not ok:
            break
        held = env.tcp_pos() - env.object_state(name).pos
        release = env.target_point(task) + held       # TCP when the part's centre is at its release point
        into = env.layout.target(task.target) if task.target else None
        hang = held[2] + env.grasp_info(name).half_z  # the carried part's bottom, below the TCP
        carry = resample(warp(cyc["carry"], env.tcp_pos(), release,
                              clearance_floor(env, name, release, hang, into=into or _Nowhere)))
        ok = follow(carry, lambda n=name: place_yaw(env, n, env.tcp_pos()), 1.0)
        for _ in range(OPEN_STEPS):
            ok = ok and step(env.tcp_pos() + np.array([0.0, 0.0, V_FINE * DT * 0.5]), env.gripper_yaw(), 0.0)
        if not ok:
            break
    for _ in range(90):                                # home, as the scripted expert ends
        if not ok or np.linalg.norm(env.tcp_pos() - HOME_TCP) < 0.03:
            break
        ok = step(_step_toward(env.tcp_pos(), HOME_TCP, V_MAX), natural_yaw(env.tcp_pos()), 0.0)
    out = {k: np.asarray(v) for k, v in rec.items()}
    out["success"] = env.success()
    out["seed"] = seed
    out["sigma"] = 0.0
    out["cycles"] = choice
    return out


def _generate_job(args):
    program, seed, source, variation, limit = args
    return generate_episode(program, seed, source, variation, limit)
