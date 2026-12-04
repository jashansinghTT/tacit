# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Robot v2 job runners: task check, dataset, train, eval and export as jobs in the shared job system.

The routes start them on the `robot` lane (`jobs.run(..., lane=LANE)`), so one CPU-heavy robot job
runs at a time and the others wait as `queued`. Each runner runs the `tt_robotics_sim` call on a niced
thread with the job's context (so `tt_robotics_sim` log records land in the job's log), turns its callbacks
into progress and log lines, keeps the artifact's manifest current, and stops when the job is
cancelled (the sim functions poll `stop`).
"""
from __future__ import annotations

import asyncio
import contextvars
import json
import threading
import time
from pathlib import Path

from .. import failures, jobs
from ..storage import load_skill, read_json, write_json
from . import runs
from .lab import _SIM_POOL, program_for, sim

LANE = "robot"

TRAIN_KEYS = ("policy", "steps", "batch", "lr", "device", "val_every", "sim_val_every", "sim_val_episodes",
              "sim_val_workers")


def cancelled(job: jobs.Job) -> bool:
    return job.cancel_event.is_set() or job.status in ("cancelling", "cancelled")


async def in_thread(job: jobs.Job, fn, *args, **kwargs):
    """Run `fn(*args, stop=..., **kwargs)` on the niced sim pool, in the job's context. Cancelling the
    job (or its task) sets the stop flag and waits for the sim to wind down before re-raising."""
    flag = threading.Event()
    kwargs["stop"] = lambda: flag.is_set() or cancelled(job)
    ctx = contextvars.copy_context()
    fut = asyncio.get_running_loop().run_in_executor(_SIM_POOL, lambda: ctx.run(fn, *args, **kwargs))
    try:
        return await asyncio.shield(fut)
    except asyncio.CancelledError:
        flag.set()
        try:
            await fut
        except Exception:  # noqa: BLE001 - the sim's Cancelled; the task's cancel wins
            pass
        raise


def _progress(job: jobs.Job, loop: asyncio.AbstractEventLoop):
    def cb(frac: float, detail: str) -> None:
        loop.call_soon_threadsafe(job.stage_progress, frac, detail)
    return cb


def get_task(skill_id: str) -> dict:
    """The skill's task spec: task.json, or the default for its current program (not saved)."""
    sim()
    from tt_robotics_sim import task as T

    saved = read_json(runs.robot_root(skill_id) / "task.json")
    if saved:
        return T.validate(saved)
    skill = load_skill(skill_id) or {}
    return T.default_spec(program_for(skill), skill_id)


def put_task(skill_id: str, spec: dict) -> dict:
    sim()
    from tt_robotics_sim import task as T

    spec = T.validate({**spec, "skill_id": skill_id})
    write_json(runs.robot_root(skill_id) / "task.json", spec)
    return spec


async def _guard(job: jobs.Job, d: Path | None, body):
    """Run `body()` (the lane is already held); record the outcome in the manifest at `d`."""
    from tt_robotics_sim.control import Cancelled

    if d is not None:
        runs.update(d, status="running", job_id=job.id, started_at=runs._now())
    try:
        res = await body()
    except BaseException as e:
        if d is not None:
            if isinstance(e, (Cancelled, jobs.Cancelled, asyncio.CancelledError)) or cancelled(job):
                runs.update(d, status="cancelled", finished_at=runs._now())
            else:
                runs.update(d, status="failed", error=str(e)[:500], finished_at=runs._now())
        if isinstance(e, Cancelled):
            raise jobs.Cancelled(str(e)) from e      # the job system marks it cancelled, not failed
        raise
    if d is not None:
        runs.update(d, status="done", finished_at=runs._now())
    return res


# ------------------------------------------------------------------------------------------ task

async def task_check(job: jobs.Job, skill_id: str, episodes: int = 20, workers: int = 4) -> dict:
    sim()
    from tt_robotics_sim import task as T

    spec = get_task(skill_id)
    loop = asyncio.get_running_loop()
    prog = _progress(job, loop)

    async def body():
        job.start_stage("check", models=["MuJoCo@cpu"], detail=f"scripted expert, {episodes} episodes per split")
        res = await in_thread(job, T.check, spec, episodes, workers,
                              on_episode=lambda d, n, r: prog(d / n, f"{d}/{n} episodes"))
        job.finish_stage("check", detail=", ".join(f"{k} {v['k']}/{v['n']}" for k, v in res["splits"].items()))
        write_json(runs.robot_root(skill_id) / "task_check.json", {**res, "job_id": job.id})
        return res

    return await _guard(job, None, body)


