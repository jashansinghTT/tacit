# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Pipeline steps for the UI's step panels and the CLI (CONTRACT 2): `GET /api/pipeline` (the box) and
`GET /api/skills/{id}/pipeline` (one skill, video to deployed policy).

Each step: `{key, title, description, command, argv, runs_on, status, job_id, summary, run, logs_command,
cancel_command}`. `command` comes from `tt_robotics.commands`, so the UI shows exactly what the CLI runs.
`status` is one of idle, queued, running, done, failed, cancelled, skipped.

The robot steps' state comes from the robot card's `tt_robotics.robot.api.pipeline_state(skill_id)`
(CONTRACT 2c); until that module exists, a stub reports them idle.
"""
from __future__ import annotations

import importlib
import importlib.util
import logging
from pathlib import Path

from . import commands, jobs, recipes, runall
from .storage import load_skill

log = logging.getLogger("tt_robotics.steps")
ROBOT_KEYS = ("task", "dataset", "train", "eval", "export", "deploy")

ROBOT_TEXT = {
    "task": ("Check the task", "Turn the skill's robot program into a simulated task and check that the scripted expert can do it."),
    "dataset": ("Build a dataset", "Generate demonstrations in simulation (MuJoCo, on the CPU) and write them as a LeRobot dataset."),
    "train": ("Train a policy", "Train a policy on the dataset on the CPU, several seeds, validated on held-out episodes."),
    "eval": ("Evaluate", "Run the policy on test episodes, in distribution and held out, with 95% intervals."),
    "export": ("Export", "Write the dataset or the policy for other tools: LeRobot, ROS 2 MCAP or ONNX."),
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
    """What `tt-robotics setup` has fetched, against assets.lock.json: the two MediaPipe models and the cut sample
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


BOARD_STATUS = {"ready": "done", "booting": "running", "blocked": "failed", "absent": "idle"}
BOARD_TTL = 4.0
_board_cache: dict = {"at": 0.0, "data": None}


def requested_groups(recipe: dict) -> set[str]:
    """The recipe's groups someone asked for: all of them once `demo up` ran in this home (run/state.json names the
    recipe until `demo down`), else the reference stack's instances `serve --stack` started (run/stacks/<name>.json).
    A group nobody asked for is not down when it does not serve: it was never started (tacit#9)."""
    from . import stack
    st = stack.read_state()
    if st.get("recipe"):
        return {g["name"] for g in recipe.get("groups", [])}
    out = set(st.get("groups") or {})
    if recipe.get("stack"):
        from .robotics import stacks
        try:
            out |= set(stacks.read_record(stacks.load(recipe.get("stack_path") or recipe["stack"])).get("started") or {})
        except (stacks.StackError, OSError):
            pass
    return out


def _serve_step(group: dict, row: dict, requested: bool = True) -> dict:
    """A group's serve step from its board row (ready, booting, blocked, absent; ttcli.md D9). A group nobody asked
    for (`requested` false) that does not serve is idle and "Not started", whatever holds its chips."""
    target = recipes.serve_target(group)
    profile = group.get("profile")
    cli = commands.render_tt("serve", target, device_id=group["chips"], port=group["port"],
                             profile=profile if profile and profile != "default" else None, detach=True)
    members = row.get("members") or []
    up = sum(1 for m in members if m.get("ready"))
    state = row.get("state", "absent")
    status = BOARD_STATUS.get(state, "idle")
    summary = {"ready": f"{up} of {len(members)} answering", "booting": f"Booting · {up} of {len(members)} answering",
               "blocked": f"Blocked: {row.get('blocked_by', '')}", "absent": "Not serving"}.get(state, state)
    if not requested and state in ("absent", "blocked"):
        status = "idle"
        summary = "Not started" + (f" · chip {group['chips']} runs {row['held_by']}" if row.get("held_by")
                                   else f" · {row['blocked_by']}" if row.get("blocked_by") else "")
    if group.get("optional"):
        summary += " · optional"
    names = ", ".join(m["model"] for m in group["members"])
    out = step("serve", f"Serve {group.get('title', group['name']).lower()}", f"{names} on chip {group['chips']}.", cli,
               runs_on=f"chip:{group['chips']}" if len(group["chip_list"]) == 1 else f"chips:{group['chips']}",
               status=status, summary=summary, group=group["name"], bundle=group["bundle"],
               state=state, optional=bool(group.get("optional")), requested=requested, held_by=row.get("held_by"))
    out["logs_command"] = commands.render_tt("model", "logs", target, follow=True)["command"]
    out["cancel_command"] = commands.render_tt("model", "stop", target)["command"]
    return out


async def _board(recipe: dict) -> dict:
    """The board (docker plus the models' health), cached for a few seconds: the UI polls this page."""
    import asyncio
    import time

    from . import board
    from . import stack
    if _board_cache["data"] is None or time.monotonic() - _board_cache["at"] > BOARD_TTL:
        _board_cache["data"] = await asyncio.to_thread(board.read, recipe, None, stack.read_state())
        _board_cache["at"] = time.monotonic()
    return _board_cache["data"]


async def box_steps() -> list[dict]:
    recipe = recipes.load()
    rows = {g["name"]: g for g in (await _board(recipe))["groups"]}
    asked = requested_groups(recipe)
    return [_setup_step()] + [_serve_step(g, rows.get(g["name"], {}), g["name"] in asked) for g in recipe.get("groups", [])]


