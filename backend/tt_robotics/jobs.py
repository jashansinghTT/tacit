# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Background jobs (process, verify, train, evaluate, audit, and the robot v2 kinds), shared by the UI
and the CLI (CONTRACT 2).

A job has stages, progress, log lines and, when it fails, a tt-cli failure card. Every change is
pushed to `WS /ws/jobs/{id}` subscribers as a snapshot (the `GET /api/jobs/{id}` object); log lines,
stage changes, progress and errors are also pushed as typed events (`{"type": "log"|"step"|
"progress"|"error", ...}`). Snapshots go to the database; log lines go to `data/jobs/<id>.jsonl`.

Inside a job, records of the `tt-robotics` and `tt_robotics_sim` loggers land in its log, and code running in a
worker thread can stop early with `job.check_cancelled()` (or watch `job.cancel_event`).
"""
from __future__ import annotations

import asyncio
import contextlib
import contextvars
import json
import logging
import os
import shlex
import signal
import sys
import threading
import time
import traceback
from pathlib import Path
from typing import Awaitable, Callable

from sqlalchemy import literal_column

from . import failures
from .config import DATA
from .db import JobRow, now, select, session
from .storage import new_id

log = logging.getLogger("tt_robotics.jobs")

ACTIVE = ("queued", "running", "cancelling")
TERMINAL = ("done", "failed", "cancelled")
LOG_TAIL = 50
LOG_KEEP = 5000            # lines kept in memory per job; the file keeps them all
PROGRESS_LOG_EVERY = 2.0   # seconds between progress-detail log lines
PERSIST_EVERY = 1.0        # seconds between database writes for progress alone

STAGE_LABELS = {
    "decode": "Decode the video", "perceive": "Hands, gaze and parts", "steps": "Find the steps",
    "write": "Write steps, why and SOP", "verify": "3D check", "twin": "3D twin", "narrate": "Narration",
    "ready": "Ready", "align": "Align with the expert", "report": "Write the report",
    "demos": "Demonstrations", "train": "Train", "evaluate": "Evaluate",
}

_current: contextvars.ContextVar["Job | None"] = contextvars.ContextVar("tt_robotics_job", default=None)

# Test-only fault switch (DECISIONS 17): jobs of these kinds fail at their first stage. Read once when
# the app starts (`read_fault_env`); empty unless TT_ROBOTICS_FAULT was set then. `tt-robotics up` and tt never set it.
FAULT_KINDS: frozenset[str] = frozenset()


def read_fault_env() -> frozenset[str]:
    global FAULT_KINDS
    FAULT_KINDS = frozenset(k.strip() for k in os.environ.get("TT_ROBOTICS_FAULT", "").split(",") if k.strip())
    if FAULT_KINDS:
        log.warning("TT_ROBOTICS_FAULT is set: jobs of kind %s will fail on purpose", ", ".join(sorted(FAULT_KINDS)))
    return FAULT_KINDS


class InjectedFault(RuntimeError):
    """The failure TT_ROBOTICS_FAULT asks for, raised where a job starts its first stage."""


class Cancelled(Exception):
    """Raised by `Job.check_cancelled()` in code that runs off the event loop."""


def jobs_dir() -> Path:
    return DATA / "jobs"


def log_path(job_id: str) -> Path:
    return jobs_dir() / f"{job_id}.jsonl"


def traceback_path(job_id: str) -> Path:
    return jobs_dir() / f"{job_id}.traceback.txt"


class Job:
    def __init__(self, kind: str, skill_id: str | None, stages: list, cli: dict | None = None):
        self.id = new_id("job")
        self.kind = kind
        self.skill_id = skill_id
        self.status = "queued"
        self.progress = 0.0
        self.stage = ""
        self.stages = [_new_stage(s) for s in stages]
        self.error: dict | None = None
        self.result: dict = {}
        self.cli: str | None = (cli or {}).get("command")
        self.argv: list[str] | None = (cli or {}).get("argv")
        self.created = time.time()
        self.created_at = now()
        self.started_at: str | None = None
        self.finished_at: str | None = None
        self.lines: list[dict] = []
        self.cancel_event = threading.Event()
        self._n = 0
        self._subs: set[asyncio.Queue] = set()
        self._t_stage: float | None = None
        self._task: asyncio.Task | None = None
        self._started = False
        self._faulted = False
        self._loop: asyncio.AbstractEventLoop | None = None
        self._loop_thread: int | None = None
        self._last_progress_log = 0.0
        self._persisted_key: tuple | None = None
        self._persisted_at = 0.0

    def to_dict(self) -> dict:
        return {"id": self.id, "kind": self.kind, "skill_id": self.skill_id, "status": self.status,
                "progress": round(self.progress, 3), "stage": self.stage, "stages": self.stages,
                "error": self.error, "result": self.result, "cli": self.cli, "argv": self.argv,
                "log_tail": self.lines[-LOG_TAIL:], "created_at": self.created_at,
                "started_at": self.started_at, "finished_at": self.finished_at}

    @property
    def done(self) -> bool:
        return self.status in TERMINAL

    # threads -------------------------------------------------------------------
    def _off_loop(self) -> bool:
        return self._loop is not None and threading.get_ident() != self._loop_thread

    def check_cancelled(self) -> None:
        """Call from long loops (also in worker threads): stops the job once someone cancelled it."""
        if self.cancel_event.is_set():
            raise Cancelled(f"job {self.id} was cancelled")

    # log -----------------------------------------------------------------------
    def log(self, text: str, level: str = "info") -> None:
        """Log lines (`{n, t, level, text}`), kept, written to the job's file and pushed to subscribers.
        Text with several lines becomes several log lines."""
        for part in str(text).rstrip().splitlines() or [""]:
            if self._off_loop():
                self._loop.call_soon_threadsafe(self._append, part, level)
            else:
                self._append(part, level)

    def _append(self, text: str, level: str) -> None:
        self._n += 1
        line = {"n": self._n, "t": round(time.time(), 3), "level": level if level in ("info", "warn", "error") else "info",
                "text": text.rstrip()}
        self.lines.append(line)
        if len(self.lines) > LOG_KEEP:
            del self.lines[: len(self.lines) - LOG_KEEP]
        try:
            p = log_path(self.id)
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("a") as f:
                f.write(json.dumps(line) + "\n")
        except OSError:  # a full disk must not kill the job; the line is still in memory and pushed
            pass
        self._publish({"type": "log", **line})

    # progress -----------------------------------------------------------------
    def _stage(self, name: str) -> dict:
        for s in self.stages:
            if s["name"] == name:
                return s
        s = _new_stage(name)
        self.stages.append(s)
        return s

    def start_stage(self, name: str, models: list[str] | None = None, detail: str | None = None) -> None:
        if self._off_loop():
            self._loop.call_soon_threadsafe(self._start_stage, name, models, detail)
        else:
            self._start_stage(name, models, detail)
        self._maybe_fault()

    def _maybe_fault(self) -> None:
        """TT_ROBOTICS_FAULT: fail in the caller (the job's code, or its thread) once the first stage has started."""
        if self.kind in FAULT_KINDS and not self._faulted and not self.done:
            self._faulted = True
            raise InjectedFault(f"TT_ROBOTICS_FAULT={','.join(sorted(FAULT_KINDS))} was set when the app started: "
                                f"{self.kind} jobs fail at their first stage")

    def _start_stage(self, name: str, models: list[str] | None, detail: str | None) -> None:
        if self.done:
            return
        if self.stage:
            prev = self._stage(self.stage)
            if prev["status"] == "running":
                self.finish_stage(self.stage)
        s = self._stage(name)
        s["status"] = "running"
        if models:
            s["models"] = models
        if detail:
            s["detail"] = detail
        self.stage = name
        self._t_stage = time.perf_counter()
        self._update_progress()
        self.log(f"▸ {s['label']}" + (f" ({', '.join(models)})" if models else "") + (f": {detail}" if detail else ""))
        self._publish({"type": "step", "key": name, "state": "start", "label": s["label"], "detail": detail or ""})
        self.emit()

    def stage_progress(self, frac: float, detail: str | None = None, *, done: float | None = None,
                       total: float | None = None, unit: str | None = None) -> None:
        if self._off_loop():
            self._loop.call_soon_threadsafe(lambda: self.stage_progress(frac, detail, done=done, total=total, unit=unit))
            return
        if self.done or not self.stage:
            return
        s = self._stage(self.stage)
        s["progress"] = round(max(0.0, min(1.0, frac)), 3)
        if detail:
            changed = detail != s.get("detail")
            s["detail"] = detail
            t = time.monotonic()
            if changed and (t - self._last_progress_log >= PROGRESS_LOG_EVERY or s["progress"] >= 1.0):
                self._last_progress_log = t
                self.log(f"  {detail}")
        self._update_progress()
        if done is None or total is None:
            done, total, unit = s["progress"], 1, "fraction"
        self._publish({"type": "progress", "key": self.stage, "done": done, "total": total, "unit": unit or "count"})
        self.emit()

    def finish_stage(self, name: str, detail: str | None = None, status: str = "done") -> None:
        if self._off_loop():
            self._loop.call_soon_threadsafe(self.finish_stage, name, detail, status)
            return
        if self.done:
            return
        s = self._stage(name)
        s["status"] = status
        s["progress"] = 1.0
        if self._t_stage is not None and self.stage == name:
            s["ms"] = round((time.perf_counter() - self._t_stage) * 1000)
        if detail:
            s["detail"] = detail
        self._update_progress()
        secs = f" {s['ms'] / 1000:.1f}s" if s.get("ms") is not None else ""
        glyph = {"done": "✓", "skipped": "○", "failed": "✗"}.get(status, "·")
        self.log(f"{glyph} {s['label']}{secs}" + (f": {detail}" if detail else ""), "error" if status == "failed" else "info")
        self._publish({"type": "step", "key": name, "state": {"done": "done", "skipped": "skip", "failed": "fail"}.get(status, status),
                       "label": s["label"], "detail": detail or ""})
        self.emit()

    def _update_progress(self) -> None:
        n = len(self.stages) or 1
        done = sum(1.0 if s["status"] in ("done", "skipped") else s.get("progress", 0.0) if s["status"] == "running" else 0.0
                   for s in self.stages)
        self.progress = done / n

    # pub/sub -------------------------------------------------------------------
    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=500)
        self._subs.add(q)
        q.put_nowait(self.to_dict())
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subs.discard(q)

    def _publish(self, msg: dict) -> None:
        for q in list(self._subs):
            if q.full():
                try:
                    q.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            q.put_nowait(msg)

    def emit(self) -> None:
        """Push a snapshot. The database copy follows every state change, and progress at most once a
        second (live reads come from memory; a commit per frame made processing slower)."""
        self._publish(self.to_dict())
        key = (self.status, self.stage, tuple(s["status"] for s in self.stages))
        t = time.monotonic()
        if key != self._persisted_key or t - self._persisted_at >= PERSIST_EVERY:
            self._persisted_key, self._persisted_at = key, t
            _persist(self)


