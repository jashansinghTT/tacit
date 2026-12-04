# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""People and consent (CONTRACT 2b): personas leave the UI, so the expert on a skill and the trainee in a
lesson are free-text names, and a skill carries the expert's consent.

A name becomes a person row (`x_<slug>`) so lists and progress show it; responses keep the object shape
`{id, name, title}` both web UIs read. Consent is stored with the contract's keys (`motion_data`, `video`,
`by`, `at`) and, mirrored, the v1 keys (`motion`, `raw_video`, `signed_by`, `signed_at`) so older clients
keep working. Exporting a person's motion needs `motion_data` (`require_consent`, 409 `consent_required`).
"""
from __future__ import annotations

import re

from .db import User, now, session


class ConsentRequired(Exception):
    def __init__(self, skill_id: str):
        super().__init__(f"The expert has not consented to the use of their motion data in skill {skill_id}")
        self.skill_id = skill_id


def person_id(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "", name.lower())[:16] or "person"
    return f"x_{slug if len(slug) >= 2 else slug + '0'}"


def ensure_person(name: str, role: str, title: str = "") -> dict:
    """The person for a free-text name (created once, so summaries and progress can show it)."""
    name = " ".join(str(name).split())[:120]
    if not name:
        raise ValueError("a name is required")
    pid = person_id(name)
    with session() as s:
        u = s.get(User, pid)
        if u is None:
            s.add(User(id=pid, name=name, role=role, title=title))
            s.commit()
        elif title and u.title != title:
            u.title = title
            s.add(u)
            s.commit()
    return {"id": pid, "name": name, "title": title}


def consent(motion_data: bool, video: bool = False, by: str | None = None, at: str | None = None, legacy: dict | None = None) -> dict:
    """A consent record with the contract's keys and the v1 keys kept in step (`at`: when it was given)."""
    out = dict(legacy or {})
    out.update({"motion_data": bool(motion_data), "video": bool(video), "by": by, "at": at,
                "motion": bool(motion_data), "raw_video": bool(video), "signed_by": by, "signed_at": at})
    out.setdefault("gaze", bool(motion_data))
    out.setdefault("voice_text", bool(motion_data))
    return out


def view(c: dict | None) -> dict:
    """Any stored consent (v1 or v2 keys) with both key sets filled in."""
    c = dict(c or {})
    motion = c.get("motion_data", c.get("motion", False))
    video = c.get("video", c.get("raw_video", False))
    return consent(motion, video, c.get("by", c.get("signed_by")), c.get("at", c.get("signed_at")) or None, legacy=c) \
        if c else consent(False, False, None, None)


def update(current: dict | None, change: dict, default_by: str | None) -> dict:
    """Apply a PATCH (`{motion_data?, video?, by?}`, or the v1 keys) to a consent record."""
    cur = view(current)
    motion = change.get("motion_data", change.get("motion", cur["motion_data"]))
    video = change.get("video", change.get("raw_video", cur["video"]))
    by = change.get("by") or change.get("signed_by") or default_by or cur.get("by")
    return consent(bool(motion), bool(video), by, now(), legacy={k: v for k, v in cur.items() if k in ("gaze", "voice_text")})


def require_consent(skill: dict) -> None:
    """Call before exporting a person's motion (a skill, human demonstrations): 409 `consent_required` otherwise."""
    if not view(skill.get("consent")).get("motion_data"):
        raise ConsentRequired(skill.get("id", "?"))