# ------------------------------------------------------------------------------------------ dataset

async def build_dataset(job: jobs.Job, skill_id: str, ds_id: str, d: Path, episodes: int, seed: int,
                        workers: int, source: str, human: dict | None = None) -> dict:
    sim()
    from tt_robotics_sim import dataset as D

    spec = get_task(skill_id)
    loop = asyncio.get_running_loop()
    prog = _progress(job, loop)
    kept = {"n": 0}

    def on_episode(done, total, ok):
        kept["n"] += ok
        prog(done / total, f"{done}/{total} episodes, {kept['n']} kept")

    async def body():
        job.start_stage("generate", models=["MuJoCo@cpu"], detail=f"{episodes} episodes on {workers} workers"
                        + ("" if source == "scripted" else f", {source}: from the expert's motion"))
        before = read_json(d / "manifest.json") or {}      # the sim writes its own manifest.json here
        m = await in_thread(job, D.build, spec, d, episodes, seed, workers, source, on_episode=on_episode,
                            dataset_id=ds_id, human=human)
        job.finish_stage("generate", detail=f"{m['kept']}/{m['episodes']} kept")
        job.start_stage("validate", detail="LeRobot v3.0 layout")
        job.finish_stage("validate", detail="valid" if m["lerobot_validated"] else "INVALID",
                         status="done" if m["lerobot_validated"] else "failed")
        runs.save(d, {**before, **m, "skill_id": skill_id, "status": "running", "job_id": job.id})
        return {"dataset_id": ds_id, **{k: m[k] for k in ("episodes", "kept", "generator", "by_source", "frames",
                                                          "robot_hours", "lerobot_validated")}}

    return await _guard(job, d, body)


# ------------------------------------------------------------------------------------------ train

async def train_run(job: jobs.Job, skill_id: str, ds_dir: Path, run_id: str, d: Path, cfg) -> dict:
    sim()
    from tt_robotics_sim import stats as S
    from tt_robotics_sim import train as T

    loop = asyncio.get_running_loop()
    prog = _progress(job, loop)
    latest: dict[int, dict] = {}
    curve: list[dict] = []

    in_dagger = {"on": False}       # after training: the fine-tunes' own rows are not this run's progress

    def on_event(e):
        if e["type"] == "dagger":
            in_dagger["on"] = True
            if e["stage"] == "rollouts":
                job.log(f"DAgger round {e['round']}: the policy drives {e['episodes']} train episodes, "
                        "the expert labels every state")
            elif e["stage"] == "fine-tune":
                job.log(f"DAgger round {e['round']}: policy succeeded on {S.fmt_rate(e['student'])}; fine-tuning on "
                        f"{e['used']} episodes ({e['frames']:,} frames)")
            else:
                job.log(f"DAgger round {e['round']}: simulated validation {S.fmt_rate(e['sim_val'])}")
            return
        if e["type"] == "dagger_progress" or in_dagger["on"]:
            return
        if e["type"] == "metrics":
            latest[e["seed"]] = e
            curve.append({k: e[k] for k in ("seed", "step", "loss", "val_loss", "lr", "sim_val_k", "sim_val_n",
                                             "samples_per_s")})
            done = sum(r["step"] for r in latest.values()) / (cfg.steps * len(cfg.seeds))
            prog(done, "  ".join(f"seed {s} {r['step']}/{cfg.steps} loss {r['loss']:.4f}"
                                 for s, r in sorted(latest.items())))
            job.result = {"run_id": run_id, "metrics": curve[-300:]}
        elif e["type"] == "checkpoint":
            job.log(f"seed {e['seed']} step {e['step']}: validation loss {e['val_loss']:.4f}"
                    + (f", simulated validation {S.fmt_rate(e['sim_val'])}" if e.get("sim_val") else ""))

    async def body():
        job.start_stage("train", models=["PyTorch@cpu", "MuJoCo@cpu"],
                        detail=f"{cfg.steps} steps x {len(cfg.seeds)} seeds")
        s = await in_thread(job, T.train, ds_dir, d, cfg, on_event=on_event)
        job.finish_stage("train", detail=f"best seed {s['best']['seed']} @ step {s['best']['step']}"
                         + (f", sim-val {S.fmt_rate(s['best']['sim_val'])}" if s["best"]["sim_val"] else ""))
        disk = read_json(d / "manifest.json") or {}
        runs.save(d, {**disk, "best": s["best"], "seeds_summary": s["seeds"], "data": s["data"], "dagger": s.get("dagger"),
                      "params": s["params"], "files": s["files"], "seconds": s["seconds"], "task_hash": s["task_hash"],
                      "observation": s["observation"], "status": "running"})
        return {"run_id": run_id, "best": s["best"], "metrics": curve[-300:]}

    return await _guard(job, d, body)