def _new_stage(s) -> dict:
    """A stage from its name, or from a dict with `name` and optionally `label` and `cli` (a `commands` result)."""
    if isinstance(s, str):
        s = {"name": s}
    out = {"name": s["name"], "label": s.get("label") or STAGE_LABELS.get(s["name"], s["name"].replace("_", " ").capitalize()),
           "status": s.get("status", "pending"), "cli": None}
    cli = s.get("cli")
    out["cli"] = cli["command"] if isinstance(cli, dict) else cli
    return out


def _persist(job: Job) -> None:
    try:
        with session() as s:
            row = s.get(JobRow, job.id) or JobRow(id=job.id, kind=job.kind, skill_id=job.skill_id, created_at=job.created_at)
            row.status, row.progress, row.stage = job.status, job.progress, job.stage
            row.error = (job.error or {}).get("cause") if isinstance(job.error, dict) else job.error
            row.payload = json.dumps(job.to_dict())
            if job.status in TERMINAL and not row.finished_at:
                row.finished_at = job.finished_at or now()
            s.add(row)
            s.commit()
    except Exception:  # noqa: BLE001 - progress persistence must never kill a job
        log.exception("persist job %s", job.id)


JOBS: dict[str, Job] = {}
_tasks: set[asyncio.Task] = set()
_lanes: dict[tuple[int, str], asyncio.Semaphore] = {}


