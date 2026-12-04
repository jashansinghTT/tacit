# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Done 1: `tt launch tacit` brings up 9 models on 4 chips and the app, prints the URL; a second run says
"already running"; `tt launch stop tacit` stops what it started and nothing else.

QA never starts or stops models. The read-only checks run on every pass; the cold start and the stop are
marked `hardware` and run only in the chip owner's pass (QA_HARDWARE_OWNER=1, see README).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import pytest

import qa

pytestmark = pytest.mark.done(1)


def _tt_status(cli: qa.Cli) -> dict:
    """`tt tacit status --json` (tt-owned; never installs or starts anything)."""
    p = cli.tt_run(["tacit", "status", "--json"], timeout=60)
    if p.returncode != 0 and ("No such command" in p.stderr or "tacit" not in (p.stdout + p.stderr)):
        qa.not_landed(f"`tt tacit status --json` (exit {p.returncode}: {p.stderr.strip()[-200:]})")
    return qa.json_stdout(p, "tt tacit status --json")


def _containers() -> dict[str, str]:
    """Running tt-model containers and when each started (read-only `docker ps` / `docker inspect`)."""
    if not shutil.which("docker"):
        return {}
    names = subprocess.run(["docker", "ps", "--filter", "name=tt-model-", "--format", "{{.Names}}"],
                           capture_output=True, text=True, timeout=30).stdout.split()
    out = {}
    for n in names:
        out[n] = subprocess.run(["docker", "inspect", "-f", "{{.State.StartedAt}}", n],
                                capture_output=True, text=True, timeout=30).stdout.strip()
    return out


def _tt_robotics(st: dict) -> dict:
    """TT-Robotics' own status: top-level from `tt-robotics status --json`, under "status" from `tt tacit status --json`."""
    return st["status"] if isinstance(st.get("status"), dict) else st


def _all_ready(st: dict) -> bool:
    status = _tt_robotics(st)
    groups = status.get("groups") or []
    # all nine answering: "ready" ignores optional groups (DECISIONS 22), so also require "not degraded"
    return (bool(status.get("ready")) and status.get("degraded") is False and len(groups) == 4
            and all(g.get("state") == "ready" for g in groups))


def test_dry_run_plans_four_groups_on_four_chips(cli, rec):
    before = _containers()
    p = cli.tt_run(["launch", "tacit", "--dry-run", "--json"], timeout=120)
    rec.save("dry_run.txt", p)
    if p.returncode != 0 and re.search(r"No such (command|option)|not a known client|Unknown", p.stdout + p.stderr):
        qa.not_landed(f"`tt launch tacit --dry-run --json` (exit {p.returncode})")
    plan = qa.json_stdout(p, "tt launch tacit --dry-run --json")
    text = json.dumps(plan)
    if "not installed" in text:
        pytest.skip("tt-robotics is not installed under tt yet: the dry run has no plan to show")
    if "already running" in str(plan.get("app", "")):
        assert plan.get("applied") is False and not plan.get("steps"), f"nothing to do while running: {plan}"
        assert _containers() == before, "the dry run changed nothing"
        rec.note(f"dry run while running: {plan['app']}")
        return
    groups = plan.get("groups") or (plan.get("recipe") or {}).get("groups") or []
    chips = sorted(str(g.get("chips")) for g in groups)
    assert chips == ["0", "1", "2", "3"], f"one group per chip: {groups}"
    assert _containers() == before, "the dry run changed nothing"


def test_second_launch_says_already_running(cli, api, rec):
    st = _tt_status(cli)
    rec.save("status_before.json", st)
    if not _all_ready(st):
        msg = "the stack is not fully up (QA never starts models; the owner brings it up)"
        if qa.STRICT:
            pytest.fail(msg, pytrace=False)
        pytest.skip(msg)
    before = _containers()
    pid_before = (_tt_robotics(st).get("app") or {}).get("pid")
    t0 = time.perf_counter()
    p = cli.tt_run(["launch", "tacit"], timeout=60)
    seconds = time.perf_counter() - t0
    rec.save("second_launch.txt", p)
    rec.timings.append({"step": "tt launch tacit (warm)", "s": round(seconds, 2), "limit_s": 5, "slow": seconds > 5})
    assert p.returncode == 0, f"exit {p.returncode}: {p.stderr[-800:]}"
    out = p.stdout + p.stderr
    assert "already running" in out, f"second run says 'already running': {out[-800:]}"
    assert re.search(r"https?://[\w.\-]+:\d+", out), f"second run prints the URL: {out[-400:]}"
    assert seconds < 10, f"second run took {seconds:.1f} s (should return at once, under 5 s)"
    if seconds > 5:
        rec.flag(f"second run took {seconds:.1f} s (target 5 s)")
    after = _containers()
    rec.save("containers.json", {"before": before, "after": after})
    assert after == before, "no container restarted (StartedAt unchanged)"
    st2 = _tt_status(cli)
    assert (_tt_robotics(st2).get("app") or {}).get("pid") == pid_before, "the app was not restarted"


