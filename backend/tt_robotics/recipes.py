# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Recipes: which model group runs on which chip, served how, and where each member listens.

A recipe is a TOML file in `tt_robotics/_recipes` (or `backend/tt_robotics/recipes` in a checkout). Reading one
touches no network and probes nothing, so `tt-robotics recipes --json` stays fast.
"""
from __future__ import annotations

import tomllib
from pathlib import Path

from .config import HOME, RECIPES_DIR


def paths() -> list[Path]:
    return sorted(RECIPES_DIR.glob("*.toml"))


def load(name_or_path: str = "default") -> dict:
    """A recipe by name (`default`) or by path, with derived fields filled in."""
    p = Path(name_or_path).expanduser()
    if not (p.suffix == ".toml" and p.exists()):
        p = RECIPES_DIR / f"{name_or_path}.toml"
    with p.open("rb") as f:
        r = tomllib.load(f)
    r.setdefault("name", p.stem)
    r["path"] = str(p)
    for g in r.get("groups", []):
        g["container"] = f"tt-model-{g['manifest_name']}-{g['profile']}"
        g["port"] = min(m["port"] for m in g["members"])
        g["chip_list"] = chips(g["chips"])
        g["optional"] = bool(g.get("optional"))
        if g.get("source") == "local":
            g["manifest_path"] = str(HOME / g["manifest"])
    return r


def chips(spec) -> list[int]:
    """`"0"`, `"0,2"` or `"0-3"` as a list of chip ids."""
    out: list[int] = []
    for part in str(spec).split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def serve_target(group: dict) -> str:
    """What `tt serve` / `tt model logs|stop` take for this group: the bundle id, or the local manifest path."""
    return group["manifest_path"] if group.get("source") == "local" else group["bundle"]
