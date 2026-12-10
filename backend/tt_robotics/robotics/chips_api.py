# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""GET /api/robotics/chips: who holds each chip, read the way `tt robotics train` reads it (v3 CONTRACT 3)."""
from __future__ import annotations

from fastapi import APIRouter

from . import chips

router = APIRouter(prefix="/api/robotics", tags=["robotics"])


@router.get("/chips")
def get_chips() -> dict:
    """Every chip: free or its holder (a model container, a container, a process, a TT-Robotics run, or unknown),
    the telemetry readers watching it, and card type, temperature and power from sysfs. Nothing is opened."""
    return {"chips": chips.board()}
