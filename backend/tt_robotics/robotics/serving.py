# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Serving one model: `tt robotics serve MODEL` is `tt serve MODEL` with the same flags (v3 D6, DEVSTACK-676).

tt does the work and the talking: its checklist, its confirmation for an unverified community bundle, its ready
card. TT-Robotics adds only what tt cannot know: the device config for a catalog model (v3 D17: tt would otherwise
probe the chips with tt-smi; a bundle id never probes, and there `--device` only draws a warning), and the next
steps for a robot policy.
"""
from __future__ import annotations

from . import catalog, tools

#: `tt serve`'s flags that TT-Robotics names in its own help, in the order they are passed on.
FLAGS = ("device_id", "port", "profile", "yes", "dry_run", "detach", "offline", "json")


def is_bundle(model: str) -> bool:
    """A tt-model bundle id (`namespace/name`) or a local package's manifest: tt serves it through tt-model."""
    return "/" in model or model.endswith(".json")


def serve_argv(model: str, *, device_id: int | None = None, port: int | None = None, profile: str | None = None,
               yes: bool = False, dry_run: bool = False, detach: bool = False, offline: bool = False, json: bool = False,
               extra: list[str] | tuple[str, ...] = ()) -> list[str]:
    """The `tt serve` command for these flags, spelled as tt takes them (`device_id` is tt-model's `--device-id`,
    which tt passes through for a bundle). `extra` goes last, unchanged."""
    argv = [tools.tt(), "serve", model]
    if device_id is not None:
        argv += ["--device-id", str(device_id)]
    if port is not None:
        argv += ["--port", str(port)]
    if profile:
        argv += ["--profile", profile]
    argv += [flag for flag, on in (("--yes", yes), ("--dry-run", dry_run), ("--detach", detach), ("--offline", offline),
                                   ("--json", json)) if on]
    extra = list(extra)
    if not is_bundle(model) and "--device" not in extra:
        device = catalog.device_config()
        if device:
            argv += ["--device", device]
    return argv + extra


def role_of(model: str) -> str | None:
    """`policy`, `perception` or None, from the catalog copy `tt robotics list` keeps (no tt call): what next steps
    to suggest after a serve."""
    known = catalog.cached_roles()
    if model in known:
        return known[model]
    return "policy" if model in catalog.KNOWN_POLICIES else None


def running_container(model: str, container: str | None = None):
    """The running tt-model container serving `model` (by name when tt named it, else by its repo label), or None.
    Read from docker's container list (never from the chips, v3 D17)."""
    from .. import board
    try:
        live = [c for c in board.Box().containers() if c.running]
    except board.DockerUnavailable:
        return None
    return next((c for c in live if container and c.name == container), None) or \
        next((c for c in live if c.labels.get("org.tenstorrent.tt-model.repo") == model), None)
