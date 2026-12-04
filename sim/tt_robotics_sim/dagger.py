# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""DAgger: let the policy drive, have the expert label where it went, and train on that too.

Behaviour cloning only sees the states the expert visits; a policy's small errors take it elsewhere,
where it has never been shown what to do. Each round here:

1. rolls the current policy out on fresh train-split seeds (dataset seed 50 + round, disjoint from the
   original dataset and the val/test splits), with the episode's variation and observation model;
2. labels every visited state with what the scripted expert would do from there: the simulator's state
   is saved, the expert drives the next CHUNK steps, and the state is restored exactly (the expert is
   pure state feedback, so it can start from any state). Labelling a chunk with the expert's later
   commands along the *student's* path instead answers states the student caused, and fine-tuning on
   that made the policy worse; the record also keeps what the policy observed;
3. aggregates those episodes (failed ones too: their labels are still the right corrections) with
   everything so far, and
4. fine-tunes the policy from its own weights and normalisation for `steps`, then runs simulated
   validation on the val split.

The final policy is the best of the original and every round by simulated validation (a later round
wins ties: it has seen more of its own mistakes). Test splits are never used.

Measured (sort2, evidence/robot/m2.md): with `privileged` observations a round keeps the policy at
50/50 on validation; with `noisy_state` every round makes it worse (50/50 -> 35, 26, 12 of 50; round 1
scores 57/100 against BC's 98/100 on the same test episodes). The expert corrects from the true pose
by millimetres the student cannot see through its noisy, late perception (the imitation gap), so
fine-tuning on those labels teaches dithering. Selection keeps the original, so the result is never
worse than BC, but DAgger stays off by default until the labels come from what the student observes.
"""

from __future__ import annotations

import json
import math
import shutil
import time
from pathlib import Path

import numpy as np

from . import stats
from .control import check, run_pool

DAGGER_SEED_BASE = 50          # dataset seeds 50+ for rollouts (datasets use 0-49 by convention)


def _save(env) -> dict:
    """Set the episode aside: the lookahead runs on a copy of MuJoCo's data, so the original (solver warm
    start and derived quantities included) is never touched; the env's own state is copied too."""
    import copy

    mon = env.monitor
    saved = {"data": env.data, "q_cmd": env.q_cmd.copy(), "grip_cmd": env.grip_cmd,
             "queue": copy.deepcopy(env._ctrl_queue), "t": env.t, "steps": env.steps,
             "monitor": (mon.index, mon.phase, mon.lost_steps, list(mon.completed), mon.regrasps, mon.dropped)}
    env.data = copy.copy(env.data)
    return saved


def _restore(env, saved: dict) -> None:
    import copy

    env.data = saved["data"]
    env.q_cmd, env.grip_cmd = saved["q_cmd"].copy(), saved["grip_cmd"]
    env._ctrl_queue = copy.deepcopy(saved["queue"])
    env.t, env.steps = saved["t"], saved["steps"]
    mon = env.monitor
    mon.index, mon.phase, mon.lost_steps, completed, mon.regrasps, mon.dropped = saved["monitor"]
    mon.completed = list(completed)


def expert_chunk(env, expert) -> np.ndarray:
    """[CHUNK, ACT_DIM]: the expert's next CHUNK commands from this state, relative to the TCP and yaw now
    (the `features.chunk_labels` layout). The simulation is put back exactly as it was."""
    from .features import ACT_DIM, CHUNK
    from .ik import wrap_period

    saved = _save(env)
    tcp0, yaw0 = env.tcp_pos(), env.gripper_yaw()
    out = np.zeros((CHUNK, ACT_DIM), dtype=np.float32)
    try:
        for k in range(CHUNK):
            a = expert.act()
            yaw = env.gripper_yaw()
            tgt_yaw = yaw + wrap_period(a.yaw - yaw, math.pi)
            out[k, 0:3] = a.pos - tcp0
            out[k, 3] = (tgt_yaw - yaw0 + math.pi / 2) % math.pi - math.pi / 2
            out[k, 4] = a.grip
            env.step_ee(a.pos, a.yaw, a.grip)
    finally:
        _restore(env, saved)
    return out


class _Recording:
    """Wrap an observation function and keep the last observation it produced."""

    def __init__(self, fn):
        self.fn, self.last = fn, None

    def __call__(self, env):
        self.last = self.fn(env)
        return self.last


