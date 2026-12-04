# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""A failed job as a tt-cli failure card (CONTRACT 2): the cause in one line, the detail, one line of
evidence, the consequence (what did not happen because of it) and what to try next. Never a log dump:
the full log stays at `log_path`.

    {"cause": "VGGT-1B on chip 0 is not answering", "detail": "...", "evidence": "...",
     "consequence": "The 3D check did not run; the skill keeps its last verification.",
     "actions": [{"label": "...", "kind": "command"|"retry"|"log"|"link", "command": "tt ..."}],
     "log_path": "/home/.../data/jobs/job_1a2b.jsonl"}

Other modules add their own exceptions with `register(ExcType, fn)`; `fn(exc, job) -> dict | None`
returns the fields it knows (anything missing is filled in) or None to fall through.
"""
from __future__ import annotations

import traceback
from typing import Any, Callable

from . import commands

_CLASSIFIERS: list[tuple[type[BaseException], Callable[[BaseException, Any], dict | None]]] = []


def register(exc_type: type[BaseException], fn: Callable[[BaseException, Any], dict | None]) -> None:
    _CLASSIFIERS.insert(0, (exc_type, fn))


def action(label: str, kind: str, command: str | None = None, href: str | None = None) -> dict:
    out = {"label": label, "kind": kind}
    if command:
        out["command"] = command
    if href:
        out["href"] = href
    return out


def _first_line(text: str, limit: int = 240) -> str:
    line = (text or "").strip().splitlines()[0] if (text or "").strip() else ""
    return line[:limit]


def _evidence(exc: BaseException, log_line: int | None = None) -> str:
    """One line of evidence: the error as the job's log has it, with that line's number. Without a log line
    (a classification outside a job), the code location instead."""
    msg = f"{type(exc).__name__}: {_first_line(str(exc)) or type(exc).__name__}"
    if log_line is not None:
        return f"log line {log_line}: {msg}"
    tb = traceback.extract_tb(exc.__traceback__) if exc.__traceback__ else []
    where = f"{tb[-1].filename.rsplit('/', 1)[-1]}:{tb[-1].lineno} in {tb[-1].name}" if tb else ""
    return msg + (f" ({where})" if where else "")


def _stage_label(job: Any) -> str:
    if not job or not getattr(job, "stage", ""):
        return ""
    st = job._stage(job.stage)
    return st.get("label") or job.stage


def _consequence(job: Any) -> str:
    stage = _stage_label(job)
    after = [s for s in (job.stages if job else []) if s.get("status") == "pending"]
    if stage and after:
        return f"The job stopped at “{stage}”; the {len(after)} stage{'s' if len(after) != 1 else ''} after it did not run."
    if stage:
        return f"The job stopped at “{stage}”."
    return "The job did not finish."


def _model_unavailable(exc: BaseException, job: Any) -> dict:
    ep = getattr(exc, "endpoint", None)
    name, chip = (ep.name, ep.chip) if ep else ("A model", "?")
    return {"cause": f"{name} on chip {chip} is not answering",
            "detail": getattr(exc, "why", "") or str(exc),
            "actions": [action("See what each chip serves", "command", commands.status()["command"]),
                        action("List the running models", "command", commands.render_tt("model", "ps")["command"])]}


def _sim_unavailable(exc: BaseException, job: Any) -> dict:
    return {"cause": "The robot simulator is not available here",
            "detail": str(exc),
            "actions": [action("Install TT-Robotics with its robot extra", "command", "uv tool install 'tt-robotics[robot]'")]}


def _missing_file(exc: BaseException, job: Any) -> dict | None:
    name = str(getattr(exc, "filename", "") or exc)
    if name.endswith(".task"):
        return {"cause": "The MediaPipe hand and pose models are missing",
                "detail": f"Not found: {name}",
                "actions": [action("Fetch them", "command", commands.setup()["command"])]}
    if "ffmpeg" in name or "ffprobe" in name:
        return {"cause": "ffmpeg is not installed", "detail": "TT-Robotics decodes videos with ffmpeg.",
                "actions": [action("Install it", "command", "sudo apt install ffmpeg")]}
    return None


def _consent_required(exc: BaseException, job: Any) -> dict:
    """An export refused at its start (the consent gate, DECISIONS 30): only exports check consent, so nothing left."""
    sid = getattr(exc, "skill_id", "?")
    return {"cause": "The expert has not given consent to export their motion data",
            "detail": f"Skill {sid}: consent.motion_data is off. Exports of the skill, its datasets and its policies need it.",
            "consequence": "Nothing was exported.",
            "actions": [action("Record the expert's consent", "command", commands.render("skill consent", sid)["command"]),
                        action("Or through the API", "command", consent_fix(sid))]}


def consent_fix(skill_id: str) -> str:
    """The API call that records the expert's consent (the 409 `consent_required` and the failure card say it)."""
    return f'PATCH /api/skills/{skill_id} {{"consent": {{"motion_data": true}}}}'


