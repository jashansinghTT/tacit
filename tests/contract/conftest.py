# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The tt contract tests run against a throwaway TT_ROBOTICS_HOME, set before anything imports tt_robotics.config."""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="tt-robotics-contract-"))
os.environ["TT_ROBOTICS_HOME"] = str(_TMP / "home")
os.environ.pop("TT_ROBOTICS_DATA", None)
os.environ.pop("TT_ROBOTICS_URL", None)
os.environ["TT_ROBOTICS_SEED"] = "0"
sys.path.insert(0, str(Path(__file__).parent))

import pytest  # noqa: E402

from tt_robotics import config  # noqa: E402


@pytest.fixture(autouse=True)
def _no_real_chips(monkeypatch, tmp_path):
    """Stack bring-ups also look at the driver's chip holders, take a box-wide lock and look for the vision build in
    the user's other homes: never the real ones here."""
    from tt_robotics.robotics import chips, stacks
    monkeypatch.setenv("HOME", str(tmp_path / "user"))
    monkeypatch.setattr(stacks, "_chip_holders", lambda: {})
    monkeypatch.setattr(chips, "LOCKS", tmp_path)


@pytest.fixture(autouse=True)
def _no_real_tt(monkeypatch, tmp_path):
    """No contract test runs a `tt`: what tt would say is stubbed where it is read. TT_ROBOTICS_TT names a stand-in that
    notes its arguments and fails, so a test that reaches it fails here, on every box, instead of passing or failing
    with whatever tt the box has installed (e2e-new-3: two demo up tests read the real tt's catalog). A test that needs
    a tt sets its own TT_ROBOTICS_TT."""
    calls = tmp_path / "tt-calls.txt"
    tt = tmp_path / "no-tt" / "tt"
    tt.parent.mkdir()
    tt.write_text(f'#!/bin/sh\necho "tt $*" >> "{calls}"\necho "a contract test ran tt" >&2\nexit 97\n')
    tt.chmod(0o755)
    monkeypatch.setenv("TT_ROBOTICS_TT", str(tt))
    yield
    if calls.exists():
        pytest.fail(f"this test ran tt (stub what it reads instead): {calls.read_text().strip()}", pytrace=False)


@pytest.fixture(autouse=True)
def _clean_run_dir():
    shutil.rmtree(config.RUN_DIR, ignore_errors=True)
    yield
    shutil.rmtree(config.RUN_DIR, ignore_errors=True)


def pytest_sessionfinish(session, exitstatus):  # noqa: ARG001
    shutil.rmtree(_TMP, ignore_errors=True)
