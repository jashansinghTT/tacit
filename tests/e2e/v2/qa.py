# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Helpers for the v2 acceptance suite: where things are, HTTP, the two CLIs, jobs, statistics, evidence.

Every check here reads the v2 contract (`.orchestration/v2/CONTRACT.md`). A feature the owning card has
not delivered yet is skipped with "not landed: <what>"; under QA_STRICT=1 (the merge-gate run) the same
condition fails, so a release run cannot pass on skips.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import shlex
import shutil
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

import httpx
import pytest

BASE = os.environ.get("TT_ROBOTICS_URL", "http://127.0.0.1:8710").rstrip("/")
WS_BASE = BASE.replace("http://", "ws://", 1).replace("https://", "wss://", 1)
REPO = Path(__file__).resolve().parents[3]
EVIDENCE = Path(os.environ.get("QA_EVIDENCE", Path.home() / "tt-robotics" / ".orchestration" / "v2" / "evidence" / "qa"))
STRICT = os.environ.get("QA_STRICT") == "1"
HARDWARE_OWNER = os.environ.get("QA_HARDWARE_OWNER") == "1"
PRESET = os.environ.get("QA_PRESET", "quick")          # "realistic" is the Done-means run
# Skills this suite makes get ordinary task names (the writer reads the title as the task goal, and "QA" is a real
# word in a plant); they are tracked by id and deleted after a passing run.
EXPERT = "Dana Ruiz"
DEFAULT_VIDEO = REPO / "web" / "public" / "mock" / "samples" / "sort.mp4"

# The contract's vocabularies (CONTRACT 2, 3, 4).
TOP_LEVEL_VERBS = ["status", "run", "skill", "task", "dataset", "train", "eval", "export", "deploy", "sim",
                   "jobs", "logs", "cancel", "lesson", "audit", "open", "setup"]
SKILL_STEPS = ["skill", "task", "dataset", "train", "eval", "export", "deploy"]
STEP_FIELDS = {"key", "title", "description", "command", "argv", "runs_on", "status", "job_id", "summary", "run",
               "logs_command", "cancel_command"}
STEP_STATUS = {"idle", "queued", "running", "done", "failed", "cancelled", "skipped"}
LOG_LEVELS = {"info", "warn", "error"}
ERROR_FIELDS = {"cause", "detail", "evidence", "consequence", "actions", "log_path"}
GROUPS = {"vision": 0, "speech": 1, "llm": 2, "gr00t": 3}
TERMINAL = {"done", "failed", "cancelled"}


# ------------------------------------------------------------------------------------ not landed / strict
def not_landed(what: str):
    """Skip now; fail under QA_STRICT=1."""
    msg = f"not landed: {what}"
    if STRICT:
        pytest.fail(msg, pytrace=False)
    pytest.skip(msg)


def route_missing(r: httpx.Response) -> bool:
    """True when the route itself does not exist (as opposed to a contract 404 for a missing resource).

    The app's SPA catch-all answers an unknown GET /api/... with 404 and the path as the message, and an
    unknown POST with 405; FastAPI without the catch-all says {"detail": "Not Found"}.
    """
    if r.status_code == 405:
        return True
    if r.status_code != 404:
        return False
    try:
        body = r.json()
    except ValueError:
        return True
    if not isinstance(body, dict):
        return True
    if body.get("detail") == "Not Found":
        return True
    e = body.get("error") or {}
    return e.get("code") == "not_found" and e.get("message") == r.request.url.path


def need(r: httpx.Response, what: str) -> httpx.Response:
    """`r`, or skip/fail as not landed when its route does not exist."""
    if route_missing(r):
        not_landed(f"{what} ({r.request.method} {r.request.url.path} -> {r.status_code})")
    return r


def ok_json(r: httpx.Response, what: str):
    need(r, what)
    assert r.status_code < 400, f"{what}: {r.request.method} {r.request.url.path} -> {r.status_code} {r.text[:500]}"
    return r.json()


def client(base: str = BASE) -> httpx.Client:
    # Drop idle connections before uvicorn's 5 s keep-alive does, so a reused one is never reset under us.
    return httpx.Client(base_url=base, timeout=httpx.Timeout(120.0, connect=5.0),
                        limits=httpx.Limits(keepalive_expiry=4.0))


