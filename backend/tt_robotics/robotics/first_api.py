# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""GET /api/robotics/first: the first screen's document, what `tt robotics --json` prints (v3 D40, D43, CONTRACT 3)."""
from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api/robotics", tags=["robotics"])


@router.get("/first")
def get_first() -> dict:
    """What runs on this box (one entry per model group), the web app, the `ssh -L` line, three commands to try in
    stage order and whether nothing of the person's own runs yet (`newcomer`). An instant read: what `status` reads,
    without health probes; no chip opened, no network. Commands are written `tt robotics …`, as every page writes
    them."""
    from ..cli.first_screen import gather
    return gather("tt robotics")
