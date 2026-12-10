# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Which tt-model TT-Robotics drives (v3 D16): `TT_ROBOTICS_TT_MODEL` (tt sets it to its own pinned tt-model), else
tt's own install, else `tt-model` on PATH; its cohost kind must run on the tt-cohost package, as the vision and
speech images do, and the reference stack needs its `deploy` (tt-model-manager main d121c50 or newer)."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .ui import Failure


def find() -> Path:
    from ..robotics import tools
    p = tools.tt_model()
    if not p:
        raise Failure("tt-model is not installed", detail="TT-Robotics serves its models with tt-model.",
                      consequence="Nothing was built or served.",
                      actions=["Run TT-Robotics through tt (it installs its tt-model): tt robotics demo up",
                               "Or point TT_ROBOTICS_TT_MODEL at a tt-model from tt-model-manager main"])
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


def require_cohost(deploy: bool = False) -> Path:
    """A tt-model with the cohost kind (and `deploy`, when asked), or a card naming what to install."""
    from ..robotics import tools
    tm = find()
    for missing, ok in (("cohost kind on the tt-cohost runtime", has_cohost(tm)),
                        ("`deploy`", not deploy or tools.has_deploy(str(tm)))):
        if not ok:
            raise Failure(f"This tt-model has no {missing}",
                          detail=f"{tm} is older than tt-model-manager main d121c50.",
                          consequence="The reference stack needs it; nothing was built or served.",
                          actions=["Run TT-Robotics through tt (it passes the tt-model it pins): tt robotics demo up",
                                   "Or set TT_ROBOTICS_TT_MODEL to a tt-model from tt-model-manager main"])
    return tm
