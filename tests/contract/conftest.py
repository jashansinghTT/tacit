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
def _clean_run_dir():
    shutil.rmtree(config.RUN_DIR, ignore_errors=True)
    yield
    shutil.rmtree(config.RUN_DIR, ignore_errors=True)


def pytest_sessionfinish(session, exitstatus):  # noqa: ARG001
    shutil.rmtree(_TMP, ignore_errors=True)
