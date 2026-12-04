# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Fixtures for the v2 acceptance suite: the app, the CLIs, one evidence folder per run, and the shared QA skill."""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import qa  # noqa: E402

RUN_ID = os.environ.get("QA_RUN_ID") or qa.utc_stamp() + "-api"
RUN_DIR = qa.EVIDENCE / "runs" / RUN_ID
RESULTS: dict[str, dict] = {}
RECORDERS: dict[str, qa.Recorder] = {}
CREATED: dict[str, list[str]] = {"skills": []}
STARTED = dt.datetime.now(dt.timezone.utc)


def pytest_collection_modifyitems(config, items):
    """Hardware tests start or stop models: only the chip owner's run (QA_HARDWARE_OWNER=1) includes them."""
    if qa.HARDWARE_OWNER:
        return
    skip = pytest.mark.skip(reason="starts or stops models: only the chip owner runs this (QA_HARDWARE_OWNER=1)")
    for it in items:
        if "hardware" in it.keywords:
            it.add_marker(skip)


@pytest.fixture(scope="session")
def api():
    if not qa.app_up():
        msg = f"the TT-Robotics app is not answering at {qa.BASE} (set TT_ROBOTICS_URL)"
        if qa.STRICT:
            pytest.fail(msg, pytrace=False)
        pytest.skip(msg)
    with qa.client() as c:
        yield c


@pytest.fixture(scope="session")
def cli() -> qa.Cli:
    return qa.Cli()


@pytest.fixture
def rec(request) -> qa.Recorder:
    r = qa.Recorder(request.node.name, RUN_DIR)
    RECORDERS[request.node.nodeid] = r
    return r


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == "call" or (rep.when == "setup" and rep.outcome != "passed"):
        r = RECORDERS.get(item.nodeid)
        done = next((m.args[0] for m in item.iter_markers("done")), None)
        reason = None
        if rep.skipped and isinstance(rep.longrepr, tuple):
            reason = rep.longrepr[2]
        elif rep.failed and hasattr(rep.longrepr, "reprcrash"):
            reason = str(rep.longrepr.reprcrash.message)[:2000]
        RESULTS[item.nodeid] = {
            "test": item.nodeid, "done": done, "outcome": rep.outcome, "seconds": round(rep.duration, 2),
            "reason": reason, "timings": r.timings if r else [], "notes": r.notes if r else [],
            "flags": r.flags if r else [], "offline": "offline" in item.keywords,
            "evidence": str(RUN_DIR / item.name) if (RUN_DIR / item.name).exists() else None,
        }