# ------------------------------------------------------------------------------------------ skill
WRITTEN_WITHOUT_LLM = ("Written without the language model (it did not answer): the steps are the timeline's drafts and the "
                       "title is a placeholder. Run step 01 again when the model answers.")


def _skill_step(skill: dict) -> dict:
    sid = skill["id"]
    job = jobs.latest_for(sid, "process")
    if job:
        status = _JOB_STATUS.get(job["status"], "idle")
    else:
        status = "done" if skill.get("status") == "ready" else "idle"
    if skill.get("status") == "ready":
        ver = (skill.get("verification") or {}).get("status", "pending")
        summary = (WRITTEN_WITHOUT_LLM if "llm" in (skill.get("written_without") or [])   # DECISIONS 40
                   else f"{len(skill.get('steps', []))} steps · 3D check {ver}")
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
    from .config import endpoints
    e = endpoints()
    used = sorted({e["hamer"].chip, e["llm"].chip, e["tts"].chip})
    return step("skill", "Turn the video into a skill",
                f"Hands, gaze and parts on chip {e['hamer'].chip}, the steps and the why on chip {e['llm'].chip}, "
                f"narration on chip {e['tts'].chip}.",
                commands.skill_process(sid), runs_on=f"chips:{used[0]}-{used[-1]}", status=status, job_id=job["id"] if job else None,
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
        if importlib.util.find_spec("tt_robotics.robot.api") is None:
            return _robot_stub(skill_id)
        api = importlib.import_module("tt_robotics.robot.api")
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
    out = [_skill_step(skill)] + [_robot_step(k, state.get(k) or {}) for k in ROBOT_KEYS]
    out[0]["run_all"] = runall.run_all(skill_id, out)   # "Run remaining steps": one job, the command `tt-robotics run` is
    return out


# ---------------------------------------------------------------------------------------- preview
STEP_VERBS = {"setup": "setup", "ingest": "skill ingest", "audit": "audit run", "skill": "skill process", "task": "task check", "dataset": "dataset build", "train": "train",
              "eval": "eval", "export": "export", "deploy": "deploy"}


class PreviewError(ValueError):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code = status, code


LIVE_NOTE = "live capture runs in the browser; the CLI ingests a recorded file"


def _file_name(v) -> str | None:
    r"""A file the browser picked, as the CLI would name it: the file name alone (browsers say C:\fakepath\name)."""
    return str(v or "").replace("\\", "/").rsplit("/", 1)[-1] or None


def _ingest(params: dict) -> dict:
    """New skill (DECISIONS 32): the `skill ingest` that makes the same skill from a recorded file. A sample
    renders the path `tt-robotics setup` stored it at; an upload, the file's name; live capture has no CLI form."""
    from .config import SAMPLES
    from .seed import samples

    source = params.get("source") or "upload"
    if source == "live":
        return {"command": None, "argv": None, "unrendered": [], "missing": [], "note": LIVE_NOTE}
    if source == "sample":
        sample = next((x for x in samples() if x.get("id") == params.get("sample_id")), None)
        if sample is None:
            raise PreviewError(404, "not_found", f"no sample {params.get('sample_id')!r}")
        video = str(SAMPLES / Path(sample.get("video") or "").name)
    elif source == "upload":
        video = _file_name(params.get("video"))
    else:
        raise PreviewError(400, "bad_request", f"source must be upload, sample or live, got {source!r}")
    expert = str(params.get("expert") or "").strip() or None
    return commands.from_params("skill ingest", {"video": video, "title": str(params.get("title") or "").strip() or None,
                                                 "expert": expert, "consent": bool(params.get("consent"))})


def preview(skill_id: str | None, key: str, params: dict) -> dict:
    """`POST /api/pipeline/preview` (DECISIONS 25): the command a step would run with edited params, rendered
    by `tt_robotics.commands` like every other command; unedited params give the step's own command."""
    verb = STEP_VERBS.get(key)
    if verb is None:
        raise PreviewError(400, "bad_request", f"no step {key!r}; steps: {', '.join(STEP_VERBS)}")
    if key == "setup":
        return commands.from_params(verb, params)
    if key == "ingest":
        return _ingest(params)
    if not skill_id:
        raise PreviewError(400, "bad_request", f"step {key!r} needs a skill_id")
    if not load_skill(skill_id):
        raise PreviewError(404, "not_found", f"no skill {skill_id}")
    if key == "skill":
        return commands.from_params(verb, {"skill_id": skill_id, **params})
    if key == "audit":   # Skill -> Audit: the worker's recorded run against this skill (commands.audit_run)
        return commands.from_params(verb, {"skill_id": skill_id, "video": _file_name(params.get("video")),
                                           "worker": str(params.get("worker") or "").strip() or None})
    st = robot_state(skill_id).get(key) or {}
    cli, run = st.get("cli") or {}, st.get("run") or {}
    flags = commands.GRAMMAR[verb]["flags"]
    keep = {name for name, flag in flags.items() if flag.replace("_", "-") in {k.replace("_", "-") for k in (cli.get("opts") or {})}}
    return commands.from_params(verb, {"skill_id": skill_id, **params}, args=cli.get("args") or [],
                                defaults=run.get("params") or {}, keep=keep)
