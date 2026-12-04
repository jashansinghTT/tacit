# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Robot artifacts on disk: the task, datasets, training runs, evaluations and exports of a skill.

    <data>/skills/<skill_id>/robot/task.json
    <data>/skills/<skill_id>/robot/{datasets/ds_*, runs/tr_*, evals/ev_*, exports/ex_*}/manifest.json

A manifest is written when the job is created (`status: queued`) and rewritten as it runs and
when it ends, so listings show work in progress. Ids are globally unique, so an artifact is found
by id alone (`find`).
"""
from __future__ import annotations

import time
from pathlib import Path

from ..config import SKILLS
from ..storage import check_id, new_id, read_json, write_json

KINDS = {"ds": "datasets", "tr": "runs", "ev": "evals", "ex": "exports"}
ACTIVE = ("queued", "running", "cancelling")


def robot_root(skill_id: str) -> Path:
    d = SKILLS / check_id(skill_id) / "robot"
    d.mkdir(parents=True, exist_ok=True)
    return d


def kind_of(art_id: str) -> str:
    prefix = check_id(art_id).split("_", 1)[0]
    if prefix not in KINDS:
        raise KeyError(f"{art_id} is not a robot artifact id")
    return prefix


def create(prefix: str, skill_id: str, **fields) -> tuple[str, Path, dict]:
    """A new artifact directory with its first manifest. Returns (id, dir, manifest)."""
    art_id = new_id(prefix)
    d = robot_root(skill_id) / KINDS[prefix] / art_id
    d.mkdir(parents=True, exist_ok=True)
    m = {"id": art_id, "skill_id": skill_id, "status": "queued", "created_at": _now(), **fields}
    save(d, m)
    return art_id, d, m


def save(d: Path, manifest: dict) -> dict:
    manifest["updated_at"] = _now()
    write_json(d / "manifest.json", manifest)
    return manifest


def update(d: Path, **fields) -> dict:
    m = read_json(d / "manifest.json") or {}
    m.update(fields)
    return save(d, m)


def find(art_id: str) -> tuple[str, Path] | None:
    """(skill_id, dir) of an artifact, or None."""
    sub = KINDS[kind_of(art_id)]
    for p in SKILLS.glob(f"*/robot/{sub}/{art_id}/manifest.json"):
        return p.parents[3].name, p.parent
    return None


def get(art_id: str) -> dict | None:
    hit = find(art_id)
    return read_json(hit[1] / "manifest.json") if hit else None


def listing(skill_id: str, prefix: str, limit: int = 50) -> list[dict]:
    """Manifests of one kind for a skill, newest first."""
    d = robot_root(skill_id) / KINDS[prefix]
    rows = [m for m in (read_json(p) for p in d.glob("*/manifest.json")) if m]
    rows.sort(key=lambda m: m.get("created_at", ""), reverse=True)
    return rows[:limit]


def newest(skill_id: str, prefix: str, status: str | None = None) -> dict | None:
    for m in listing(skill_id, prefix):
        if status is None or m.get("status") == status:
            return m
    return None


def mark_interrupted() -> int:
    """Artifacts left queued or running by a backend restart become failed. Returns how many."""
    n = 0
    for sub in KINDS.values():
        for p in SKILLS.glob(f"*/robot/{sub}/*/manifest.json"):
            m = read_json(p) or {}
            if m.get("status") in ACTIVE:
                m.update(status="failed", error="interrupted by a backend restart")
                save(p.parent, m)
                n += 1
    return n


def _now() -> str:
    t = time.time()
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t)) + f".{int(t * 1000) % 1000:03d}Z"