def student_episode(job: dict) -> dict:
    """One rollout of the policy with expert labels on every visited state (arrays as `collect_episode`,
    plus `chunk`: the expert's lookahead chunk per step; `lookahead=False` skips it, for tests)."""
    from .demos import make_observer
    from .env import HOME_TCP, SimEnv
    from .expert import ScriptedExpert
    from .features import PHASES, observe
    from .ik import wrap_period
    from .policy import PolicyController

    seed = int(job["seed"])
    env = SimEnv(job["program"], seed=seed, variation=job["variation"])
    obs_fn = _Recording(make_observer(job["variation"], env, seed) or observe)
    ctrl = PolicyController(job["policy_path"], observer=obs_fn)
    expert = ScriptedExpert(env)
    rec = {k: [] for k in ("obs", "tcp", "yaw", "tgt_pos", "tgt_yaw", "grip", "qpos", "q_cmd", "objects", "phase",
                           "task", "chunk")}
    lookahead = job.get("lookahead", True)
    done_steps = 0
    for _ in range(int(job["limit"])):
        if lookahead:
            rec["chunk"].append(expert_chunk(env, expert))    # the label: what the expert does from here
        a = expert.act()                                   # its first command, for the per-step arrays
        tcp, yaw = env.tcp_pos(), env.gripper_yaw()
        pos, ygoal, grip = ctrl.act(env)                    # what the policy does (it observes once, here)
        rec["obs"].append(obs_fn.last)
        rec["tcp"].append(tcp)
        rec["yaw"].append(yaw)
        rec["tgt_pos"].append(a.pos)
        rec["tgt_yaw"].append(yaw + wrap_period(a.yaw - yaw, math.pi))
        rec["grip"].append(a.grip)
        rec["qpos"].append(env.qpos9())
        rec["objects"].append(np.array([np.concatenate([s.pos, s.quat]) for s in
                                        (env.object_state(o.name) for o in env.layout.objects)]).reshape(-1, 7))
        rec["phase"].append(PHASES.index(env.monitor.phase))
        rec["task"].append(env.monitor.index)
        env.step_ee(pos, ygoal, grip)
        rec["q_cmd"].append(env.q_cmd.copy())
        if any(env.object_state(o.name).pos[2] < -0.05 for o in env.layout.objects):
            break                                          # off the table: nothing left to label
        if env.monitor.phase == "done":
            done_steps += 1
            if np.linalg.norm(env.tcp_pos() - HOME_TCP) < 0.03 or done_steps > 45:
                break
    if not lookahead:
        rec.pop("chunk")
    out = {k: np.asarray(v) for k, v in rec.items()}
    out["success"] = env.success()
    out["seed"] = seed
    out["sigma"] = 0.0
    return out


def merge(dirs: list[Path], out: Path) -> dict:
    """Concatenate datasets' `episodes.npz` into `out` with a per-episode `use` flag: original
    demonstrations are used when they succeeded, DAgger rollouts always (their labels are valid)."""
    from .features import chunk_labels

    arrays: dict[str, list] = {}
    per_ep: dict[str, list] = {"success": [], "seeds": [], "sigma": [], "use": []}
    lengths = []
    for d in dirs:
        z = np.load(d / "episodes.npz")
        dagger = (d / "dagger.json").exists()
        n = int(z["ends"][-1]) if len(z["ends"]) else 0
        for k in z.files:
            if k in ("starts", "ends", "success", "seeds", "sigma", "use"):
                continue
            arrays.setdefault(k, []).append(z[k][:n])
        if "chunk" not in z.files:       # demonstrations: their own future commands, as training builds them
            arrays.setdefault("chunk", []).append(chunk_labels(z["tcp"], z["yaw"], z["tgt_pos"], z["tgt_yaw"],
                                                               z["grip"], z["starts"], z["ends"]))
        lengths.append(z["ends"] - z["starts"])
        per_ep["success"].append(z["success"])
        per_ep["seeds"].append(z["seeds"])
        per_ep["sigma"].append(z["sigma"] if "sigma" in z else np.zeros(len(z["success"])))
        per_ep["use"].append(z["use"] if "use" in z else (np.ones(len(z["success"]), bool) if dagger else z["success"]))
    ln = np.concatenate(lengths)
    ends = np.cumsum(ln)
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / "episodes.npz", starts=ends - ln, ends=ends,
                        **{k: np.concatenate(v) for k, v in per_ep.items()},
                        **{k: np.concatenate(v) for k, v in arrays.items()})
    for name in ("task.json", "meta.json"):
        if (dirs[0] / name).exists():
            shutil.copyfile(dirs[0] / name, out / name)
    return {"episodes": int(len(ln)), "used": int(np.concatenate(per_ep["use"]).sum()), "frames": int(ln.sum())}