def app_up(base: str = BASE) -> bool:
    try:
        return httpx.get(base + "/api/health", timeout=3).status_code == 200
    except httpx.HTTPError:
        return False


def stack_down(msg: str):
    """The stack is not up: skip (QA never starts models), or fail under QA_STRICT=1."""
    if STRICT:
        pytest.fail(msg, pytrace=False)
    pytest.skip(msg)


def models_or_skip(api: httpx.Client) -> dict:
    """The real-stack flows need the models. 0 of 9 answering means the stack is not up (QA never starts it):
    skip, or fail under QA_STRICT=1. Some but not all answering is a real failure, reported by the test."""
    t = (api.get("/api/box").json().get("totals") or {})
    if not t.get("healthy"):
        stack_down(f"the model stack is not up ({t.get('healthy')}/{t.get('models')} models answering at {BASE}/api/box)")
    return t


# ------------------------------------------------------------------------------------ CLIs
class Cli:
    """One way to run TT-Robotics' commands: `tt tacit <verb>` (the product) or `tt-robotics <verb>` (before tt has it).

    `QA_TT` / `QA_TT_ROBOTICS` override the binaries. `via` says which one ran, so the evidence is exact.
    """

    def __init__(self):
        self.tt = os.environ.get("QA_TT") or shutil.which("tt")
        self.tt_robotics = os.environ.get("QA_TT_ROBOTICS") or shutil.which("tt-robotics")
        self.tt_has_tacit = bool(self.tt) and self._ok([self.tt, "tacit", "--help"])

    @staticmethod
    def _ok(argv: list[str]) -> bool:
        try:
            return subprocess.run(argv, capture_output=True, text=True, timeout=60).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return False

    @property
    def via(self) -> str | None:
        if self.tt_has_tacit:
            return "tt tacit"
        if self.tt_robotics:
            return "tt-robotics"
        return None

    def prefix(self, require_tt: bool = False) -> list[str]:
        if self.tt_has_tacit:
            return [self.tt, "tacit"]
        if require_tt:
            not_landed("`tt tacit` (tt on PATH with the tt-robotics command; set QA_TT)")
        if self.tt_robotics:
            return [self.tt_robotics]
        not_landed("the `tt-robotics` command (neither `tt tacit` nor `tt-robotics` is installed; set QA_TT or QA_TT_ROBOTICS)")
        return []

    def argv_for(self, tt_argv: list[str], require_tt: bool = False) -> list[str]:
        """The argv to run a command the backend rendered (`tt tacit …`, or `tt …` for box commands)."""
        assert tt_argv[:1] == ["tt"], f"rendered command does not start with tt: {tt_argv}"
        if tt_argv[1:2] == ["tacit"]:
            return [*self.prefix(require_tt), *tt_argv[2:]]
        if not self.tt:
            not_landed(f"tt on PATH to run `{shlex.join(tt_argv)}`")
        return [self.tt, *tt_argv[1:]]

    def run(self, args: list[str], *, timeout: float = 600, env: dict | None = None, require_tt: bool = False,
            input: str | None = None) -> subprocess.CompletedProcess:
        argv = [*self.prefix(require_tt), *args]
        p = run(argv, timeout=timeout, env=env, input=input)
        if verb_missing(p):
            words = " ".join(a for a in args[:2] if not a.startswith("-"))
            why = next((ln.strip(" │╭╮╰╯─") for ln in p.stderr.splitlines() if "No such" in ln or "invalid choice" in ln), "exit 2")
            not_landed(f"`{self.via} {words}` ({why})")
        return p

    def tt_run(self, args: list[str], *, timeout: float = 600, env: dict | None = None) -> subprocess.CompletedProcess:
        if not self.tt:
            not_landed("tt on PATH (set QA_TT)")
        return run([self.tt, *args], timeout=timeout, env=env)


EMPTY_HOME = Path(os.environ.get("TMPDIR", "/tmp")) / f"tt-robotics-qa-empty-home-{os.getuid()}"