def pytest_sessionfinish(session, exitstatus):
    if all(t["offline"] for t in RESULTS.values()):
        return  # the suite's self-tests leave no evidence
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    cleanup = []
    if CREATED["skills"] and not os.environ.get("QA_KEEP") and qa.app_up():
        if exitstatus == 0:
            with qa.client() as c:
                for sid in CREATED["skills"]:
                    cleanup.append(f"skill {sid}: {c.delete(f'/api/skills/{sid}').status_code}")
        else:
            cleanup.append(f"kept for inspection: {', '.join(CREATED['skills'])}")
    git = subprocess.run(["git", "-C", str(qa.REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    out = {"run_id": RUN_ID, "kind": "api-v2", "base": qa.BASE, "strict": qa.STRICT, "preset": qa.PRESET,
           "started": STARTED.isoformat(timespec="seconds"),
           "finished": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "git": git.stdout.strip(), "exit": int(exitstatus), "tests": list(RESULTS.values()), "cleanup": cleanup}
    (RUN_DIR / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    counts: dict[str, int] = {}
    for t in RESULTS.values():
        counts[t["outcome"]] = counts.get(t["outcome"], 0) + 1
    lines = [f"# API acceptance run {RUN_ID}", "",
             f"Base {qa.BASE} · git {out['git']} · strict {qa.STRICT} · preset {qa.PRESET} · "
             + ", ".join(f"{v} {k}" for k, v in sorted(counts.items())), "",
             "| Done | Test | Outcome | Seconds | Reason |", "|---|---|---|---|---|"]
    for t in RESULTS.values():
        reason = (t["reason"] or "").replace("|", "\\|").replace("\n", " ")[:160]
        lines.append(f"| {t['done'] or ''} | `{t['test'].split('::')[-1]}` | {t['outcome']} | {t['seconds']} | {reason} |")
    (RUN_DIR / "summary.md").write_text("\n".join(lines) + "\n")


# ------------------------------------------------------------------------------------ the shared QA skill
class Ingested:
    def __init__(self, skill_id: str, proc: subprocess.CompletedProcess | None, seconds: float, result):
        self.skill_id, self.proc, self.seconds, self.result = skill_id, proc, seconds, result
        self.missing_flags: list[str] = []


def _ingest_source(api) -> tuple[Path, str]:
    """The clip to ingest and its title: QA_VIDEO if set, else a real sample the app serves (`tt-robotics setup`, the
    candle jars first: an inspection task), else the mock clip. QA_INGEST_TITLE overrides the title."""
    if os.environ.get("QA_VIDEO"):
        video = Path(os.environ["QA_VIDEO"])
        assert video.is_file(), f"no video to ingest at {video}"
        return video, os.environ.get("QA_INGEST_TITLE", video.stem.replace("_", " ").capitalize())
    samples = [x for x in api.get("/api/samples").json() if x.get("kind", "real") == "real"]
    samples.sort(key=lambda x: x["id"] != os.environ.get("QA_SAMPLE", "smp_jars"))
    if samples:
        smp = samples[0]
        dst = Path(os.environ.get("TMPDIR", "/tmp")) / f"tt-robotics-qa-{smp['id']}.mp4"
        if not dst.exists():
            with api.stream("GET", smp["video"]) as r:
                r.raise_for_status()
                with dst.open("wb") as f:
                    for chunk in r.iter_bytes():
                        f.write(chunk)
        return dst, os.environ.get("QA_INGEST_TITLE", smp["title"])
    return qa.DEFAULT_VIDEO, os.environ.get("QA_INGEST_TITLE", "Sort parts into trays")


@pytest.fixture(scope="session")
def ingested(api, cli) -> Ingested:
    """Done 3 from the CLI: `tt tacit skill ingest <video>` on the real models, shared by the robot flows.

    QA_SKILL_ID reuses a skill this suite already ingested (iteration only; a release run starts fresh).
    """
    reuse = os.environ.get("QA_SKILL_ID")
    if reuse:
        return Ingested(reuse, None, 0.0, {"reused": True})
    qa.models_or_skip(api)
    video, title = _ingest_source(api)
    t0 = time.perf_counter()
    p = cli.run(["skill", "ingest", str(video), "--title", title, "--expert", qa.EXPERT, "--consent", "--json"],
                timeout=float(os.environ.get("QA_INGEST_TIMEOUT", 1800)), require_tt=qa.STRICT)
    seconds = time.perf_counter() - t0
    r = qa.Recorder("ingested", RUN_DIR)
    r.save("ingest.txt", p)
    missing_flags = []
    if p.returncode == 2 and "No such option" in p.stderr:
        # CONTRACT 4 has --expert and --consent; until they land, ingest with --title alone so the real-model
        # checks still run, and let the expert/consent test report the gap.
        missing_flags = [f for f in ("--expert", "--consent") if f"No such option: {f}" in p.stderr] or ["--expert"]
        t0 = time.perf_counter()
        p = cli.run(["skill", "ingest", str(video), "--title", title, "--json"],
                    timeout=float(os.environ.get("QA_INGEST_TIMEOUT", 1800)), require_tt=qa.STRICT)
        seconds = time.perf_counter() - t0
        r.save("ingest_title_only.txt", p)
    if p.returncode == 2 or "No such command" in p.stderr or "invalid choice" in p.stderr:
        qa.not_landed(f"`{cli.via} skill ingest` (exit {p.returncode}: {p.stderr.strip()[-200:]})")
    result = qa.json_stdout(p, f"{cli.via} skill ingest --json")
    sid = qa.find_id(result, "sk")
    assert sid, f"skill ingest --json printed no skill id: {result}"
    CREATED["skills"].append(sid)
    ing = Ingested(sid, p, seconds, result)
    ing.missing_flags = missing_flags
    return ing