def run_rounds(spec: dict, dataset_dir, run_dir, best: dict, cfg, rounds: int, episodes: int = 200,
               steps: int = 5000, workers: int = 6, stop=None, on_event=None) -> dict:
    """`rounds` of DAgger starting from `best` (a train() summary's best). Returns {rounds, best}."""
    from .demos import write_episodes
    from .program import parse_program
    from .randomize import variation
    from .task import horizon_seconds, split_seeds
    from .env import DT
    from .train import TrainConfig, train

    emit = on_event or (lambda e: None)
    run_dir = Path(run_dir)
    root = run_dir / "dagger"
    root.mkdir(parents=True, exist_ok=True)
    layout = parse_program(spec["program"])
    limit = round(horizon_seconds(spec) / DT)
    parts = [Path(dataset_dir)]
    current = dict(best)
    history = []
    for r in range(1, rounds + 1):
        t0 = time.time()
        check(stop)
        seeds = split_seeds(spec, "train", episodes, dataset_seed=DAGGER_SEED_BASE + r)
        jobs = [{"program": spec["program"], "seed": s, "policy_path": current["path"],
                 "variation": variation(spec, "train", s), "limit": limit} for s in seeds]
        emit({"type": "dagger", "round": r, "stage": "rollouts", "episodes": len(jobs)})
        eps = run_pool(student_episode, jobs, workers, stop=stop,
                       on_result=lambda d, n, e: emit({"type": "dagger_progress", "round": r, "done": d, "total": n}))
        rd = root / f"round_{r}"
        roll = rd / "rollouts"
        roll.mkdir(parents=True, exist_ok=True)
        write_episodes(roll, spec["program"], layout, DAGGER_SEED_BASE + r, seeds, eps)
        with np.load(roll / "episodes.npz") as z:            # add the lookahead labels
            arrays = {k: z[k] for k in z.files}
        np.savez_compressed(roll / "episodes.npz", **arrays, chunk=np.concatenate([e["chunk"] for e in eps]))
        (roll / "dagger.json").write_text(json.dumps({"round": r, "policy": current["path"]}))
        shutil.copyfile(Path(dataset_dir) / "task.json", roll / "task.json")
        parts.append(roll)
        agg = merge(parts, rd / "aggregate")
        k = sum(bool(e["success"]) for e in eps)
        emit({"type": "dagger", "round": r, "stage": "fine-tune", "student": stats.rate(k, len(eps)), **agg})
        tcfg = TrainConfig(policy=cfg.policy, steps=steps, batch=cfg.batch, lr=cfg.lr * 0.3, warmup=min(200, steps // 10),
                           seeds=(int(current["seed"]),), threads=cfg.threads, val_every=max(1, steps // 5),
                           sim_val_every=steps, sim_val_episodes=cfg.sim_val_episodes or 50,
                           sim_val_workers=cfg.sim_val_workers, init=current["path"])
        s = train(rd / "aggregate", rd / "run", tcfg, spec=spec, stop=stop, on_event=on_event)
        b = s["best"]
        row = {"round": r, "student_rollouts": stats.rate(k, len(eps)), "labelled_frames": int(sum(len(e["obs"]) for e in eps)),
               "aggregate": agg, "sim_val": b["sim_val"], "val_loss": b["val_loss"], "seconds": round(time.time() - t0, 1),
               "path": b["path"]}
        history.append(row)
        emit({"type": "dagger", "round": r, "stage": "done", **{k2: row[k2] for k2 in ("student_rollouts", "sim_val")}})
        if b["sim_val"] and (current.get("sim_val") is None or b["sim_val"]["k"] >= current["sim_val"]["k"]):
            current = {**b, "seed": current["seed"], "round": r}
    return {"rounds": history, "best": current}
