# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Replace a file whole while other threads or processes may write it too.

Each writer writes a temp file of its own in the same directory, then `os.replace` puts it in place: a reader sees the
old file or the new one, never part of one, and the last writer wins. A fixed temp name (`path.part`) is shared by
every writer: one writer's rename took the file another was still writing, whose rename then failed with
FileNotFoundError (GET /api/robotics/models answered 500 when the Models page read tt's catalog twice at once).
"""
from __future__ import annotations

import contextlib
import os
import tempfile
from pathlib import Path


def write(path: Path, data: str | bytes) -> None:
    """Replace `path` with `data` (text as UTF-8). Its directory must exist; the temp file is removed if anything
    fails."""
    raw = data.encode() if isinstance(data, str) else data
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".part")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise
