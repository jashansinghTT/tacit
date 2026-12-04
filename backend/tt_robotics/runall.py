# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`POST /api/skills/{id}/run` (DECISIONS 29): one `run` job that takes a skill through its remaining
steps (the skill from its video, the task check, a dataset, training, evaluation), each as its own child
job started through the same endpoint its step's button and its CLI verb use.

The parent's stages are those steps (each with its child's `job_id` and command once it starts), and its
log carries the children's lines, indented, so the UI and `tt-robotics run` show one log. Cancelling the run
cancels the child that is running; a child that fails stops the run with a card that says which step
failed, why, and how to resume from it (`tt tacit run <skill> --from <step>`).
"""
from __future__ import annotations

import asyncio

import httpx

from . import commands, failures, jobs
from .storage import load_skill

PRESETS = ("quick", "realistic")
KEYS = ("skill", "task", "dataset", "train", "eval")
LABELS = {"skill": "Turn the video into a skill", "task": "Check the task", "dataset": "Build a dataset",
          "train": "Train a policy", "eval": "Evaluate against the scripted expert"}
CHECK_EPISODES = 20
POLL_S = 0.25


class RunError(ValueError):
    """The run cannot start: an HTTP status, an error code and a message."""

    def __init__(self, status: int, code: str, message: str, detail: dict | None = None):
        super().__init__(message)
        self.status, self.code, self.detail = status, code, detail or {}


class StepFailed(RuntimeError):
    """A step of the run did not finish; `card` holds the failure card's fields (not its evidence)."""

    def __init__(self, message: str, card: dict):
        super().__init__(message)
        self.card = card


failures.register(StepFailed, lambda e, job: e.card)


def command(skill_id: str, preset: str = "realistic", from_key: str | None = None) -> dict:
    """`tt tacit run <skill> --preset P [--from STEP]`: the command the run job is."""
    return commands.render("run", skill_id, preset=preset, **{"from": from_key})


def first_remaining(steps: list[dict]) -> str | None:
    """The first of the run's steps that is not done (None when every one is: run them again)."""
    by_key = {s["key"]: s for s in steps}
    return next((k for k in KEYS if (by_key.get(k) or {}).get("status") != "done"), None)


def run_all(skill_id: str, steps: list[dict]) -> dict:
    """The skill step's `run_all`: the command and the call for "Run remaining steps"."""
    frm = first_remaining(steps)
    frm = None if frm == "skill" else frm   # an unprocessed skill: the default run starts with it anyway
    return {**command(skill_id, "realistic", frm),
            "run": {"method": "POST", "path": f"/api/skills/{skill_id}/run", "params": {"preset": "realistic", "from": frm}}}


def _inputs(skill_id: str, from_key: str) -> dict:
    """What a run starting at `from_key` takes from earlier steps: the newest dataset, the newest trained run."""
    from .steps import robot_state

    if from_key not in ("train", "eval"):
        return {}
    st = robot_state(skill_id).get(from_key) or {}
    args = (st.get("cli") or {}).get("args") or []
    if not args:
        need = "Build a dataset first" if from_key == "train" else "Train a policy first"
        raise RunError(409, "not_ready", f"cannot start at {from_key}: {st.get('summary') or need}",
                       {"from": from_key, "next_step": command(skill_id, from_key="dataset" if from_key == "train" else "train")["command"]})
    return {"dataset_id": args[0]} if from_key == "train" else {"run_id": args[0]}


def start(skill_id: str, preset: str | None = None, from_key: str | None = None) -> jobs.Job:
    """Create and start the run job, or raise RunError (unknown skill, bad params, a run already going)."""
    skill = load_skill(skill_id)
    if not skill:
        raise RunError(404, "not_found", f"no skill {skill_id}")
    preset = preset or "realistic"
    if preset not in PRESETS:
        raise RunError(400, "bad_request", f"preset must be one of {', '.join(PRESETS)}, got {preset!r}")
    if from_key is not None and from_key not in KEYS:
        raise RunError(400, "bad_request", f"from must be one of {', '.join(KEYS)} or null, got {from_key!r}")
    if (busy := jobs.active_for(skill_id, "run")) is not None:
        raise RunError(409, "busy", f"a run is already going for {skill_id}: {busy.id}",
                       {"job_id": busy.id, "follow": commands.logs(busy.id)["command"]})
    inputs = _inputs(skill_id, from_key) if from_key else {}
    start_at = from_key or ("task" if skill.get("status") == "ready" else "skill")
    pending = {"skill": commands.skill_process(skill_id), "task": commands.render("task check", skill_id),
               "dataset": commands.render("dataset build", skill_id, preset=preset)}
    stages = [{"name": k, "label": LABELS[k], "cli": pending.get(k),
               "status": "skipped" if KEYS.index(k) < KEYS.index(start_at) else "pending"} for k in KEYS]
    job = jobs.create("run", skill_id, stages, cli=command(skill_id, preset, from_key))
    for s in job.stages:
        s["job_id"] = None
    jobs.run(job, lambda j: _run(j, skill_id, preset, start_at, inputs))
    return job


# ------------------------------------------------------------------------------------------- the job
async def _post(path: str, body: dict | None) -> tuple[int, dict]:
    """Start a step through the app's own endpoint, in process (the same route the step's button calls)."""
    from .app import _hosts, app

    host = "127.0.0.1" if "127.0.0.1" in _hosts or "*" in _hosts else _hosts[0].lstrip("*.")   # past TrustedHost
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=f"http://{host}", timeout=None) as c:
        r = await c.post(path, json=body or {})
    try:
        data = r.json()
    except ValueError:
        data = {}
    return r.status_code, data if isinstance(data, dict) else {}


