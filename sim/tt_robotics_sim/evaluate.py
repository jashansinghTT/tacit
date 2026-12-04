# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Evaluation over a task's splits: parallel episodes, intervals, paired baselines, failure taxonomy.

    evaluate(spec, target, splits=("test_id",), episodes=None, workers=6, baseline=None, ...)

`target` is a policy file, or `scripted` (the expert, the ceiling), or `replay` / `gr00t`.
Every split runs on its own fixed seeds (`task.split_seeds`), so a baseline runs on exactly the
same episodes and the comparison is paired: the difference with Newcombe's interval and an exact
McNemar p-value. Episodes run in worker processes (spawn, niced, one torch thread each) and give
the same result as running them one by one: each episode is a fresh environment from its seed.

The result (also written to `eval.json` and `episodes.csv` when `out_dir` is given):

    {target, baseline, task_hash, splits: [{name, n, k, rate, ci, baseline: Rate|None,
     paired: {diff, ci, mcnemar_p, table}|None, failures: {category: count},
     top_reasons: [[reason, count]], time_to_success_s: [...], tasks_completed: float}],
     episodes: [{split, arm, seed, success, steps, seconds, reason, category, tasks_done, regrasps}],
     seconds, workers}
"""

from __future__ import annotations

import csv
import json
import os
import re
import time
from collections import Counter
from pathlib import Path

from . import stats
from .control import check, run_pool
from .program import parse_program
from .randomize import variation
from .task import default_spec, horizon_seconds, split_seeds, task_hash, validate

TARGETS = ("scripted", "replay", "gr00t")
FAILURE_CATEGORIES = ("timeout_pick", "timeout_place", "dropped", "wrong_place", "incomplete",
                      "tracking", "unreachable", "sim_error", "stopped", "other")

_RULES = [
    (re.compile(r"^timed out during pick"), "timeout_pick"),
    (re.compile(r"^timed out during (place|put down)"), "timeout_place"),
    (re.compile(r"^dropped the .* off the table"), "dropped"),
    (re.compile(r"^the .* is not in the "), "wrong_place"),
    (re.compile(r"^did not finish the program"), "incomplete"),
    (re.compile(r"^tracking error"), "tracking"),
    (re.compile(r"^could not reach the start"), "unreachable"),
    (re.compile(r"^(sim error|error)"), "sim_error"),
    (re.compile(r"^stopped"), "stopped"),
]


def failure_category(reason: str | None, success: bool) -> str | None:
    """Map a runner's free-text failure reason to the taxonomy (None for a success)."""
    if success:
        return None
    for rx, cat in _RULES:
        if rx.search(reason or ""):
            return cat
    return "other"


def _target_mode(target) -> tuple[str, str | None]:
    t = str(target)
    if t in TARGETS:
        return t, None
    if t.startswith(("http://", "https://")):
        return "remote", t
    if os.path.isfile(t):
        return "policy", t
    raise ValueError(f"target must be a policy file or one of {', '.join(TARGETS)}; {t!r} is neither")


def _init_worker(threads: int, nice: int) -> None:
    from . import policy

    policy.TORCH_THREADS = threads
    try:
        cur = os.getpriority(os.PRIO_PROCESS, 0)
        if cur < nice:
            os.setpriority(os.PRIO_PROCESS, 0, nice)
    except OSError:
        pass


def episode_job(spec: dict, target, split: str, seed: int, arm: str = "target", human_path=None,
                gr00t_url: str | None = None) -> dict:
    """One episode as `evaluate` runs it: the task's program, the target's mode, this split's variation for
    `seed` (and with it the observation noise) and the task's horizon. `episode_runner(job)` builds its Runner,
    so Watch can re-run an evaluated episode exactly (DECISIONS 38)."""
    mode, path = _target_mode(target)
    return {"program": spec["program"], "mode": mode, "seed": int(seed), "policy_path": path,
            "human_path": human_path, "gr00t_url": gr00t_url, "max_seconds": horizon_seconds(spec),
            "variation": variation(spec, split, int(seed)), "split": split, "arm": arm}


