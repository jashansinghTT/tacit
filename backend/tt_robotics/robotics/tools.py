# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The tools the robotics commands drive, found the way the tt forwarder hands them over (v3 D16, CONTRACT 1).

`tt robotics …` sets `TT_ROBOTICS_TT` to the `tt` that is running and `TT_ROBOTICS_TT_MODEL` to tt's pinned tt-model.
Run directly: the `tt` on PATH, and tt's own tt-model install before the one on PATH (on this box the PATH one is
older and has no `deploy`).
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

TT_INSTALLED_TT_MODEL = Path.home() / ".local" / "share" / "tenstorrent" / "bin" / "tt-model"


def tt() -> str:
    """The `tt` to run `tt serve` and `tt model …` with."""
    return os.environ.get("TT_ROBOTICS_TT") or shutil.which("tt") or "tt"


def tt_model() -> str | None:
    """The tt-model to run `tt-model deploy …` with: TT_ROBOTICS_TT_MODEL, else tt's install, else PATH."""
    for p in (os.environ.get("TT_ROBOTICS_TT_MODEL"), str(TT_INSTALLED_TT_MODEL), shutil.which("tt-model")):
        if p and Path(p).is_file():
            return p
    return None


def has_deploy(tt_model_path: str) -> bool:
    """Whether this tt-model has `deploy` (tt-model-manager d121c50 and newer)."""
    try:
        return subprocess.run([tt_model_path, "deploy", "--help"], capture_output=True, timeout=60,
                              stdin=subprocess.DEVNULL, check=False).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