@pytest.mark.hardware
@pytest.mark.slow
def test_cold_launch_then_stop_only_what_it_started(cli, rec):
    """The owner's run: cold start (prints the URL, 9 models on 4 chips), then stop (only what it started).

    A container that was serving before the launch (a 'reused' group, or anything outside TT-Robotics) must still be
    running, with the same StartedAt, after `tt launch stop tacit`.
    """
    if _all_ready(_tt_status(cli)):
        pytest.skip("TT-Robotics is already up: a cold run needs `tt launch stop tacit` first")
    foreign = _containers()
    rec.save("containers_before.json", foreign)
    t0 = time.perf_counter()
    p = cli.tt_run(["launch", "tacit", "-y"], timeout=7200)
    rec.timings.append({"step": "tt launch tacit (cold)", "s": round(time.perf_counter() - t0, 1), "limit_s": 3600,
                        "slow": time.perf_counter() - t0 > 3600})
    rec.save("cold_launch.txt", p)
    assert p.returncode == 0, f"exit {p.returncode}: {p.stderr[-1500:]}"
    out = p.stdout + p.stderr
    assert re.search(r"https?://[\w.\-]+:8710", out), "prints the app URL"
    st = _tt_status(cli)
    rec.save("status_up.json", st)
    assert _all_ready(st), f"9 models on 4 chips ready: {st}"
    members = [m for g in _tt_robotics(st)["groups"] for m in g.get("members", [])]
    assert len(members) >= 9 or sum(len(g.get("members") or [1]) for g in _tt_robotics(st)["groups"]) >= 9, members
    started = {g["container"] for g in _tt_robotics(st)["groups"] if g.get("started_by_tt_robotics")}
    reused = {g["container"] for g in _tt_robotics(st)["groups"] if not g.get("started_by_tt_robotics")}
    q = cli.tt_run(["launch", "stop", "tacit"], timeout=900)
    rec.save("stop.txt", q)
    assert q.returncode == 0, f"stop exit {q.returncode}: {q.stderr[-800:]}"
    after = _containers()
    rec.save("containers_after.json", after)
    for name in started:
        assert name not in after, f"{name} was started by TT-Robotics and is still running"
    for name, at in foreign.items():
        assert after.get(name) == at, f"{name} was running before the launch and was stopped or restarted"
    for name in reused:
        assert name in after, f"{name} was reused (not started by TT-Robotics) and must be left serving"
        assert "left serving" in (q.stdout + q.stderr), "the stop says which groups it left serving"


# ------------------------------------------------------------------------------------ the owner's hardware run
HARDWARE_MD = Path(os.environ.get("QA_CLI_EVIDENCE", Path.home() / "tt-robotics/.orchestration/v2/evidence/cli/hardware.md"))
DONE1_STEPS = {"H6": "cold tt launch tacit", "H10": "second run says already running, nothing restarts",
               "H12": "stop --keep-models", "H13": "restarts only what is missing", "H14": "no-clobber: a chip",
               "H15": "no-clobber: a port", "H16": "failure path rolls back what it started",
               "H17": "stop stops only what TT-Robotics started"}
DONE2_STEPS = {"H3": "tt tacit status", "H7": "tt model ps", "H8": "every member's health and status port"}


def _hardware_rows() -> dict[str, dict]:
    """The cli card's H-step table (research/ttcli.md 7.4): step id -> {status, result}."""
    if not HARDWARE_MD.exists():
        qa.not_landed(f"the chip owner's hardware record ({HARDWARE_MD})")
    rows = {}
    for line in HARDWARE_MD.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and re.fullmatch(r"H\d+", cells[0]):
            rows[cells[0]] = {"step": cells[1], "status": cells[3], "result": cells[4]}
    return rows


@pytest.mark.parametrize("steps,done", [(DONE1_STEPS, 1), (DONE2_STEPS, 2)], ids=["done1", "done2"])
def test_hardware_plan_on_record(steps, done, rec):
    """QA never starts or stops models, so the launch and stop flows on the real chips are the chip owner's run.
    Done 1 and 2 need each of those H-steps recorded as a pass, with its evidence."""
    rows = _hardware_rows()
    rec.save("hardware_rows.json", {k: rows.get(k) for k in steps})
    missing = [f"{k} ({v})" for k, v in steps.items() if k not in rows]
    assert not missing, f"H-steps with no record in {HARDWARE_MD.name}: {missing}"
    failed = [f"{k} ({v}): {rows[k]['status']}" for k, v in steps.items() if "pass" not in rows[k]["status"].lower()]
    assert not failed, f"Done {done} hardware steps not passing: {failed}"
    gr00t = [k for k in steps if "gr00t" in rows[k]["result"].lower()]
    if gr00t:
        rec.note(f"GR00T is excepted in {', '.join(gr00t)}: optional and down, its bundle hangs (DECISIONS 22, 31)")
