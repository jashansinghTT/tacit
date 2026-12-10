# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The tools the robotics commands drive, found the way the tt forwarder hands them over (v3 D16, CONTRACT 1).

`tt robotics …` sets `TT_ROBOTICS_TT` to the `tt` that is running; run directly, the `tt` on PATH is used.
"""
from __future__ import annotations

import os
import shutil


def tt() -> str:
    """The `tt` to run `tt serve` and `tt model …` with."""
    return os.environ.get("TT_ROBOTICS_TT") or shutil.which("tt") or "tt"
