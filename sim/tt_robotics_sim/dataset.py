# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Dataset build: demonstrations of a task's train split, in TT-Robotics' and LeRobot's formats.

    build(spec, out_dir, episodes=1000, seed=0, workers=6) -> manifest

Each episode is the scripted expert with DART noise (as in v1) on a train-split seed with the
task's variation. Every episode goes into `episodes.npz` with its success flag (training reads it);
the successful ones go into a LeRobot v3.0 dataset in `lerobot/`, validated on the spot. The
generator's success rate is reported with its interval: it is how often the teacher itself fails.

Output in `out_dir`: `task.json`, `episodes.npz`, `meta.json`, `lerobot/`, `manifest.json`.

LeRobot features (robot base frame, metres, radians, z up):
- `observation.state` (13): 7 arm joints, 2 finger joints, TCP x/y/z, gripper yaw;
- `observation.environment_state` (7 per object): object position and quaternion (w, x, y, z), as the
  policy observed them (exact in `privileged` mode);
- `action` (8): the 7 joint targets the arm was commanded (DART noise included) and the expert's
  gripper command (1 closes). The clean TCP-chunk labels the BC policy learns from stay in
  `episodes.npz`, not as a non-standard LeRobot key.
"""

from __future__ import annotations

import json
import os
import secrets
import time
from pathlib import Path

import numpy as np

from . import stats
from .control import check, run_pool
from .datasets import lerobot as lr
from .demos import FPS, collect_episode, instruction, write_episodes
from .env import DT
from .program import parse_program
from .randomize import variation
from .task import horizon_seconds, split_seeds, summary as task_summary, task_hash, validate

SOURCES = ("scripted", "human", "mix")
STATE_NAMES = [f"panda_joint{i}" for i in range(1, 8)] + ["finger_left", "finger_right", "tcp_x", "tcp_y",
                                                           "tcp_z", "gripper_yaw"]
ACTION_NAMES = [f"panda_joint{i}" for i in range(1, 8)] + ["gripper_close"]


def new_id(prefix: str = "ds") -> str:
    """Same shape as the backend's ids: prefix_8hex."""
    return f"{prefix}_{secrets.token_hex(4)}"


SOURCE_TEXT = {
    "scripted": "scripted expert with DART noise",
    "human": "generated from the expert's own recorded motion (MimicGen-style: their reach and carry paths "
             "re-anchored to each scene)",
    "mix": "half scripted expert with DART noise, half generated from the expert's own recorded motion",
}


def schema(layout, observation_mode: str, source: str = "scripted") -> lr.Schema:
    env_names = [f"{o.name}.{c}" for o in layout.objects for c in ("x", "y", "z", "qw", "qx", "qy", "qz")]
    return lr.Schema(
        fps=FPS, robot_type="franka_panda",
        names={"observation.state": STATE_NAMES, "observation.environment_state": env_names, "action": ACTION_NAMES},
        notes={"source": f"TT-Robotics simulation (MuJoCo Franka Panda): {SOURCE_TEXT[source]} on the task's "
                         "train split; successful episodes only",
               "frame": "robot base, metres and radians, z up",
               "observation": observation_mode,
               "action": "joint position targets (rad) as commanded, DART noise included; gripper_close is the "
                         "expert's command (1 closes)",
               "simulation_only": True})


def to_episode(ep: dict, task_text: str) -> lr.Episode:
    n = len(ep["obs"])
    state = np.concatenate([ep["qpos"], ep["tcp"], np.asarray(ep["yaw"])[:, None]], axis=1)
    env_state = np.asarray(ep["objects"]).reshape(n, -1)
    action = np.concatenate([ep["q_cmd"], np.asarray(ep["grip"])[:, None]], axis=1)
    return lr.Episode({"observation.state": state, "observation.environment_state": env_state, "action": action},
                      task_text, extra={"seed": int(ep["seed"])})


def _dir_size(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())


def _git_sha() -> str | None:
    from .train import _git_sha as sha
    return sha()


def _episode_job(args):
    kind, a = args
    if kind == "human":
        from .mimic import generate_episode
        program, s, human, var, limit = a
        return {**generate_episode(program, s, human, var, limit), "generator": "human"}
    return {**collect_episode(*a), "generator": "scripted"}