def episode_runner(job: dict):
    from .runner import Runner

    remote = job["mode"] == "remote"
    return Runner(job["program"], job["mode"], job["seed"], policy_path=None if remote else job.get("policy_path"),
                  human_path=job.get("human_path"), gr00t_url=job.get("gr00t_url"),
                  max_seconds=job.get("max_seconds"), variation=job.get("variation"),
                  policy_url=job.get("policy_path") if remote else None)


def _episode(job: dict) -> dict:
    r = episode_runner(job).run_episode()
    ok = bool(r["success"])
    return {"split": job["split"], "arm": job["arm"], "seed": int(job["seed"]), "success": ok,
            "steps": int(r["steps"]), "seconds": float(r.get("seconds") or 0.0), "reason": r.get("reason"),
            "category": failure_category(r.get("reason"), ok), "tasks_done": int(r.get("tasks_done") or 0),
            "regrasps": int(r.get("regrasps") or 0)}


def evaluate(spec_or_program, target, splits=("test_id",), episodes: int | None = None, workers: int = 6,
             baseline=None, stop=None, on_episode=None, out_dir=None, human_path=None,
             gr00t_url: str | None = None, threads: int = 1, nice: int = 10) -> dict:
    """Evaluate `target` (and `baseline`, paired) on each split. See the module docstring."""
    t0 = time.time()
    spec = validate(spec_or_program) if isinstance(spec_or_program, dict) else default_spec(spec_or_program)
    program = spec["program"]
    n_tasks = len(parse_program(program).tasks)
    arms = [("target", target)] + ([("baseline", baseline)] if baseline is not None else [])
    modes = {}
    for arm, t in arms:
        mode, path = _target_mode(t)
        if mode == "policy":
            from .policy import check_program
            check_program(path, program)
        if mode == "replay" and human_path is None:
            raise ValueError("replay needs the expert's wrist path (human_path)")
        if mode == "gr00t" and not gr00t_url:
            raise ValueError("gr00t needs the GR00T server URL (gr00t_url)")
        modes[arm] = (mode, path)
    if any(m == "gr00t" for m, _ in modes.values()):
        workers = 1      # one chip, synchronous queries: never parallel

    jobs = []
    for split in splits:
        seeds = split_seeds(spec, split, episodes) if split != "train" else split_seeds(spec, split, episodes or 20)
        for seed in seeds:
            for arm, t in arms:
                jobs.append(episode_job(spec, t, split, seed, arm, human_path, gr00t_url))

    rows = _run_jobs(jobs, workers, threads, nice, stop, on_episode)
    out = _summarise(spec, target, baseline, splits, rows, n_tasks)
    out.update(seconds=round(time.time() - t0, 2), workers=workers)
    if out_dir is not None:
        write(out, out_dir, spec)
    return out


def _run_jobs(jobs: list[dict], workers: int, threads: int, nice: int, stop, on_episode) -> list[dict]:
    rows: list[dict] = []
    total = len(jobs)
    if workers <= 1:
        from . import policy

        saved = policy.TORCH_THREADS
        policy.TORCH_THREADS = threads
        try:
            for job in jobs:
                check(stop)
                rows.append(_episode(job))
                if on_episode:
                    on_episode(len(rows), total, rows[-1])
        finally:
            policy.TORCH_THREADS = saved
        return rows
    return run_pool(_episode, jobs, workers, stop=stop, on_result=on_episode, initializer=_init_worker,
                    initargs=(threads, nice))


def _summarise(spec, target, baseline, splits, rows, n_tasks) -> dict:
    rows = sorted(rows, key=lambda r: (list(splits).index(r["split"]), r["seed"], r["arm"] != "target"))
    out_splits = []
    for split in splits:
        tgt = [r for r in rows if r["split"] == split and r["arm"] == "target"]
        base = [r for r in rows if r["split"] == split and r["arm"] == "baseline"]
        k, n = sum(r["success"] for r in tgt), len(tgt)
        entry = {"name": split, **stats.rate(k, n)}
        if base:
            entry["baseline"] = stats.rate(sum(r["success"] for r in base), len(base))
            p = stats.paired_diff([r["success"] for r in tgt], [r["success"] for r in base])
            entry["paired"] = {"diff": round(p["diff"], 6), "ci": [round(v, 6) for v in p["ci"]],
                               "mcnemar_p": round(p["mcnemar_p"], 6), "table": p["table"]}
        else:
            entry["baseline"] = None
            entry["paired"] = None
        fails = [r for r in tgt if not r["success"]]
        entry["failures"] = dict(Counter(r["category"] for r in fails).most_common())
        entry["top_reasons"] = [[reason, c] for reason, c in Counter(r["reason"] for r in fails).most_common(5)]
        entry["failed_seeds"] = [r["seed"] for r in fails]
        entry["time_to_success_s"] = sorted(round(r["seconds"], 2) for r in tgt if r["success"])
        entry["tasks_completed"] = round(sum(r["tasks_done"] for r in tgt) / max(1, n * n_tasks), 4)
        out_splits.append(entry)
    return {"target": str(target), "baseline": None if baseline is None else str(baseline),
            "task_hash": task_hash(spec), "splits": out_splits, "episodes": rows}