def create(kind: str, skill_id: str | None, stages: list, cli: dict | None = None) -> Job:
    """A new queued job. `cli` is `commands.render(...)` for what this job does; stages are names or
    dicts (`{"name", "label", "cli"}`)."""
    job = Job(kind, skill_id, stages, cli)
    JOBS[job.id] = job
    _persist(job)
    return job


def _lane(name: str) -> asyncio.Semaphore:
    """One job at a time per lane (for example the CPU-heavy robot jobs), others wait as `queued`."""
    key = (id(asyncio.get_running_loop()), name)
    if key not in _lanes:
        _lanes[key] = asyncio.Semaphore(1)
    return _lanes[key]


def run(job: Job, fn: Callable[[Job], Awaitable[dict | None]], lane: str | None = None) -> Job:
    async def go():
        job._started = True
        job._loop, job._loop_thread = asyncio.get_running_loop(), threading.get_ident()
        token = _current.set(job)
        try:
            try:
                sem = _lane(lane) if lane else None
                if sem is not None and sem.locked():
                    job.log(f"Waiting: another {lane} job is running")
                async with sem if sem is not None else contextlib.nullcontext():
                    job.check_cancelled()
                    job.status = "running"
                    job.started_at = now()
                    job.emit()
                    if not job.stages:   # no stage to fail at: TT_ROBOTICS_FAULT fails it before any work
                        job._maybe_fault()
                    res = await fn(job)
                if job.stage:
                    s = job._stage(job.stage)
                    if s["status"] == "running":
                        job.finish_stage(job.stage)
                job.result = res or job.result
                job.status = "done"
                job.progress = 1.0
                job.log("Done")
            except (asyncio.CancelledError, Cancelled):
                _mark_cancelled(job)
            except Exception as e:  # noqa: BLE001
                tb = traceback.format_exc()
                log.error("job %s failed: %s\n%s", job.id, e, tb, extra={"job_log": False})   # the app's log only
                tb_file = traceback_path(job.id)
                try:
                    tb_file.parent.mkdir(parents=True, exist_ok=True)
                    tb_file.write_text(tb)
                except OSError:
                    tb_file = None
                cited = job._n + 1   # the job's own log gets the error, not the traceback; the card cites this line
                job.log(f"{type(e).__name__}: {e}", "error")
                job.error = failures.classify(e, job, str(log_path(job.id)), log_line=cited,
                                              traceback_path=str(tb_file) if tb_file else None)
                if job.stage and job._stage(job.stage)["status"] == "running":
                    s = job._stage(job.stage)
                    s["status"] = "failed"
                    job._publish({"type": "step", "key": job.stage, "state": "fail", "label": s["label"], "detail": job.error["cause"]})
                job.status = "failed"
                job.log(f"✗ {job.error['cause']}", "error")
                job._publish({"type": "error", **job.error})
            job.finished_at = now()
            job.emit()
        finally:
            _current.reset(token)

    t = asyncio.create_task(go())
    job._task = t
    _tasks.add(t)
    t.add_done_callback(_tasks.discard)
    return job


