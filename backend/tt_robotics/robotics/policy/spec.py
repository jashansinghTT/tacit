# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt robotics spec` (DEVSTACK-682): what a served policy expects and returns, read from its `/info` alone.

    spec = describe(client.info(), url=client.url, contract=client.contract)

No model is named here: GR00T N1.5, N1.6 and N1.7 (and anything else on the contract) describe themselves.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from .contract import Info


@dataclass
class Camera:
    name: str
    frames: int
    offsets_steps: list[int] | None      # frame offsets in dataset steps, oldest first ([-15, 0])
    spacing_s: float | None              # seconds between frames, when the server gives its fps
    size: str                            # accepted sizes in words
    canonical_wh: list[int] | None       # [width, height] the model was validated at


@dataclass
class Group:
    name: str
    width: int
    units: str | None = None
    steps: int | None = None             # state only: rows per group


@dataclass
class Spec:
    model: str
    name: str | None
    url: str
    contract: str                        # "full" or "reduced" (through the adapter)
    embodiment: str | None
    cameras: list[Camera]
    state: list[Group]
    instruction: dict                    # {"max_chars": int | None, "token_budget": int | None}
    actions: list[Group]
    horizon: int
    fps: float | None
    chunk_s: float | None                # horizon / fps: how much motion one chunk holds
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _size_words(inp) -> str:
    fs = inp.frame_sizes
    if fs and fs.accepted_aspect_ratio_w_over_h:
        lo, hi = fs.accepted_aspect_ratio_w_over_h
        words = f"landscape, width/height {lo}-{hi}"
        if fs.accepted_examples:
            words += f" ({fs.accepted_examples[0].split(',')[0].split('(')[0].strip()})"
    else:
        words = "any size"
    if inp.image_side_bounds:
        lo, hi = inp.image_side_bounds
        words += f", sides {lo}-{hi} px"
    return words


def describe(info: Info, url: str = "", contract: str = "full", notes: list[str] | None = None) -> Spec:
    inp = info.inputs
    hw = inp.canonical_image_hw
    deltas = inp.video_delta_indices
    spacing = None
    if inp.fps and deltas and len(deltas) > 1:
        spacing = round((deltas[1] - deltas[0]) / inp.fps, 4)
    cams = [Camera(name=c, frames=inp.frames_per_camera, offsets_steps=list(deltas) if deltas else None,
                   spacing_s=spacing, size=_size_words(inp), canonical_wh=[hw[1], hw[0]] if hw else None)
            for c in inp.cameras]
    su, au = inp.state_units or {}, inp.action_units or {}
    out_notes = list(notes if notes is not None else (info.notes or []))
    if info.outputs and info.outputs.actions:
        out_notes.append(f"actions: {info.outputs.actions}")
    return Spec(
        model=info.model, name=info.name, url=url, contract=contract, embodiment=inp.embodiment,
        cameras=cams,
        state=[Group(g, w, su.get(g), inp.state_steps) for g, w in inp.state_groups.items()],
        instruction={"max_chars": inp.max_instruction_chars, "token_budget": inp.instruction_token_budget},
        actions=[Group(g, w, au.get(g)) for g, w in inp.action_groups.items()],
        horizon=inp.action_horizon, fps=inp.fps,
        chunk_s=round(inp.action_horizon / inp.fps, 4) if inp.fps else None,
        notes=out_notes,
    )
