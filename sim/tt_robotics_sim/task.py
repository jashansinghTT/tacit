# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Task spec (`task.json`, schema v1): what the robot must do and how it is judged.

A task spec pins everything a number depends on: the program, the scene, the variation per split,
the observation model, the seed ranges of the splits and the time budget. Its hash goes into every
dataset, run and evaluation, so two numbers are only compared when they came from the same task.

Splits are disjoint seed ranges:

    train     1,000,000 + 10,007 * dataset_seed + i   demonstrations (datasets)
    val       2,000,000 + i                           checkpoint selection only
    test_id   3,000,000 + i                           reported, in-distribution
    test_ood  4,000,000 + i                           reported, held-out variation

`[base, n]` gives a split's first seed and its default episode count. Test splits are never used
for selection. The v1 Robot Lab (`evaluate_policy`, seeds 0..N-1) stays outside all of them.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path

from .program import parse_program
from .scene import CONTROL_HZ, OBJECT_FRICTION, SPAWN_X, SPAWN_Y

VERSION = 1
SPLITS = ("train", "val", "test_id", "test_ood")
SPLIT_RANGE = 1_000_000          # every split's seeds stay below the next split's base
TRAIN_STRIDE = 10_007            # train seeds per dataset seed (as in v1's demos.episode_seed)
OBSERVATION_MODES = ("privileged", "noisy_state")
# Defaults (research robot.md S1). The train variation is what datasets and the val and test_id splits
# draw from; the held-out (test_ood) one overrides it. See randomize.py for how each is applied.
TRAIN_VARIATION = {"size_scale": [0.85, 1.15], "mass_scale": [0.5, 2.0], "friction_scale": [0.7, 1.3],
                   "bin_jitter_m": 0.02, "arm_noise_rad": 0.1, "latency_steps": [0, 1]}
# Held out: where the parts are, how big and how slippery. Control latency stays in the train range:
# at 2+ steps the scripted expert itself finishes only about half its held-out episodes in time
# (sort2 22/40 at 2 steps, 10/40 at 2-3), so the split would measure the teacher, not the policy.
OOD_VARIATION = {"spawn_margin": 0.25, "size_scale": [[0.70, 0.85], [1.15, 1.30]], "friction_scale": [0.5, 0.5]}
NOISE_DEFAULTS = {"pos_sigma_m": 0.005, "yaw_sigma_rad": 0.09, "latency_steps": 2, "dropout": 0.02}
# Allowed values: wide enough to explore, narrow enough that the scene stays physical and graspable.
_LIMITS = {"size_scale": (0.5, 1.5), "mass_scale": (0.1, 10.0), "friction_scale": (0.2, 3.0),
           "latency_steps": (0, 5)}
_SCALARS = {"bin_jitter_m": (0.0, 0.04), "arm_noise_rad": (0.0, 0.3), "spawn_margin": (0.0, 0.5)}
_NOISE_LIMITS = {"pos_sigma_m": (0.0, 0.05), "yaw_sigma_rad": (0.0, 0.5), "latency_steps": (0, 10), "dropout": (0.0, 0.5)}


class TaskError(ValueError):
    """The task spec is invalid (the message says which field and why)."""


def default_spec(program, skill_id: str | None = None) -> dict:
    """The task spec for a program with today's scene and defaults."""
    layout = parse_program(program)
    shapes = {"box": "box", "cylinder": "cylinder"}
    objects = []
    for o in layout.objects:
        shape = shapes.get(o.kind, o.kind)
        if o.kind == "box" and abs(o.size[1] - o.size[0]) > 1e-6:
            shape = "slim_box"
        objects.append({"name": o.name, "shape": shape, "size": [round(float(v), 4) for v in o.size],
                        "mass": round(float(o.mass), 4), "friction": OBJECT_FRICTION[0]})
    return {
        "version": VERSION,
        "skill_id": skill_id,
        "program": copy.deepcopy(list(program)),
        "scene": {
            "robot": "franka_panda",
            "objects": objects,
            "bins": [{"name": t.name, "pos": [round(float(t.pos[0]), 4), round(float(t.pos[1]), 4)]}
                     for t in layout.targets],
            "spawn": {"x": list(SPAWN_X), "y": list(SPAWN_Y)},
        },
        "randomisation": {
            "train": dict(TRAIN_VARIATION),
            "ood": dict(OOD_VARIATION),
        },
        "observation": {"mode": "noisy_state", **NOISE_DEFAULTS},
        "splits": {"train": 1_000_000, "val": [2_000_000, 50], "test_id": [3_000_000, 100],
                   "test_ood": [4_000_000, 100]},
        "horizon_s_per_task": 15.0,
        "control_hz": CONTROL_HZ,
    }