def _mark_cancelled(job: Job) -> None:
    if job.stage and job._stage(job.stage)["status"] == "running":
        job._stage(job.stage)["status"] = "cancelled"
    job.status = "cancelled"
    job.log("Cancelled", "warn")


def cancel(job_id: str) -> dict | None:
    """Ask a job to stop. Returns its snapshot (`cancelling`, or `cancelled` if it had not started), or None
    when it is not running in this app."""
    job = JOBS.get(job_id)
    if job is None or job.done:
        return None
    job.cancel_event.set()
    if job.status == "cancelling":
        return job.to_dict()
    if not job._started:  # never ran: nothing to wait for
        if job._task:
            job._task.cancel()
        _mark_cancelled(job)
        job.finished_at = now()
        job.emit()
        return job.to_dict()
    job.status = "cancelling"
    job.log("Cancelling…", "warn")
    job.emit()
    if job._task:
        job._task.cancel()
    return job.to_dict()


# ------------------------------------------------------------------------------------------ command jobs
STOP_GRACE_S = 10.0   # a cancelled command gets this long after SIGTERM before SIGKILL


class CommandFailed(RuntimeError):
    """A command job's command exited non-zero. `card` is the failure card it printed as `--json` (if any)."""

    def __init__(self, card: dict | None, code: int, cli: str):
        self.card, self.code, self.cli = card or {}, code, cli
        super().__init__(self.card.get("cause") or f"{cli} exited {code}")