# ------------------------------------------------------------------------------------------ eval

def target_path(target: str) -> str:
    """A run id becomes its best.pt; scripted/gr00t/replay pass through."""
    if target in ("scripted", "gr00t", "replay"):
        return target
    hit = runs.find(target)
    if not hit or runs.kind_of(target) != "tr":
        raise ValueError(f"no training run {target}")
    best = hit[1] / "best.pt"
    if not best.exists():
        raise ValueError(f"run {target} has no best.pt (status {(runs.get(target) or {}).get('status')})")
    return str(best)


async def eval_run(job: jobs.Job, skill_id: str, eval_id: str, d: Path, target: str, baseline: str | None,
                   splits: list[str], episodes: int, workers: int) -> dict:
    sim()
    from tt_robotics_sim import evaluate as E
    from tt_robotics_sim import stats as S

    spec = get_task(skill_id)
    loop = asyncio.get_running_loop()
    prog = _progress(job, loop)
    tp = target_path(target)
    bp = target_path(baseline) if baseline else None

    async def body():
        job.start_stage("evaluate", models=["MuJoCo@cpu"] + ([] if tp == "scripted" else ["TT-Robotics-BC@cpu"]),
                        detail=f"{', '.join(splits)}: {episodes} episodes each" + (f", paired with {baseline}" if bp else ""))
        res = await in_thread(job, E.evaluate, spec, tp, splits, episodes, workers, bp,
                              on_episode=lambda dn, n, r: prog(dn / n, f"{dn}/{n} episodes"), out_dir=d)
        job.finish_stage("evaluate", detail="; ".join(f"{s['name']} {S.fmt_rate(s)}" for s in res["splits"]))
        body_ = {k: v for k, v in res.items() if k != "episodes"}
        disk = read_json(d / "manifest.json") or {}
        runs.save(d, {**disk, **body_, "target": target, "baseline": baseline, "status": "running",
                      "episodes_url": f"/api/v2/robot/artifacts/{eval_id}/download?file=episodes.csv",
                      "failure_media": []})
        return {"eval_id": eval_id, "splits": body_["splits"]}

    return await _guard(job, d, body)


# ------------------------------------------------------------------------------------------ export

def _export_demonstration(skill: dict, fmt: str, out: Path, stop=None) -> dict:
    from tt_robotics_sim.datasets import human

    from ..storage import tracks_path, twin_path
    return human.export(skill, read_json(tracks_path(skill["id"])), read_json(twin_path(skill["id"])), fmt, out,
                        meta={"consent_checked": "motion_data", "video": "not included"})