EPISODE_FIELDS = ("split", "arm", "seed", "success", "steps", "seconds", "tasks_done", "regrasps",
                  "category", "reason")


def write(result: dict, out_dir, spec: dict | None = None) -> Path:
    """eval.json, episodes.csv and the task as evaluated (task.json: what a replay of an episode needs)."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    body = {k: v for k, v in result.items() if k != "episodes"}
    (out / "eval.json").write_text(json.dumps(body, indent=1) + "\n")
    if spec is not None:
        (out / "task.json").write_text(json.dumps(spec, indent=1) + "\n")
    with (out / "episodes.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=EPISODE_FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in result["episodes"]:
            w.writerow(r)
    return out


def read_episodes(out_dir) -> list[dict]:
    """episodes.csv back as typed rows (success a bool, counts ints, seconds a float, an empty reason None)."""
    with (Path(out_dir) / "episodes.csv").open(newline="") as f:
        return [{**r, "seed": int(r["seed"]), "success": r["success"] == "True", "steps": int(r["steps"]),
                 "seconds": float(r["seconds"]), "tasks_done": int(r["tasks_done"]), "regrasps": int(r["regrasps"]),
                 "category": r["category"] or None, "reason": r["reason"] or None} for r in csv.DictReader(f)]


TRIAL_FIELDS = ("success", "steps", "tasks_done", "regrasps", "reason")


def trial_check(row: dict, result: dict) -> dict:
    """A replayed episode against its row in episodes.csv: {matches, message, differences}."""
    def norm(k, v):
        return (v or None) if k == "reason" else v          # the CSV writes no reason as an empty cell

    diffs = [{"field": k, "evaluated": row.get(k), "replayed": result.get(k)} for k in TRIAL_FIELDS
             if norm(k, row.get(k)) != norm(k, result.get(k))]
    if not diffs:
        return {"matches": True, "message": "matches the evaluated trial", "differences": []}
    said = "; ".join(f"{d['field']} {d['evaluated']} -> {d['replayed']}" for d in diffs)
    return {"matches": False, "message": f"differs from the evaluated trial: {said}", "differences": diffs}


def table(result: dict) -> str:
    """The CLI's evaluation table: split, N, success, Wilson 95% CI, baseline, paired diff, McNemar p,
    top failure."""
    has_base = any(s.get("baseline") for s in result["splits"])
    rows = [["Split", "N", "Success", "95% CI"] + (["Baseline", "Paired diff", "McNemar p"] if has_base else [])
            + ["Top failure"]]
    for s in result["splits"]:
        lo, hi = stats.wilson(s["k"], s["n"])
        row = [s["name"].replace("_", "-"), str(s["n"]), f"{s['k']} ({100 * s['rate']:.0f}%)",
               f"{100 * lo:.1f}-{100 * hi:.1f}"]
        if has_base:
            b, p = s.get("baseline"), s.get("paired")
            if b and p:
                pv = p["mcnemar_p"]
                row += [f"{b['k']}/{b['n']}", f"{100 * p['diff']:+.0f} pts",
                        "<0.001" if pv < 0.001 else f"{pv:.3f}"]
            else:
                row += ["-", "-", "-"]
        top = s["top_reasons"][0] if s["top_reasons"] else None
        row.append(f"{top[0]} x{top[1]}" if top else "-")
        rows.append(row)
    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    return "\n".join("  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip() for r in rows)