def _injected(exc: BaseException, job: Any) -> dict:
    return {"cause": "injected fault (TT_ROBOTICS_FAULT)", "detail": str(exc),
            "actions": [action("Restart the app without TT_ROBOTICS_FAULT", "command", "unset TT_ROBOTICS_FAULT")]}


def classify(exc: BaseException, job: Any = None, log_path: str | None = None, *, log_line: int | None = None,
             traceback_path: str | None = None) -> dict:
    """The failure card for `exc`, raised while `job` ran (its error is line `log_line` of the job's log)."""
    from .models.base import ModelUnavailable
    from .people import ConsentRequired
    found: dict | None = None
    builtin = [(ModelUnavailable, _model_unavailable), (FileNotFoundError, _missing_file), (ConsentRequired, _consent_required)]
    if type(exc).__name__ == "InjectedFault":
        builtin.insert(0, (type(exc), _injected))
    for exc_type, fn in _CLASSIFIERS + builtin:
        if isinstance(exc, exc_type):
            found = fn(exc, job)
            if found:
                break
    if found is None and type(exc).__name__ == "SimUnavailable":
        found = _sim_unavailable(exc, job)
    found = found or {"cause": _first_line(str(exc)) or f"{type(exc).__name__} in {_stage_label(job) or 'the job'}",
                      "detail": str(exc) if len(str(exc)) > 240 or "\n" in str(exc) else ""}
    out = card(job, log_path=log_path, evidence=_evidence(exc, log_line), **found)
    out.update(log_line=log_line, traceback_path=traceback_path)
    return out


def card(job: Any = None, *, cause: str, detail: str = "", evidence: str = "", consequence: str | None = None,
         actions: list[dict] | None = None, log_path: str | None = None) -> dict:
    """Fill a failure card: the job's own retry and log commands always come last."""
    acts = list(actions or [])
    if job is not None:
        if getattr(job, "cli", None):
            acts.append(action("Run it again", "retry", job.cli))
        acts.append(action("Read the log", "log", commands.logs(job.id, follow=False)["command"]))
    return {"cause": cause, "detail": detail, "evidence": evidence,
            "consequence": consequence if consequence is not None else _consequence(job),
            "actions": acts, "log_path": log_path}


INTERRUPTED = "Interrupted: the app stopped while this job ran; run its command again"


def interrupted(job_id: str, cli: str | None, stage: str, log_path: str | None, *, stages: list[dict] | None = None,
                log_line: int | None = None) -> dict:
    """For a job that was running when the app stopped: the stage it was in did not finish and the ones after it
    did not run. ``log_line`` is the line startup added to its log (the evidence)."""
    stages = stages or []
    label = next((s.get("label") or s.get("name") for s in stages if s.get("name") == stage), None) or stage
    after = [s.get("label") or s.get("name") for s in stages if s.get("status") == "pending"]
    if label:
        consequence = f"“{label}” did not finish" + (f"; {', '.join(after)} did not run." if after else ".")
    else:
        consequence = "The job did not finish" + (f"; {', '.join(after)} did not run." if after else ".")
    acts = [action("Run it again", "retry", cli)] if cli else []
    acts.append(action("Read the log", "log", commands.logs(job_id, follow=False)["command"]))
    return {"cause": "The app stopped while this job ran", "detail": "TT-Robotics was restarted or stopped mid-job.",
            "evidence": f"log line {log_line}: {INTERRUPTED}" if log_line else (f"last stage: {label}" if label else ""),
            "consequence": consequence, "actions": acts, "log_path": log_path, "log_line": log_line}