def _command_card(e: BaseException, job) -> dict | None:
    """The command's own failure card as the job's: its cause, detail (with its evidence), consequence and actions."""
    c = e.card if isinstance(e, CommandFailed) else {}
    if not c:
        return None
    detail = "\n".join(x for x in (c.get("detail"), c.get("evidence")) if x)
    acts = [failures.action(a.get("label", ""), a.get("kind", "command"), a.get("command")) for a in c.get("actions") or []
            if isinstance(a, dict)]
    return {"cause": c.get("cause") or str(e), "detail": detail, "consequence": c.get("consequence") or None,
            "actions": acts}


failures.register(CommandFailed, _command_card)


def _command(argv: list[str]) -> tuple[list[str], list[str]]:
    """(what a person types, what the job runs) for a `tt robotics …` argv as `commands.render_robotics` makes it.
    The job runs this install's own CLI (`python -m tt_robotics.cli`), always with `--json`."""
    words = list(argv[2:]) if list(argv[:2]) == ["tt", "robotics"] else list(argv[1:])
    shown = ["tt", "robotics", *[w for w in words if w != "--json"]]
    return shown, [sys.executable, "-m", "tt_robotics.cli", *words] + ([] if "--json" in words else ["--json"])


async def _stop(proc: asyncio.subprocess.Process) -> None:
    """SIGTERM the command's process group, then SIGKILL it if it is still there after STOP_GRACE_S."""
    for sig, wait in ((signal.SIGTERM, STOP_GRACE_S), (signal.SIGKILL, 5.0)):
        if proc.returncode is not None:
            return
        try:
            os.killpg(proc.pid, sig)
        except (ProcessLookupError, PermissionError):
            return
        try:
            await asyncio.wait_for(proc.wait(), wait)
        except TimeoutError:
            continue


def run_command(argv: list[str], kind: str) -> Job:
    """Run a `tt robotics …` command as a job (v3 D11, CONTRACT 3): `job.cli` is the command without `--json` (what a
    person types), its stderr lines are the job's log, its stdout JSON is `job.result`; a non-zero exit fails the job
    with the command's own failure card and keeps its stdout JSON as `job.result` all the same. Cancelling sends SIGTERM to its process group, then SIGKILL. Called from a
    sync endpoint (FastAPI's worker thread), it starts the job on the app's event loop."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        from anyio import from_thread
        return from_thread.run_sync(run_command, argv, kind)
    from .config import HOME
    shown, exe = _command(argv)
    job = create(kind, None, [], cli={"command": shlex.join(shown), "argv": shown})

    async def go(job: Job) -> dict:
        env = {**os.environ, "TT_ROBOTICS_HOME": str(HOME), "TT_ROBOTICS_FRONTEND": "tt", "NO_COLOR": "1", "COLUMNS": "160",
               "TT_ROBOTICS_NO_LEGACY_NOTICE": "1"}
        proc = await asyncio.create_subprocess_exec(*exe, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
                                                    stderr=asyncio.subprocess.PIPE, env=env, start_new_session=True)
        out = asyncio.ensure_future(proc.stdout.read())
        try:
            async for raw in proc.stderr:
                line = raw.decode(errors="replace").rstrip()
                if line.strip():
                    job.log(line)
            code = await proc.wait()
            text = (await out).decode(errors="replace").strip()
        except asyncio.CancelledError:
            job.log("Stopping the command (SIGTERM, then SIGKILL)", "warn")
            await asyncio.shield(_stop(proc))
            raise
        try:
            doc = json.loads(text) if text else None
        except ValueError:
            doc = None
        if code != 0:
            if isinstance(doc, dict):   # a failed command's own --json result (a failed check's CheckResult) is kept
                job.result = doc
            raise CommandFailed(doc.get("error") if isinstance(doc, dict) and isinstance(doc.get("error"), dict) else None,
                                code, job.cli or "")
        return doc if isinstance(doc, dict) else {"output": doc if doc is not None else text}

    return run(job, go)


def _from_row(row: JobRow) -> dict:
    d = json.loads(row.payload or "{}")
    d.setdefault("id", row.id)
    d.setdefault("kind", row.kind)
    d.setdefault("skill_id", row.skill_id)
    d.setdefault("cli", None)
    d.setdefault("argv", None)
    d.setdefault("log_tail", [])
    d.setdefault("created_at", row.created_at)
    d.setdefault("started_at", None)
    d.setdefault("finished_at", row.finished_at)
    if isinstance(d.get("error"), str):  # a job from before failure cards
        d["error"] = failures.card(None, cause=d["error"], consequence="The job did not finish.")
    return d


def get(job_id: str) -> dict | None:
    if job_id in JOBS:
        return JOBS[job_id].to_dict()
    with session() as s:
        row = s.get(JobRow, job_id)
        return _from_row(row) if row else None


def list_jobs(kind: str | None = None, skill_id: str | None = None, status: str | None = None, limit: int = 50) -> list[dict]:
    """Jobs newest first. `kind` and `status` take comma-separated lists. Items omit `log_tail`."""
    q = select(JobRow)
    if kind:
        q = q.where(JobRow.kind.in_([k.strip() for k in kind.split(",") if k.strip()]))
    if skill_id:
        q = q.where(JobRow.skill_id == skill_id)
    if status:
        q = q.where(JobRow.status.in_([x.strip() for x in status.split(",") if x.strip()]))
    q = q.order_by(JobRow.created_at.desc(), literal_column("rowid").desc()).limit(max(1, min(int(limit), 500)))
    with session() as s:
        rows = s.exec(q).all()
    out = []
    for row in rows:
        d = JOBS[row.id].to_dict() if row.id in JOBS else _from_row(row)
        d.pop("log_tail", None)
        out.append(d)
    return out


def read_log(job_id: str, after: int = 0, limit: int = 1000) -> tuple[list[dict], int] | None:
    """Log lines with `n > after` (at most `limit`), and the `n` to ask after next. None for an unknown job."""
    job = JOBS.get(job_id)
    if job is not None and (not job.lines or job.lines[0]["n"] <= after + 1):
        lines = [ln for ln in job.lines if ln["n"] > after][:limit]
    else:
        if job is None and get(job_id) is None:
            return None
        lines = []
        try:
            with log_path(job_id).open() as f:
                for raw in f:
                    try:
                        ln = json.loads(raw)
                    except ValueError:
                        continue
                    if ln.get("n", 0) > after:
                        lines.append(ln)
                        if len(lines) >= limit:
                            break
        except FileNotFoundError:
            pass
    return lines, (lines[-1]["n"] if lines else after)


def append_line(job_id: str, text: str, level: str = "info") -> dict:
    """One more line in the log file of a job that is not running here (startup marks interrupted jobs with it)."""
    n = 0
    try:
        with log_path(job_id).open() as f:
            for raw in f:
                try:
                    n = max(n, int(json.loads(raw).get("n", 0)))
                except (ValueError, TypeError, AttributeError):
                    continue
    except FileNotFoundError:
        pass
    line = {"n": n + 1, "t": round(time.time(), 3), "level": level, "text": text}
    p = log_path(job_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as f:
        f.write(json.dumps(line) + "\n")
    return line


def active_for(skill_id: str, kind: str) -> Job | None:
    for j in JOBS.values():
        if j.skill_id == skill_id and j.kind == kind and j.status in ACTIVE:
            return j
    return None


def latest_for(skill_id: str, kind: str) -> dict | None:
    """The newest job of `kind` on a skill (running or finished)."""
    items = list_jobs(kind=kind, skill_id=skill_id, limit=1)
    return items[0] if items else None


class _JobLogHandler(logging.Handler):
    """Records logged while a job runs (in its task, or a thread started with its context) go to its log."""

    def emit(self, record: logging.LogRecord) -> None:
        job = _current.get()
        if job is None or getattr(record, "job_log", True) is False:
            return
        try:
            text = record.getMessage()
        except Exception:  # noqa: BLE001
            return
        level = "error" if record.levelno >= logging.ERROR else "warn" if record.levelno >= logging.WARNING else "info"
        job.log(text, level)


_handler = _JobLogHandler(level=logging.INFO)
for _name in ("tt_robotics", "tt_robotics_sim"):
    if not any(isinstance(h, _JobLogHandler) for h in logging.getLogger(_name).handlers):
        logging.getLogger(_name).addHandler(_handler)
