"""The tt contract tests run against a throwaway TACIT_HOME, set before anything imports tacit.config."""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="tacit-contract-"))
os.environ["TACIT_HOME"] = str(_TMP / "home")
os.environ.pop("TACIT_DATA", None)
os.environ.pop("TACIT_URL", None)
os.environ["TACIT_SEED"] = "0"
sys.path.insert(0, str(Path(__file__).parent))

import pytest  # noqa: E402

from tacit import config  # noqa: E402


@pytest.fixture(autouse=True)
def _clean_run_dir():
    shutil.rmtree(config.RUN_DIR, ignore_errors=True)
    yield
    shutil.rmtree(config.RUN_DIR, ignore_errors=True)


def pytest_sessionfinish(session, exitstatus):  # noqa: ARG001
    shutil.rmtree(_TMP, ignore_errors=True)