def _resume(skill_id: str, preset: str, key: str) -> dict:
    return failures.action(f"Run the rest again from “{LABELS[key]}”", "retry", command(skill_id, preset, key)["command"])


def _later(key: str) -> str:
    rest = [LABELS[k] for k in KEYS[KEYS.index(key) + 1:]]
    if not rest:
        return f"The run stopped at “{LABELS[key]}”."
    return f"The run stopped at “{LABELS[key]}”; {', '.join(rest)} did not run."


async def _step(job: jobs.Job, skill_id: str, preset: str, key: str, path: str, body: dict | None,
                finish: bool = True) -> tuple[dict, dict]:
    """Start one step as its own job and follow it to the end: its lines go into the run's log, its
    progress into the run's stage. Returns (the start response, the child's final snapshot)."""
    job.start_stage(key)
    status, res = await _post(path, body)
    if status >= 400 or not res.get("job_id"):
        e = res.get("error") or {}
        raise StepFailed(f"{LABELS[key]} could not start: {e.get('message') or f'HTTP {status}'}", {
            "cause": f"{LABELS[key]} could not start: {e.get('message') or f'HTTP {status}'}",
            "detail": str((e.get("detail") or {}).get("next_step") or ""),
            "consequence": _later(key), "actions": [_resume(skill_id, preset, key)]})
    cid = res["job_id"]
    child = jobs.JOBS.get(cid)
    stage = job._stage(key)
    stage["job_id"] = cid
    stage["cli"] = (child.cli if child else None) or stage.get("cli")
    job.log(f"  job {cid}" + (f": {stage['cli']}" if stage.get("cli") else ""))
    job.emit()
    after = 0
    try:
        while True:
            snap = jobs.get(cid) or {}
            lines, after = jobs.read_log(cid, after) or ([], after)
            for ln in lines:
                job.log(f"  {ln['text']}", ln.get("level", "info"))
            if snap.get("status") in jobs.TERMINAL:
                break
            job.stage_progress(float(snap.get("progress") or 0.0))
            await asyncio.sleep(POLL_S)
    except asyncio.CancelledError:
        jobs.cancel(cid)   # cancelling the run stops the step it is on
        raise
    if snap["status"] == "cancelled":
        raise jobs.Cancelled(f"{LABELS[key]} ({cid}) was cancelled")
    if snap["status"] == "failed":
        e = snap.get("error") or {}
        own = [a for a in e.get("actions") or [] if a.get("kind") not in ("retry", "log")]
        raise StepFailed(f"{LABELS[key]} failed ({cid}): {e.get('cause') or 'see its log'}", {
            "cause": f"{LABELS[key]} failed: {e.get('cause') or 'see its log'}",
            "detail": e.get("detail") or e.get("evidence") or "",
            "consequence": _later(key),
            "actions": own + [failures.action("Read that step's log", "log", commands.logs(cid, follow=False)["command"]),
                              _resume(skill_id, preset, key)]})
    if finish:
        job.finish_stage(key, cid)
    return res, snap


async def _run(job: jobs.Job, skill_id: str, preset: str, start_at: str, inputs: dict) -> dict:
    out: dict = {"skill_id": skill_id, "preset": preset, "from": start_at, "jobs": {}}
    todo = KEYS[KEYS.index(start_at):]
    if "skill" in todo:
        res, _ = await _step(job, skill_id, preset, "skill", f"/api/skills/{skill_id}/process", None)
        out["jobs"]["skill"] = res["job_id"]
    if "task" in todo:
        res, snap = await _step(job, skill_id, preset, "task", f"/api/v2/robot/{skill_id}/task/check", {"episodes": CHECK_EPISODES},
                                finish=False)
        out["jobs"]["task"], check = res["job_id"], snap.get("result") or {}
        out["task_check"] = check
        job.finish_stage("task", res["job_id"] if check.get("ok", True) else "the scripted expert cannot do it",
                         status="done" if check.get("ok", True) else "failed")
        if not check.get("ok", True):
            raise StepFailed("The scripted expert cannot do this task", {
                "cause": "The scripted expert cannot do this task", "detail": check.get("reason") or "",
                "consequence": "No dataset was built: a policy cannot learn what its teacher cannot do.",
                "actions": [failures.action("See the task and its check", "command", commands.render("task init", skill_id)["command"]),
                            failures.action("Edit the skill's steps, then run again", "retry", command(skill_id, preset)["command"])]})
    ds = inputs.get("dataset_id")
    if "dataset" in todo:
        res, _ = await _step(job, skill_id, preset, "dataset", f"/api/v2/robot/{skill_id}/datasets", {"preset": preset})
        out["jobs"]["dataset"], ds = res["job_id"], res.get("dataset_id")
    run_id = inputs.get("run_id")
    if "train" in todo:
        res, _ = await _step(job, skill_id, preset, "train", f"/api/v2/robot/datasets/{ds}/train", {"preset": preset})
        out["jobs"]["train"], run_id = res["job_id"], res.get("run_id")
    res, _ = await _step(job, skill_id, preset, "eval", "/api/v2/robot/evals",
                         {"skill_id": skill_id, "target": run_id, "preset": preset, "baseline": "scripted"})
    out["jobs"]["eval"] = res["job_id"]
    out.update(dataset_id=ds, run_id=run_id, eval_id=res.get("eval_id"))
    job.log("Next: " + " · ".join(c for c in (commands.render("export", ds, format="lerobot")["command"] if ds else None,
                                              commands.render("deploy", run_id)["command"] if run_id else None) if c))
    return out
