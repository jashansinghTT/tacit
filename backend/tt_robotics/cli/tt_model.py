# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Which tt-model TT-Robotics drives (ttcli.md D2): `TT_ROBOTICS_TT_MODEL` (tt sets it to its own pinned tt-model),
else `tt-model` on PATH, but only if its cohost kind runs on the tt-cohost package, as the vision and speech
images do (tt-model-manager main d121c50 or newer)."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from .ui import Failure


def find() -> Path:
    p = os.environ.get("TT_ROBOTICS_TT_MODEL") or shutil.which("tt-model")
    if not p or not Path(p).exists():
        raise Failure("tt-model is not installed", detail="TT-Robotics serves its models with tt-model.",
                      consequence="Nothing was built or served.",
                      actions=["Run TT-Robotics through tt: tt launch tacit", "Or point TT_ROBOTICS_TT_MODEL at a tt-model with the cohost kind"])
    return Path(p)


def venv(tt_model: Path) -> Path:
    """The tool's own virtualenv (its Python has tt_kernel): `realpath(tt-model)/../..`."""
    return Path(os.path.realpath(tt_model)).parent.parent


# The images launch `python -m tt_cohost.launch`; a tt-model from before tt-cohost (feat/cohost-runtime) runs
# `tt_kernel.cohost.launch` instead, which they do not contain.
COHOST_CHECK = 'from tt_kernel.launchers import launcher_for as f; assert f("cohost").LAUNCH_MODULE == "tt_cohost.launch"'


def has_cohost(tt_model: Path) -> bool:
    py = venv(tt_model) / "bin" / "python"
    try:
        r = subprocess.run([str(py), "-I", "-c", COHOST_CHECK], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0


def require_cohost() -> Path:
    tm = find()
    if not has_cohost(tm):
        raise Failure("This tt-model cannot serve co-host groups",
                      detail=f"{tm} has no cohost kind on the tt-cohost runtime (tt-model-manager main d121c50 or newer).",
                      consequence="The vision and speech groups need it; nothing was built or served.",
                      actions=["Run TT-Robotics through tt (it passes a cohost-capable tt-model): tt launch tacit",
                               "Or set TT_ROBOTICS_TT_MODEL to a tt-model from tt-model-manager main"])
    return tm
