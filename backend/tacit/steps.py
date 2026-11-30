"""Pipeline steps for the UI's step panels and the CLI (CONTRACT 2): `GET /api/pipeline` (the box) and
`GET /api/skills/{id}/pipeline` (one skill, video to deployed policy).

Each step: `{key, title, description, command, argv, runs_on, status, job_id, summary, run, logs_command,
cancel_command}`. `command` comes from `tacit.commands`, so the UI shows exactly what the CLI runs.
`status` is one of idle, queued, running, done, failed, cancelled, skipped.

The robot steps' state comes from the robot card's `tacit.robot.api.pipeline_state(skill_id)`
(CONTRACT 2c); until that module exists, a stub reports them idle.
"""
from __future__ import annotations

import importlib
import importlib.util
import logging
from pathlib import Path

from . import commands, jobs, recipes
from .storage import load_skill

log = logging.getLogger("tacit.steps")
ROBOT_KEYS = ("task", "dataset", "train", "eval", "export", "deploy")

ROBOT_TEXT = {
    "task": ("Check the task", "Turn the skill's robot program into a simulated task and check that the scripted expert can do it."),
    "dataset": ("Build a dataset", "Generate demonstrations in simulation (MuJoCo, on the CPU) and write them as a LeRobot dataset."),
    "train": ("Train a policy", "Train a policy on the dataset on the CPU, several seeds, validated on held-out episodes."),
    "eval": ("Evaluate", "Run the policy on test episodes, in distribution and held out, with 95% intervals."),
    "export": ("Export", "Write the dataset or the policy for other tools: LeRobot, GR00T, MCAP or ONNX."),
    "deploy": ("Deploy", "Serve the policy, check it answers like it did in training, and soak it."),
}

_JOB_STATUS = {"queued": "queued", "running": "running", "cancelling": "running", "done": "done", "failed": "failed",
               "cancelled": "cancelled"}


def step(key: str, title: str, description: str, cli: dict | None, *, runs_on: str, status: str = "idle",
         job_id: str | None = None, summary: str = "", run: dict | None = None, **extra) -> dict:
    return {"key": key, "title": title, "description": description,
            "command": cli["command"] if cli else None, "argv": cli["argv"] if cli else None,
            "runs_on": runs_on, "status": status, "job_id": job_id, "summary": summary, "run": run,
            "logs_command": commands.logs(job_id)["command"] if job_id else None,
            "cancel_command": commands.cancel(job_id)["command"] if job_id else None, **extra}


# ------------------------------------------------------------------------------------------- box
def setup_state(data: Path | None = None, lock: dict | None = None) -> dict:
    """What `tacit setup` has fetched, against assets.lock.json: the two MediaPipe models and the cut sample
    videos. Done means the models and every required sample are present; optional samples may be skipped."""
    from . import assets, config
    data = data or config.DATA
    models = [(data / "models" / n).exists() for n in ("hand_landmarker.task", "pose_landmarker_full.task")]
    try:
        samples = [a for a in (lock or assets.lock())["assets"] if a["kind"] == "sample"]
    except (OSError, ValueError, KeyError):
        samples = []
    have = [a for a in samples if (data / a["cut"]["video"]).is_file()]
    skipped = [a for a in samples if a.get("optional") and a not in have]
    done = all(models) and all(a in have for a in samples if not a.get("optional"))
    parts = ["MediaPipe models present" if all(models) else f"MediaPipe models missing ({models.count(False)} of 2)"]
    if not have:
        parts.append("sample videos not fetched")
    else:
        parts.append(f"{len(have)} of {len(samples)} sample videos" + (f" ({len(skipped)} optional skipped)" if skipped else ""))
    return {"done": done, "summary": " · ".join(parts)}


def _setup_step() -> dict:
    st = setup_state()
    return step("setup", "Fetch models and samples", "Download the MediaPipe hand and pose models and the sample videos, "
                "checked against their recorded sha256.", commands.setup(), runs_on="cpu",
                status="done" if st["done"] else "idle", summary=st["summary"])


def _serve_step(group: dict, healthy: dict[str, bool]) -> dict:
    target = recipes.serve_target(group)
    profile = group.get("profile")
    cli = commands.render_tt("serve", target, device_id=group["chips"], port=group["port"],
                             profile=profile if profile and profile != "default" else None, detach=True)
    members = group["members"]
    up = sum(1 for m in members if healthy.get(m["key"]))
    status = "done" if up == len(members) else "running" if up else "idle"
    names = ", ".join(m["model"] for m in members)
    summary = f"{up} of {len(members)} answering" if up else "Not serving"
    out = step("serve", f"Serve {group.get('title', group['name']).lower()}", f"{names} on chip {group['chips']}.", cli,
               runs_on=f"chip:{group['chips']}" if len(group["chip_list"]) == 1 else f"chips:{group['chips']}",
               status=status, summary=summary, group=group["name"], bundle=group["bundle"])
    out["logs_command"] = commands.render_tt("model", "logs", target, follow=True)["command"]
    out["cancel_command"] = commands.render_tt("model", "stop", target)["command"]
    return out


