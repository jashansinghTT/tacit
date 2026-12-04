# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The bridge's wire format (the `tt_rsl_rl` pattern): ZeroMQ REQ/REP, one multipart message per call.

    part 0     JSON header: {"v": 1, "op" | "ok", ..., "arrays": [{"name", "dtype", "shape"}, ...]}
    part 1..n  the arrays' raw little-endian bytes, in header order (float32 for every array here)

No pickle: either side can be written in another language. Requests: `info`, `reset {seed, split}`,
`step` (array `action`), `close`. Replies: `{"ok": true, ...}` with arrays, or `{"ok": false, "error"}`.
"""

from __future__ import annotations

import json

import numpy as np

VERSION = 1
OBS = "obs"
STATE = "state"
ACTION = "action"
STATE_NAMES = ["tcp_x", "tcp_y", "tcp_z", "gripper_yaw", "finger_width", "gripper_command"] + \
    [f"q{i}" for i in range(1, 8)] + ["finger_left", "finger_right"]
ACTION_NAMES = ["tcp_target_x", "tcp_target_y", "tcp_target_z", "yaw_goal", "grip"]


class ProtocolError(ValueError):
    """A message does not follow the bridge's format."""


def encode(header: dict, arrays: dict[str, np.ndarray] | None = None) -> list[bytes]:
    arrays = arrays or {}
    meta, parts = [], []
    for name, a in arrays.items():
        a = np.ascontiguousarray(a, dtype="<f4")
        meta.append({"name": name, "dtype": "float32", "shape": list(a.shape)})
        parts.append(a.tobytes())
    return [json.dumps({"v": VERSION, **header, "arrays": meta}).encode()] + parts


def decode(frames: list[bytes]) -> tuple[dict, dict[str, np.ndarray]]:
    if not frames:
        raise ProtocolError("empty message")
    try:
        header = json.loads(frames[0])
    except (ValueError, UnicodeDecodeError) as e:
        raise ProtocolError(f"the first part is not a JSON header ({e})") from e
    if header.get("v") != VERSION:
        raise ProtocolError(f"protocol version {header.get('v')!r}, expected {VERSION}")
    meta = header.pop("arrays", [])
    if len(meta) != len(frames) - 1:
        raise ProtocolError(f"the header names {len(meta)} arrays but {len(frames) - 1} parts follow")
    arrays = {}
    for m, buf in zip(meta, frames[1:]):
        if m.get("dtype") != "float32":
            raise ProtocolError(f"array {m.get('name')!r} is {m.get('dtype')}, only float32 is accepted")
        shape = tuple(int(x) for x in m["shape"])
        if len(buf) != 4 * int(np.prod(shape, dtype=np.int64)):
            raise ProtocolError(f"array {m['name']!r}: {len(buf)} bytes for shape {list(shape)}")
        arrays[m["name"]] = np.frombuffer(buf, dtype="<f4").reshape(shape).copy()
    return header, arrays