def build(spec: dict, out_dir, episodes: int = 1000, seed: int = 0, workers: int = 6, source: str = "scripted",
          stop=None, on_episode=None, dataset_id: str | None = None, nice: int = 10, dart: bool = True,
          human: dict | None = None) -> dict:
    """Generate `episodes` demonstrations of the task's train split into `out_dir`. Returns the manifest.

    `source`: `scripted` (the expert with DART noise), `human` (generated from the expert's own motion, `human` =
    `mimic.source_from_skill(...)`), `mix` (odd seeds human, even seeds scripted). `dart=False` records the
    scripted expert's clean behaviour (no noise in the executed commands): no recoveries to learn from, but every
    episode is the expert's own; small test fixtures use it so they never depend on luck."""
    if source not in SOURCES:
        raise ValueError(f"source must be one of {', '.join(SOURCES)}, got {source!r}")
    if source != "scripted" and not (human or {}).get("cycles"):
        raise ValueError(f"--source {source} needs the expert's demonstrations (tt_robotics_sim.mimic.source_from_skill)")
    if episodes < 2:
        raise ValueError("a dataset needs at least 2 episodes (training holds whole episodes out)")
    t0 = time.time()
    spec = validate(spec)
    program = spec["program"]
    layout = parse_program(program)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "task.json").write_text(json.dumps(spec, indent=1) + "\n")
    seeds = split_seeds(spec, "train", episodes, dataset_seed=seed)
    limit = round(horizon_seconds(spec) / DT)
    jobs = [("human", (program, s, human, variation(spec, "train", s), limit))
            if source == "human" or (source == "mix" and i % 2) else
            ("scripted", (program, s, dart, variation(spec, "train", s), limit)) for i, s in enumerate(seeds)]
    progress = {"ok": 0}

    def on_result(done: int, total: int, ep: dict) -> None:
        progress["ok"] += bool(ep["success"])
        if on_episode:
            on_episode(done, total, bool(ep["success"]))

    if workers <= 1:
        eps = []
        for j in jobs:
            check(stop)
            eps.append(_episode_job(j))
            on_result(len(eps), len(jobs), eps[-1])
    else:
        eps = run_pool(_episode_job, jobs, workers, stop=stop, on_result=on_result, initializer=_nice,
                       initargs=(nice,))
    lengths, success = write_episodes(out, program, layout, seed, seeds, eps)
    if human:
        (out / "human_source.json").write_text(json.dumps(human) + "\n")
    task_text = instruction(layout)
    kept = [to_episode(e, task_text) for e, ok in zip(eps, success) if ok]
    lr_root = out / "lerobot"
    if kept:
        lr.write_v3(lr_root, schema(layout, spec["observation"]["mode"], source), kept)
        val = lr.validate(lr_root)
    else:
        val = {"ok": False, "errors": ["no successful episodes to write"], "version": None}
    k = int(success.sum())
    kept_frames = int(lengths[success].sum())
    manifest = {
        "id": dataset_id or new_id("ds"),
        "skill_id": spec.get("skill_id"),
        "task_hash": task_hash(spec),
        "source": source,
        "human": None if not human else {
            "skill_id": human.get("skill_id"), "side": human.get("side"), "cycles": len(human["cycles"]),
            "by_cycle": [stats.rate(sum(bool(e["success"]) for e in eps if e.get("cycles") and e["cycles"][0] == i),
                                    sum(1 for e in eps if e.get("cycles") and e["cycles"][0] == i))
                         for i in range(len(human["cycles"]))]},
        "dart": bool(dart) and source != "human",          # DART is the scripted expert's noise
        "observation": spec["observation"]["mode"],
        "episodes": int(episodes),
        "kept": k,
        "generator": stats.rate(k, int(episodes)),
        "by_source": {g: stats.rate(sum(bool(e["success"]) for e in eps if e["generator"] == g),
                                    sum(1 for e in eps if e["generator"] == g))
                      for g in ("scripted", "human") if any(e["generator"] == g for e in eps)},
        "frames": kept_frames,
        "frames_all": int(lengths.sum()),
        "robot_hours": round(kept_frames / FPS / 3600, 3),
        "episode_length": {"min": int(lengths[success].min()) if k else 0,
                           "median": float(np.median(lengths[success])) if k else 0.0,
                           "max": int(lengths[success].max()) if k else 0},
        "seed": int(seed),
        "seeds": {"first": int(seeds[0]), "last": int(seeds[-1])},
        "formats": ["npz"] + (["lerobot-v3"] if kept else []),
        "lerobot_validated": bool(val.get("ok")),
        "validation": {"lerobot": {k2: val.get(k2) for k2 in ("ok", "version", "episodes", "frames", "errors")}},
        "task": task_summary(spec),
        "workers": int(workers),
        "seconds": round(time.time() - t0, 1),
        "git": _git_sha(),
        "path": str(out),
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    manifest["size_bytes"] = _dir_size(out)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    return manifest


def _nice(n: int) -> None:
    try:
        cur = os.getpriority(os.PRIO_PROCESS, 0)
        if cur < n:
            os.setpriority(os.PRIO_PROCESS, 0, n)
    except OSError:
        pass


def inspect(dataset_dir, validate_lerobot: bool = False) -> dict:
    """The manifest, plus a fresh LeRobot validation when asked."""
    d = Path(dataset_dir)
    m = json.loads((d / "manifest.json").read_text())
    if validate_lerobot:
        v = lr.validate(d / "lerobot")
        m["validation"] = {**m.get("validation", {}), "lerobot": v}
        m["lerobot_validated"] = bool(v["ok"])
    return m


def lerobot_episodes(dataset_dir) -> tuple[lr.Schema, list[lr.Episode]]:
    """The dataset's successful episodes as LeRobot episodes (for exports in other layouts)."""
    d = Path(dataset_dir)
    spec = validate(json.loads((d / "task.json").read_text()))
    layout = parse_program(spec["program"])
    z = np.load(d / "episodes.npz")
    task_text = instruction(layout)
    eps = []
    for s, e, ok, sd in zip(z["starts"], z["ends"], z["success"], z["seeds"]):
        if not ok:
            continue
        ep = {k: z[k][s:e] for k in ("obs", "qpos", "tcp", "yaw", "objects", "q_cmd", "grip")}
        ep["seed"] = int(sd)
        eps.append(to_episode(ep, task_text))
    source = json.loads((d / "manifest.json").read_text()).get("source", "scripted") if (d / "manifest.json").exists() \
        else "scripted"
    return schema(layout, spec["observation"]["mode"], source), eps