def cli_env(extra: dict | None = None) -> dict:
    """The CLI finds the app through $TT_ROBOTICS_HOME/run/app.json before TT_ROBOTICS_URL (CONTRACT 4). QA_TT_ROBOTICS_HOME is the
    home of the app under test (unset: the CLI's own default, ~/.tt-robotics installed). A caller that targets another
    app passes TT_ROBOTICS_HOME=EMPTY_HOME with its TT_ROBOTICS_URL, so app.json cannot send it elsewhere."""
    e = {**os.environ, "TT_ROBOTICS_URL": BASE, "NO_COLOR": "1", "PYTHONUNBUFFERED": "1"}
    if os.environ.get("QA_TT_ROBOTICS_HOME"):
        e["TT_ROBOTICS_HOME"] = os.environ["QA_TT_ROBOTICS_HOME"]
    e.update(extra or {})
    if e.get("TT_ROBOTICS_HOME") == str(EMPTY_HOME):
        EMPTY_HOME.mkdir(parents=True, exist_ok=True)
    return e


def verb_missing(p: subprocess.CompletedProcess) -> bool:
    """A usage error because the command itself does not exist yet (click/typer: "No such command")."""
    return p.returncode == 2 and ("No such command" in p.stderr or "invalid choice" in p.stderr)


def run(argv: list[str], *, timeout: float = 600, env: dict | None = None, input: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, env=cli_env(env),
                          input=input if input is not None else "", check=False)


def json_stdout(p: subprocess.CompletedProcess, what: str):
    """With --json, stdout holds only the JSON result (CONTRACT 4); progress goes to stderr."""
    assert p.returncode == 0, f"{what}: exit {p.returncode}\nstdout: {p.stdout[-2000:]}\nstderr: {p.stderr[-2000:]}"
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError as e:
        raise AssertionError(f"{what}: stdout is not only JSON ({e}): {p.stdout[:800]!r}") from e


def find_id(obj, prefix: str) -> str | None:
    """The first string value shaped like `<prefix>_xxxx` anywhere in a JSON result."""
    if isinstance(obj, str):
        return obj if obj.startswith(prefix + "_") else None
    if isinstance(obj, dict):
        for k in ("id", f"{prefix}_id", "skill_id", "job_id", "dataset_id", "run_id", "eval_id", "export_id"):
            v = obj.get(k)
            if isinstance(v, str) and v.startswith(prefix + "_"):
                return v
        obj = list(obj.values())
    if isinstance(obj, list):
        for v in obj:
            hit = find_id(v, prefix)
            if hit:
                return hit
    return None


# ------------------------------------------------------------------------------------ jobs
def wait_job(api: httpx.Client, job_id: str, timeout_s: float, on_change=None) -> dict:
    """Poll `GET /api/jobs/{id}` until done, failed or cancelled. A stalled job fails with what it was doing."""
    deadline = time.monotonic() + timeout_s
    stall = float(os.environ.get("QA_STALL_S", 600))
    last, last_move, last_snap = None, time.monotonic(), None
    while True:
        try:
            r = api.get(f"/api/jobs/{job_id}")
        except httpx.TransportError:
            time.sleep(2.0)
            if time.monotonic() > deadline:
                raise
            continue
        r.raise_for_status()
        job = r.json()
        key = (job.get("status"), job.get("stage"))
        if key != last and on_change:
            on_change(job)
        last = key
        snap = (job.get("status"), job.get("stage"), json.dumps(job.get("progress")), len(job.get("log_tail") or []))
        if snap != last_snap:
            last_snap, last_move = snap, time.monotonic()
        if job.get("status") in TERMINAL:
            return job
        if time.monotonic() - last_move > stall:
            raise RuntimeError(f"job {job_id} stalled: {job.get('status')} at {job.get('stage')} for {stall:.0f} s")
        if time.monotonic() > deadline:
            raise TimeoutError(f"job {job_id} still {job.get('status')} at {job.get('stage')} after {timeout_s:.0f} s")
        time.sleep(1.0)


def job_log(api: httpx.Client, job_id: str) -> list[dict]:
    """Every log line of a job through `GET /api/jobs/{id}/log?after=`, following `next`."""
    lines, after = [], 0
    for _ in range(10_000):
        body = ok_json(api.get(f"/api/jobs/{job_id}/log", params={"after": after}), "job log API (CONTRACT 2)")
        got = body.get("lines") or []
        lines += got
        nxt = body.get("next")
        if not got or nxt is None or nxt == after:
            break
        after = nxt
    return lines


