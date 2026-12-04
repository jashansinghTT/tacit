# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Point the backend at a throwaway data dir before anything imports tt_robotics.config."""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="tt-robotics-test-"))
os.environ["TT_ROBOTICS_HOME"] = str(_TMP / "home")
os.environ["TT_ROBOTICS_DATA"] = str(_TMP)
os.environ["TT_ROBOTICS_SEED"] = "0"
# MediaPipe model files are large; reuse the real ones.
_real_models = Path(__file__).resolve().parents[2] / "data" / "models"
(_TMP / "models").mkdir(parents=True, exist_ok=True)
for f in _real_models.glob("*.task"):
    dst = _TMP / "models" / f.name
    if not dst.exists():
        os.symlink(f, dst)

from tt_robotics import config  # noqa: E402  (after the environment above)

config.ensure_dirs()  # the app makes these when it starts; some fixtures write samples before that

FIXTURES = Path(__file__).parent / "fixtures"


def pytest_sessionfinish(session, exitstatus):  # noqa: ARG001
    shutil.rmtree(_TMP, ignore_errors=True)
