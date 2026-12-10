# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Fixtures for the v3 acceptance suite: the CLI under test, the app's /api/robotics, the running models, a record
per test. Nothing here starts or stops a model; tests that would are marked `owner` and skipped unless
QA_HARDWARE_OWNER=1 (the chip owner's run)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).parent))

import qa3  # noqa: E402

RUN_DIR = qa3.EVIDENCE / "runs" / f"{qa3.utc_stamp()}-v3"
RESULTS: list[dict] = []


def pytest_collection_modifyitems(config, items):
    for it in items:
        if "owner" in it.keywords and not qa3.HARDWARE_OWNER:
            it.add_marker(pytest.mark.skip(reason="starts or stops models: only the chip owner runs it (QA_HARDWARE_OWNER=1)"))
        if "load" in it.keywords and not qa3.LOAD:
            it.add_marker(pytest.mark.skip(reason="sends sustained requests or trains: QA_LOAD=1 includes it"))


@pytest.fixture
def rec(request) -> qa3.Recorder:
    return qa3.Recorder(request.node.name, RUN_DIR)


@pytest.fixture(scope="session")
def api():
    """The app's HTTP API with its /api/robotics routes."""
    try:
        r = httpx.get(f"{qa3.BASE}/api/health", timeout=5)
        ok = r.status_code == 200
    except httpx.HTTPError:
        ok = False
    if not ok:
        qa3.unavailable(f"the app is not answering at {qa3.BASE} (set QA_URL)")
    with httpx.Client(base_url=qa3.BASE, timeout=60) as c:
        if c.get("/api/robotics/models", params={"cached": "true"}).status_code == 404:
            qa3.not_landed(f"/api/robotics on the app at {qa3.BASE}")
        yield c


@pytest.fixture(scope="session")
def status() -> dict:
    """`status --json` once per run (instant read; health may change between reads, names and chips do not)."""
    r = qa3.run(["status", "--json"], timeout=120)
    assert r.code == 0, r.text[-2000:]
    return r.doc


@pytest.fixture(scope="session")
def policy(status) -> dict:
    """The one robot policy that serves and answers (X-VLA on chip 3 today), read-only."""
    rows = [m for m in status["models"] if m["role"] == "policy" and m["health"] in ("ready", "busy")]
    if not rows:
        qa3.unavailable("no robot policy is serving (tt robotics status shows none ready)")
    if len(rows) > 1:
        pytest.skip(f"several policies serve ({', '.join(m['name'] for m in rows)}); the MODEL-less checks need one")
    return rows[0]


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == "call" or (rep.when == "setup" and rep.outcome != "passed"):
        row = next((m.args[0] for m in item.iter_markers("row")), None)
        reason = None
        if rep.skipped and isinstance(rep.longrepr, tuple):
            reason = rep.longrepr[2]
        elif rep.failed and hasattr(rep.longrepr, "reprcrash"):
            reason = str(rep.longrepr.reprcrash.message)[:1500]
        RESULTS.append({"test": item.nodeid, "row": row, "outcome": rep.outcome, "seconds": round(rep.duration, 2),
                        "reason": reason})


def pytest_sessionfinish(session, exitstatus):
    if not RESULTS:
        return
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    (RUN_DIR / "results.json").write_text(json.dumps(
        {"cli": qa3.CLI, "url": qa3.BASE, "strict": qa3.STRICT, "owner": qa3.HARDWARE_OWNER, "load": qa3.LOAD,
         "results": RESULTS}, indent=1))
    lines = [f"| {r['row'] or ''} | `{r['test'].split('::')[-1]}` | {r['outcome']} | {r['reason'] or ''} |" for r in RESULTS]
    (RUN_DIR / "results.md").write_text("| Row | Test | Outcome | Why |\n|---|---|---|---|\n" + "\n".join(lines) + "\n")
    print(f"\nqa v3: record in {RUN_DIR}")
