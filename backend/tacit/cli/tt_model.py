"""Which tt-model Tacit drives (ttcli.md D2): `TACIT_TT_MODEL` (tt sets it to its own pinned tt-model),
else `tt-model` on PATH, but only if it carries the co-host runtime the vision and speech groups need."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from .ui import Failure


def find() -> Path:
    p = os.environ.get("TACIT_TT_MODEL") or shutil.which("tt-model")
    if not p or not Path(p).exists():
        raise Failure("tt-model is not installed", detail="Tacit serves its models with tt-model.",
                      consequence="Nothing was built or served.",
                      actions=["Run Tacit through tt: tt launch tacit", "Or point TACIT_TT_MODEL at a tt-model with the cohost kind"])
    return Path(p)


def venv(tt_model: Path) -> Path:
    """The tool's own virtualenv (its Python has tt_kernel): `realpath(tt-model)/../..`."""
    return Path(os.path.realpath(tt_model)).parent.parent


def has_cohost(tt_model: Path) -> bool:
    py = venv(tt_model) / "bin" / "python"
    try:
        r = subprocess.run([str(py), "-I", "-c", "import tt_kernel.cohost"], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0


def require_cohost() -> Path:
    tm = find()
    if not has_cohost(tm):
        raise Failure("This tt-model cannot serve co-host groups", detail=f"{tm} has no tt_kernel.cohost.",
                      consequence="The vision and speech groups need it; nothing was built or served.",
                      actions=["Run Tacit through tt (it passes a cohost-capable tt-model): tt launch tacit",
                               "Or set TACIT_TT_MODEL to tt-model-manager with the cohost kind"])
    return tm