async def box_steps() -> list[dict]:
    from .box import box_status
    st = await box_status()
    healthy = {m["key"]: m["healthy"] for chip in st["chips"] for m in chip["models"]}
    return [_setup_step()] + [_serve_step(g, healthy) for g in recipes.load().get("groups", [])]


# ------------------------------------------------------------------------------------------ skill
def _skill_step(skill: dict) -> dict:
    sid = skill["id"]
    job = jobs.latest_for(sid, "process")
    if job:
        status = _JOB_STATUS.get(job["status"], "idle")
    else:
        status = "done" if skill.get("status") == "ready" else "idle"
    if skill.get("status") == "ready":
        ver = (skill.get("verification") or {}).get("status", "pending")
        summary = f"{len(skill.get('steps', []))} steps · 3D check {ver}"
    elif job and job["status"] in jobs.ACTIVE:
        cur = next((s for s in job["stages"] if s["name"] == job.get("stage")), None)
        summary = cur["label"] if cur else "Queued"
    elif job and job["status"] == "failed":
        summary = (job.get("error") or {}).get("cause", "Failed")
    elif job and job["status"] == "cancelled":
        cur = next((s for s in job["stages"] if s["status"] == "cancelled"), None)
        summary = f"Cancelled during “{cur['label']}”" if cur else "Cancelled"
    else:
        summary = "Not processed yet"
    return step("skill", "Turn the video into a skill",
                "Hands, gaze and parts on chip 0, the steps and the why on chip 2, narration on chip 1.",
                commands.skill_process(sid), runs_on="chips:0-2", status=status, job_id=job["id"] if job else None,
                summary=summary, run={"method": "POST", "path": f"/api/skills/{sid}/process", "params": {}})


def _robot_stub(skill_id: str) -> dict[str, dict]:
    """Until the robot card's `pipeline_state` lands: the commands, nothing to run."""
    cli = {"task": {"verb": "task check", "args": [skill_id]},
           "dataset": {"verb": "dataset build", "args": [skill_id], "opts": {"preset": "realistic"}}}
    return {k: {"status": "idle", "job_id": None, "summary": "Not available in this build yet", "runs_on": "cpu",
                "cli": cli.get(k), "run": None} for k in ROBOT_KEYS}


def _robot_failed(skill_id: str, e: Exception) -> dict[str, dict]:
    """The robot part could not say where this skill stands: show it on every robot step, keep the page."""
    cause = f"Robot state unavailable: {type(e).__name__}: {str(e).strip().splitlines()[0] if str(e).strip() else ''}".rstrip(": ")
    out = _robot_stub(skill_id)
    for st in out.values():
        st.update(status="failed", summary=cause[:240])
    return out


def robot_state(skill_id: str) -> dict[str, dict]:
    try:
        if importlib.util.find_spec("tacit.robot.api") is None:
            return _robot_stub(skill_id)
        api = importlib.import_module("tacit.robot.api")
        fn = getattr(api, "pipeline_state", None)
        return fn(skill_id) if fn else _robot_stub(skill_id)
    except Exception as e:  # noqa: BLE001 - a robot bug must not take the skill's pipeline page down
        log.exception("robot pipeline_state(%s) failed", skill_id)
        return _robot_failed(skill_id, e)


def _robot_step(key: str, st: dict) -> dict:
    title, description = ROBOT_TEXT[key]
    try:
        cli = st.get("cli")
        rendered = commands.render(cli["verb"], *cli.get("args", []), **cli.get("opts", {})) if cli else None
    except Exception as e:  # noqa: BLE001 - a malformed step from the robot part
        log.exception("robot step %s: bad cli %r", key, st.get("cli"))
        return step(key, title, description, None, runs_on=st.get("runs_on") or "cpu", status="failed",
                    job_id=st.get("job_id"), summary=f"Robot step unavailable: {type(e).__name__}: {e}"[:240])
    return step(key, title, description, rendered, runs_on=st.get("runs_on") or "cpu", status=st.get("status") or "idle",
                job_id=st.get("job_id"), summary=st.get("summary") or "", run=st.get("run"))


def skill_steps(skill_id: str) -> list[dict] | None:
    skill = load_skill(skill_id)
    if not skill:
        return None
    state = robot_state(skill_id)
    return [_skill_step(skill)] + [_robot_step(k, state.get(k) or {}) for k in ROBOT_KEYS]