def v1_spec(program, skill_id: str | None = None) -> dict:
    """The spec v1 demonstrations (`generate_demos`) were recorded under: privileged observations,
    the nominal scene (start noise only), no held-out split. Training on a v1 dataset uses it."""
    spec = default_spec(program, skill_id)
    spec["randomisation"] = {"train": {"arm_noise_rad": 0.05}, "ood": None}
    spec["observation"] = {"mode": "privileged"}
    return spec


def validate(spec: dict) -> dict:
    """Check a spec and return it (with defaults filled in). Raises TaskError."""
    if not isinstance(spec, dict):
        raise TaskError("a task spec is a JSON object")
    if spec.get("version") != VERSION:
        raise TaskError(f"version must be {VERSION}, got {spec.get('version')!r}")
    prog = spec.get("program")
    if not isinstance(prog, list) or not prog:
        raise TaskError("program must be a non-empty list of {op, object|target} steps")
    try:
        layout = parse_program(prog)
    except Exception as e:  # noqa: BLE001 - parse errors are user errors here
        raise TaskError(f"program: {e}") from e
    if not layout.tasks:
        raise TaskError("program has no pick-and-place tasks")
    full = default_spec(prog, spec.get("skill_id"))
    for key in ("scene", "randomisation", "observation", "splits", "horizon_s_per_task", "control_hz"):
        if key in spec and spec[key] is not None:
            full[key] = copy.deepcopy(spec[key])
    names = sorted(o["name"] for o in full["scene"].get("objects", []))
    if names != sorted(o.name for o in layout.objects):
        raise TaskError(f"scene.objects {names} do not match the program's objects "
                        f"{sorted(o.name for o in layout.objects)}")
    spawn = full["scene"].get("spawn") or {}
    for axis in ("x", "y"):
        r = spawn.get(axis)
        if not (isinstance(r, list) and len(r) == 2 and float(r[0]) < float(r[1])):
            raise TaskError(f"scene.spawn.{axis} must be [low, high] with low < high")
    # Bins stand at x = 0.64 with walls from about x = 0.56: parts must spawn clear of them.
    if float(spawn["x"][0]) < 0.26 or float(spawn["x"][1]) > 0.53 or abs(float(spawn["y"][0])) > 0.36 \
            or abs(float(spawn["y"][1])) > 0.36:
        raise TaskError("scene.spawn must stay within reach and clear of the bins "
                        "(x in [0.26, 0.53], |y| <= 0.36)")
    mode = (full.get("observation") or {}).get("mode")
    if mode not in OBSERVATION_MODES:
        raise TaskError(f"observation.mode must be one of {', '.join(OBSERVATION_MODES)}, got {mode!r}")
    for k, v in (full.get("observation") or {}).items():
        if k == "mode":
            continue
        if k not in _NOISE_LIMITS:
            raise TaskError(f"observation.{k} is not a known setting ({', '.join(_NOISE_LIMITS)})")
        lo, hi = _NOISE_LIMITS[k]
        if not isinstance(v, (int, float)) or not lo <= v <= hi:
            raise TaskError(f"observation.{k} must be between {lo} and {hi}")
    rnd = full.get("randomisation") or {}
    if not isinstance(rnd, dict) or not isinstance(rnd.get("train") or {}, dict):
        raise TaskError("randomisation must be {train: {...}, ood: {...} or null}")
    for part in ("train", "ood"):
        _check_variation(f"randomisation.{part}", rnd.get(part) or {})
    splits = full["splits"]
    bases = []
    for name in SPLITS:
        if name not in splits:
            raise TaskError(f"splits.{name} is missing")
        v = splits[name]
        base, n = (v, None) if name == "train" else (v[0] if isinstance(v, list) else None,
                                                    v[1] if isinstance(v, list) and len(v) > 1 else None)
        if not isinstance(base, int) or base < 0:
            raise TaskError(f"splits.{name} must start at a non-negative integer seed")
        if name != "train" and (not isinstance(n, int) or n < 1):
            raise TaskError(f"splits.{name} must be [first_seed, episodes] with episodes >= 1")
        bases.append(base)
    if len(set(b // SPLIT_RANGE for b in bases)) != len(bases):
        raise TaskError("split seed ranges overlap: each split needs its own block of "
                        f"{SPLIT_RANGE:,} seeds")
    if not 3.0 <= float(full["horizon_s_per_task"]) <= 120.0:
        raise TaskError("horizon_s_per_task must be between 3 and 120 seconds")
    if int(full["control_hz"]) != CONTROL_HZ:
        raise TaskError(f"control_hz is fixed at {CONTROL_HZ} by the simulator")
    return full


def _check_range(where: str, r, lo: float, hi: float) -> None:
    if not (isinstance(r, (list, tuple)) and len(r) == 2 and all(isinstance(x, (int, float)) for x in r)
            and lo <= r[0] <= r[1] <= hi):
        raise TaskError(f"{where} must be [low, high] within [{lo}, {hi}]")


def _check_variation(where: str, v: dict) -> None:
    if not isinstance(v, dict):
        raise TaskError(f"{where} must be an object")
    for k, r in v.items():
        if k in _LIMITS:
            lo, hi = _LIMITS[k]
            if r and isinstance(r[0], (list, tuple)):          # several intervals: one is picked per episode
                for i, sub_r in enumerate(r):
                    _check_range(f"{where}.{k}[{i}]", sub_r, lo, hi)
            else:
                _check_range(f"{where}.{k}", r, lo, hi)
        elif k in _SCALARS:
            lo, hi = _SCALARS[k]
            if not isinstance(r, (int, float)) or not lo <= r <= hi:
                raise TaskError(f"{where}.{k} must be between {lo} and {hi}")
        else:
            raise TaskError(f"{where}.{k} is not a known variation ({', '.join([*_LIMITS, *_SCALARS])})")


def task_hash(spec: dict) -> str:
    """Hash of everything that changes episodes (not the skill id): 12 hex characters."""
    body = {k: v for k, v in spec.items() if k != "skill_id"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:12]


def split_seeds(spec: dict, split: str, n: int | None = None, dataset_seed: int = 0) -> list[int]:
    """The seeds of a split, in order. `n` defaults to the split's own episode count."""
    if split not in SPLITS:
        raise TaskError(f"split must be one of {', '.join(SPLITS)}, got {split!r}")
    v = spec["splits"][split]
    if split == "train":
        if n is None:
            raise TaskError("the train split needs an episode count")
        base = int(v) + TRAIN_STRIDE * int(dataset_seed)
    else:
        base, default_n = int(v[0]), int(v[1])
        n = default_n if n is None else n
        if dataset_seed:
            raise TaskError("only the train split takes a dataset seed")
    if n < 0 or (base % SPLIT_RANGE) + n > SPLIT_RANGE:
        raise TaskError(f"{n} episodes would run past the {split} split's seed range")
    return [base + i for i in range(int(n))]


def horizon_seconds(spec: dict) -> float:
    """Episode time budget: horizon per task times tasks, plus 3 s to return home."""
    return float(spec["horizon_s_per_task"]) * max(1, len(parse_program(spec["program"]).tasks)) + 3.0


def load(path: str | os.PathLike) -> dict:
    p = Path(path)
    try:
        spec = json.loads(p.read_text())
    except FileNotFoundError as e:
        raise TaskError(f"{p}: no such task file") from e
    except json.JSONDecodeError as e:
        raise TaskError(f"{p}: not valid JSON ({e})") from e
    return validate(spec)


def save(spec: dict, path: str | os.PathLike) -> Path:
    spec = validate(spec)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".part")
    tmp.write_text(json.dumps(spec, indent=1) + "\n")
    tmp.replace(p)
    return p


def summary(spec: dict) -> dict:
    """One-screen description for the CLI and the UI."""
    layout = parse_program(spec["program"])
    return {
        "task_hash": task_hash(spec),
        "tasks": [f"{t.object} -> {t.target or 'put back'}" for t in layout.tasks],
        "objects": [f"{o['name']} ({o['shape']})" for o in spec["scene"]["objects"]],
        "bins": [b["name"] for b in spec["scene"]["bins"]],
        "spawn": spec["scene"]["spawn"],
        "observation": spec["observation"]["mode"],
        "splits": {s: (spec["splits"][s] if s == "train" else {"first_seed": spec["splits"][s][0],
                                                               "episodes": spec["splits"][s][1]})
                   for s in SPLITS},
        "horizon_s": horizon_seconds(spec),
    }


def check(spec: dict, episodes: int = 20, workers: int = 4, splits=None, stop=None, on_episode=None) -> dict:
    """Run the scripted expert on `episodes` seeds of each split: the ceiling a policy can learn.

    Returns {task_hash, splits: {name: Rate}, ok, reason, seconds}. `ok` is False when the train
    split's expert success is below 50% (a policy cannot learn what its teacher cannot do).
    """
    from .evaluate import evaluate

    spec = validate(spec)
    names = list(splits or [s for s in SPLITS if s != "test_ood" or spec["randomisation"].get("ood")])
    res = evaluate(spec, "scripted", splits=names, episodes=episodes, workers=workers, stop=stop,
                   on_episode=on_episode)
    rates = {s["name"]: {k: s[k] for k in ("k", "n", "rate", "ci")} for s in res["splits"]}
    train = rates.get("train")
    ok = train is None or train["rate"] >= 0.5
    reason = None if ok else (f"the scripted expert succeeds on only {train['k']}/{train['n']} train episodes; "
                              "a policy cannot learn what its teacher cannot do")
    return {"task_hash": task_hash(spec), "splits": rates, "ok": ok, "reason": reason,
            "seconds": res["seconds"]}