async def export_run(job: jobs.Job, skill_id: str, export_id: str, d: Path, source: str, fmt: str) -> dict:
    """Export a dataset or a run (`ds_`/`tr_`), or the skill itself as the expert's demonstration (`sk_`)."""
    sim()
    from tt_robotics_sim.exports import export

    hit = None if source.startswith("sk_") else runs.find(source)
    if not hit and not source.startswith("sk_"):
        raise ValueError(f"no artifact {source}")
    from .. import people
    skill = load_skill(skill_id) or {"id": skill_id}
    people.require_consent(skill)      # it may have been withdrawn since
    loop = asyncio.get_running_loop()
    prog = _progress(job, loop)

    async def body():
        job.start_stage("export", models=["cpu"], detail=f"{source} as {fmt}")
        if hit is None:
            res = await in_thread(job, _export_demonstration, skill, fmt, d / "files")
        else:
            res = await in_thread(job, export, hit[1], fmt, d / "files",
                                  on_progress=lambda n, total: prog(n / total, f"{n}/{total} files read back"))
        validation = res["validation"]
        files = _files(d / "files")
        job.finish_stage("export", detail=f"{len(files)} files, {'valid' if validation['ok'] else 'INVALID'}",
                         status="done" if validation["ok"] else "failed")
        disk = read_json(d / "manifest.json") or {}
        runs.save(d, {**disk, "files": files, "validation": validation, "status": "running",
                      **({"topics": res["topics"]} if "topics" in res else {}),
                      **({"demonstration": {k: res[k] for k in ("frames", "fps", "side", "tracked")}}
                         if hit is None else {})})
        if not validation["ok"]:
            raise ValueError(f"export did not validate: {json.dumps(validation['detail'])[:300]}")
        return {"export_id": export_id, "files": len(files), "validation": validation}

    return await _guard(job, d, body)


def _files(root: Path) -> list[dict]:
    import hashlib

    out = []
    for p in sorted(x for x in root.rglob("*") if x.is_file()):
        h = hashlib.sha256()
        with p.open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        out.append({"path": str(p.relative_to(root)), "bytes": p.stat().st_size, "sha256": h.hexdigest()})
    return out


# ------------------------------------------------------------------------------------------ deploy

async def deploy_run(job: jobs.Job, run_id: str, port: int) -> dict:
    sim()
    from . import deploy as DEP

    job.start_stage("start", models=["ONNX Runtime@cpu"], detail=f"{run_id} on port {port}")
    st = await in_thread(job, DEP.start, run_id, port, log=job.log)
    job.finish_stage("start", detail=f"parity {st['parity']['max_abs_err']:.1e}, p50 {st['latency_ms']['p50']:.2f} ms")
    return DEP.public(DEP.current())


async def soak_run(job: jobs.Job, dep: dict, minutes: float) -> dict:
    sim()
    from tt_robotics_sim.client import soak

    from . import deploy as DEP

    spec = get_task(dep["skill_id"])
    seconds = minutes * 60
    loop = asyncio.get_running_loop()
    prog = _progress(job, loop)

    def on_episode(n, row, st):
        prog(min(1.0, (time.time() - t0) / seconds),
             f"{n} episodes, {st['errors']} errors, {st['timeouts']} timeouts, p99 {st['latency_ms']['p99']:.1f} ms")

    job.start_stage("soak", models=["MuJoCo@cpu", "ONNX Runtime@cpu"], detail=f"{minutes:g} min against {dep['url']}")
    t0 = time.time()
    res = await in_thread(job, soak, dep["url"], spec, seconds, on_episode=on_episode)
    DEP.record_soak({k: res[k] for k in ("seconds", "episodes", "success", "queries", "timeouts", "errors", "late",
                                        "latency_ms", "fallbacks", "holds", "lost")})
    job.finish_stage("soak", detail=f"{res['episodes']} episodes, {res['errors']} errors, {res['timeouts']} timeouts")
    return res


# ------------------------------------------------------------------------------------------ failure cards

def _register_failures() -> None:
    """tt-cli failure cards for the sim's own errors (the rest fall through to the generic card)."""
    try:
        from tt_robotics_sim.control import Unsupported
        from tt_robotics_sim.task import TaskError
    except ImportError:
        return

    def unsupported(e, job):
        return {"cause": str(e), "consequence": "Nothing was run.",
                "actions": [failures.action(e.next_step, "link")]}

    def task_error(e, job):
        sid = getattr(job, "skill_id", None)
        return {"cause": f"The task spec is not valid: {e}",
                "consequence": "The robot step did not start; nothing was written.",
                "actions": [failures.action("Check the task", "command",
                                            failures.commands.render("task check", sid)["command"] if sid else None)]}

    failures.register(Unsupported, unsupported)
    failures.register(TaskError, task_error)


_register_failures()
