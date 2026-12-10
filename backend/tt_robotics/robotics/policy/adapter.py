# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The one documented exception to "no per-model code" (v3 D8): X-VLA's server, until its bundle adopts the contract.

`changh95/xvla-base-p150` (65eed418) answers `/info` in prose (`io`, `limits`), takes an unnamed list of 1 or 3
images and a flat state list, returns a `[30 x 20]` action array in raw model space, has `/reset` but no `/demo`,
and reports `timing_ms.inference` (the policy call: the device plus the vision encoder's convolutions on the host
CPU) where the contract has `device`. `XVLAClient` reads that shape and presents it through the contract,
"reduced":

- `/info` -> cameras `image`, `image2`, `image3` (one frame each, any size), one state group `state` (the base
  checkpoint's 8 values; the server takes 1 to 20), one action group `actions` (20 wide, ee6d raw model space),
  horizon 30;
- `/demo` -> made here: the server's own warm-up input (a grey 256x256 frame in every slot, 8 zero states) with
  "push the T"; there is no expected output to compare with;
- `/predict` -> the request goes out in X-VLA's shape; `timing_ms.device` is its `inference`.

Detection reads the shape, never a model name: `/info` without `inputs` but with `io` and `limits.chunk_size`.
The patch that makes the bundle follow the contract (and this module unnecessary) is in the policy card's evidence.
"""
from __future__ import annotations

import base64
import io
import re
from typing import Any

from . import contract
from .client import PolicyClient

VIEWS = ("image", "image2", "image3")
NOTES = [
    "X-VLA through TT-Robotics' adapter (reduced contract): its server does not publish structured inputs or a demo.",
    ("Actions are raw model-space ee6d values of the base checkpoint (xyz 3, rotation 6, gripper 1, then a second "
     "slot of 10), not robot units."),
    "timing_ms.device is X-VLA's timing_ms.inference: the policy call, including the vision encoder on the host CPU.",
    "The demo request is made by the adapter (a grey frame in every view, zero state); there is no expected output.",
]


def is_xvla_shape(info: Any) -> bool:
    return (isinstance(info, dict) and "inputs" not in info and isinstance(info.get("io"), dict)
            and isinstance(info.get("limits"), dict) and "chunk_size" in info["limits"])


def _grey_png(side: int = 256) -> str:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (side, side), (127, 127, 127)).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


class XVLAClient(PolicyClient):
    contract = "reduced"

    def __init__(self, transport, raw_info: dict):
        super().__init__(transport, raw_info)
        lim = raw_info.get("limits") or {}
        state_text = str(((raw_info.get("io") or {}).get("request") or {}).get("state", ""))
        m = re.search(r"default:\s*(\d+)", state_text)
        self.views = VIEWS[: int((lim.get("views") or [1, 3])[-1])]
        self.state_width = int(m.group(1)) if m else 8
        self.max_state = int(lim.get("max_state_dim") or 20)
        self.horizon = int(lim.get("chunk_size") or 30)
        self.action_width = int(lim.get("action_dim") or 20)
        self.notes = list(NOTES)

    def info(self) -> contract.Info:
        raw = self.raw_info()
        return contract.parse("info", {
            "model": raw.get("model", "X-VLA"), "name": "xvla-base-p150", "status": raw.get("status"),
            "inputs": {
                "cameras": list(self.views), "frames_per_camera": 1,
                "image_side_bounds": [8, 4096],          # the card: any size, at least 8x8; resized to 224x224
                "state_groups": {"state": self.state_width},
                "state_units": {"state": f"robot proprio state, {self.state_width} values (the server takes 1 to "
                                         f"{self.max_state})"},
                "action_groups": {"actions": self.action_width}, "action_horizon": self.horizon,
                "action_units": {"actions": "raw model space (ee6d), not robot units"},
            },
            "outputs": {"timing_ms": ["preprocess", "inference", "total"]},
            "notes": list(raw.get("notes") or []) + self.notes,
        })

    def demo(self) -> contract.Demo:
        frame = _grey_png()
        return contract.parse("demo", {"request": {
            "images": {v: frame for v in self.views}, "state": {"state": [0.0] * self.state_width},
            "instruction": "push the T", "seed": 0}})

    def wire(self, body: dict) -> dict:
        images = body.get("images") or {}
        frames = []
        for v in self.views:
            f = images.get(v)
            frames.append(f[-1] if isinstance(f, list) and f else f)
        state = (body.get("state") or {}).get("state")
        if isinstance(state, list) and state and isinstance(state[0], list):
            state = state[-1]
        out = {"images": frames, "instruction": body.get("instruction"), "state": state}
        for k in ("seed", "domain_id", "num_denoising_steps"):
            if k in body:
                out[k] = body[k]
        return out

    def answer(self, doc: Any) -> Any:
        if not isinstance(doc, dict) or not isinstance(doc.get("actions"), list):
            return doc
        t = dict(doc.get("timing_ms") or {})
        if "inference" in t and "device" not in t:
            t["device"] = t["inference"]
        rest = {k: v for k, v in doc.items() if k not in ("actions", "timing_ms")}
        return {**rest, "actions": {"actions": doc["actions"]}, "action_horizon": doc.get("chunk_size", self.horizon),
                "timing_ms": t}


def adapt(client: PolicyClient) -> PolicyClient:
    """`client` itself when `/info` follows the contract; the X-VLA adapter when it is in X-VLA's shape."""
    raw = client.raw_info()
    if is_xvla_shape(raw):
        return XVLAClient(client.transport, raw)
    return client
