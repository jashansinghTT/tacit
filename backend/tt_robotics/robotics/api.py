# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The Run stage's HTTP API under /api/robotics (v3 CONTRACT 3), and the list of every card's robotics router.

Instant reads call the same library functions as the CLI (v3 D11). A card adds its endpoints in its own module,
`tt_robotics/robotics/<name>_api.py` or `tt_robotics/robotics/<package>/api.py`, with a `router` whose prefix is
/api/robotics; `routers()` finds them, so no card edits app.py or this file for its endpoints.
"""
from __future__ import annotations

import importlib
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from . import catalog

router = APIRouter(prefix="/api/robotics", tags=["robotics"])


def _err(status: int, code: str, message: str, detail: dict | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "detail": detail or {}}})


@router.get("/models")
def models(all: bool = False, cached: bool = False, refresh: bool = False):   # `all`: the query parameter's name
    """`tt robotics list --json`: the robotics rows of tt's catalog, and where and when they were read."""
    try:
        return catalog.list_models(all=all, cached=cached, refresh=refresh).to_dict()
    except catalog.CatalogError as e:
        return _err(502, "catalog_unavailable", str(e), {"evidence": e.evidence,
                                                         "next_step": " ".join(["tt", *e.argv[1:]])})


def routers() -> list[APIRouter]:
    """This module's router, then every other robotics router module that exists, by module name."""
    here = Path(__file__).parent
    names = sorted({p.stem for p in here.glob("*_api.py")} | {f"{p.parent.name}.api" for p in here.glob("*/api.py")})
    return [router] + [importlib.import_module(f"{__package__}.{n}").router for n in names]