def check_log_line(line: dict) -> None:
    assert set(line) >= {"n", "t", "level", "text"}, f"log line shape: {line}"
    assert isinstance(line["n"], int) and isinstance(line["text"], str), line
    assert isinstance(line["t"], (int, float)) and line["t"] > 1.6e9, f"t is a unix time: {line}"
    assert line["level"] in LOG_LEVELS, f"level {line['level']!r} not in {LOG_LEVELS}"


def check_error_card(err) -> None:
    """A failed job's `error` is tt-cli's failure card, classified server-side (CONTRACT 2)."""
    assert isinstance(err, dict), f"error must be a failure card object, got {type(err).__name__}: {err!r}"
    missing = ERROR_FIELDS - set(err)
    assert not missing, f"failure card lacks {sorted(missing)}: {err}"
    assert isinstance(err["cause"], str) and err["cause"].strip(), f"cause is a sentence: {err}"
    assert "Traceback" not in err["cause"], f"cause must be classified, not a raw exception: {err['cause']!r}"
    assert isinstance(err["actions"], list), err


# ------------------------------------------------------------------------------------ statistics
Z95 = 1.959963984540054


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval as fractions."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, mid - half), min(1.0, mid + half))


def frac(x: float, scale_hint: float) -> float:
    """Accept a rate given as a fraction or a percentage (the contract says float; be exact about which)."""
    return x / 100.0 if scale_hint > 1.0 else x


def check_rate(rate: dict, what: str, n: int | None = None) -> None:
    """A contract `Rate` = {k, n, rate, ci: [lo, hi]} with a Wilson 95% interval."""
    assert isinstance(rate, dict) and {"k", "n", "rate", "ci"} <= set(rate), f"{what}: Rate shape: {rate}"
    k, nn, ci = rate["k"], rate["n"], rate["ci"]
    assert isinstance(k, int) and isinstance(nn, int) and 0 <= k <= nn, f"{what}: k/n: {rate}"
    if n is not None:
        assert nn == n, f"{what}: ran {nn} episodes, asked for {n}"
    assert isinstance(ci, (list, tuple)) and len(ci) == 2, f"{what}: ci is [lo, hi]: {rate}"
    scale = max(ci[1], rate["rate"])
    lo, hi, r = frac(ci[0], scale), frac(ci[1], scale), frac(rate["rate"], scale)
    assert abs(r - (k / nn if nn else 0)) < 1e-3, f"{what}: rate {rate['rate']} is not k/n = {k}/{nn}"
    wlo, whi = wilson(k, nn)
    assert abs(lo - wlo) < 2e-3 and abs(hi - whi) < 2e-3, (
        f"{what}: ci {ci} is not the Wilson 95% interval [{wlo:.4f}, {whi:.4f}] for {k}/{nn}")
    assert lo <= r <= hi, f"{what}: rate outside its interval: {rate}"


# ------------------------------------------------------------------------------------ evidence
class Recorder:
    """Timings, notes and small files for one test; collected into the run's results.json."""

    def __init__(self, name: str, run_dir: Path):
        self.name, self.run_dir = name, run_dir
        self.timings: list[dict] = []
        self.notes: list[str] = []
        self.flags: list[str] = []

    @contextmanager
    def time(self, step: str, limit_s: float | None = None):
        t0 = time.perf_counter()
        entry = {"step": step, "s": None, "limit_s": limit_s, "slow": False}
        self.timings.append(entry)
        try:
            yield entry
        finally:
            entry["s"] = round(time.perf_counter() - t0, 3)
            if limit_s is not None and entry["s"] > limit_s:
                entry["slow"] = True
                self.flags.append(f"slow: {step} took {entry['s']:.1f} s (limit {limit_s:g} s)")

    def note(self, text: str) -> None:
        self.notes.append(text)

    def flag(self, text: str) -> None:
        self.flags.append(text)

    def save(self, name: str, data) -> Path:
        d = self.run_dir / self.name
        d.mkdir(parents=True, exist_ok=True)
        p = d / name
        if isinstance(data, (dict, list)):
            p.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str))
        elif isinstance(data, bytes):
            p.write_bytes(data)
        elif isinstance(data, subprocess.CompletedProcess):
            p.write_text(f"$ {shlex.join(map(str, data.args))}\nexit {data.returncode}\n"
                         f"--- stdout\n{data.stdout}\n--- stderr\n{data.stderr}\n")
        else:
            p.write_text(str(data))
        return p


def utc_stamp() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
