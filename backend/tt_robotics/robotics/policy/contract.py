# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The policy-server contract (DEVSTACK-681, v3 D8): the only thing `spec`, `check` and `bench` read.

The GR00T bundles' server is the standard: `GET /health`, `GET /info` (with a structured `inputs` section),
`GET /demo` (a ready request and its expected output), `POST /predict`, optional `POST /reset`. The models below
say what a server must send and accept; anything else a server adds is allowed and ignored. They are the one
source of the JSON Schemas in `schemas/policy-server/` (`python -m tt_robotics.robotics.policy.contract --write`
regenerates them; a test fails when they drift) and of `docs/POLICY-SERVER.md`.

`validate(kind, doc)` checks one response; `validate_observation(request, inputs)` checks a `/predict` body against
a server's `/info` before it is sent, naming the field (missing camera, wrong frame size, wrong state width).
"""
from __future__ import annotations

import base64
import binascii
import io
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

Width = Annotated[int, Field(ge=1)]
Rows = list[list[float]]
#: one action or state group: rows of `width` floats; a width-1 group may also be a flat list of values
GroupValues = list[list[float]] | list[float]


class _Open(BaseModel):
    """Servers may send more than the contract names; the extra fields are kept and ignored."""

    model_config = ConfigDict(extra="allow")


# ------------------------------------------------------------------------------------------------ GET /health

class Health(_Open):
    """`GET /health`: 200 with `status` "ok" once `/predict` answers; "starting" (or a 503) before."""

    status: Literal["ok", "starting"] = Field(description='"ok" when /predict answers, "starting" before')
    model: str | None = Field(None, description="the served model, e.g. GR00T-N1.7-3B-p150")
    device: str | None = Field(None, description='where it runs, e.g. "blackhole:3" or "cpu"')


# ------------------------------------------------------------------------------------------------ GET /info

class FrameSizes(_Open):
    """Which frame sizes the server accepts, when not every size within `image_side_bounds` is."""

    rule: str | None = Field(None, description="the rule in words")
    accepted_aspect_ratio_w_over_h: tuple[float, float] | None = Field(
        None, description="closed interval of width / height the server accepts")
    accepted_examples: list[str] | None = None


class Inputs(_Open):
    """`/info` -> `inputs`: what one `/predict` request carries and what comes back (GR00T's `ObservationSpec`)."""

    embodiment: str | None = Field(None, description="embodiment tag the server is built for")
    cameras: list[str] = Field(description="camera names, in the model's order (empty: no images)")
    frames_per_camera: int = Field(1, ge=1, description="frames sent per camera, oldest first")
    video_delta_indices: list[int] | None = Field(
        None, description="frame offsets in dataset steps, oldest first, e.g. [-15, 0]")
    fps: float | None = Field(None, gt=0, description="dataset steps per second (frame spacing and action rate)")
    canonical_image_hw: tuple[int, int] | None = Field(None, description="[height, width] the model was validated at")
    image_side_bounds: tuple[int, int] | None = Field(None, description="[min, max] pixels for either side")
    frame_sizes: FrameSizes | None = None
    state_groups: dict[str, Width] = Field(description="state group -> width, in the model's order")
    state_steps: int = Field(1, ge=1, description="rows per state group (history steps)")
    state_units: dict[str, str] | None = Field(None, description="state group -> units or convention")
    max_instruction_chars: int | None = Field(None, ge=0, description="longest instruction accepted, in characters")
    instruction_token_budget: int | None = Field(None, ge=0, description="instruction budget in model tokens")
    action_groups: dict[str, Width] = Field(min_length=1, description="action group -> width, in the model's order")
    action_horizon: int = Field(ge=1, description="actions per group in one chunk")
    action_units: dict[str, str] | None = Field(None, description="action group -> units or convention")

    @model_validator(mode="after")
    def _deltas_match_frames(self) -> Inputs:
        if self.video_delta_indices is not None and len(self.video_delta_indices) != self.frames_per_camera:
            raise ValueError(f"video_delta_indices has {len(self.video_delta_indices)} entries, "
                             f"frames_per_camera is {self.frames_per_camera}")
        return self


class Outputs(_Open):
    actions: str | None = Field(None, description="what the actions mean, in words (units, absolute or relative)")
    timing_ms: list[str] | None = Field(None, description="the keys /predict reports in timing_ms")


class Info(_Open):
    """`GET /info`."""

    model: str = Field(description="display name of the policy")
    name: str | None = Field(None, description="bundle or package name")
    status: Literal["ok", "starting"] | None = None
    inputs: Inputs
    outputs: Outputs | None = None
    notes: list[str] | None = None


# ------------------------------------------------------------------------------------------------ POST /predict

class PredictRequest(_Open):
    """`POST /predict` body: one observation (batch 1). Servers accept their own extra knobs (seed, noise, ...)."""

    images: dict[str, str | list[str]] = Field(
        description="camera -> base64 PNG/JPEG frame, or a list of frames_per_camera frames, oldest first")
    state: dict[str, GroupValues] = Field(description="state group -> width floats, or state_steps rows of them")
    instruction: str = Field(description="the language instruction (a server that does not use one ignores it)")


class Timing(_Open):
    """`timing_ms`: `total` is the server's own time for the request; `device` the accelerator's part of it."""

    total: float = Field(ge=0, description="server time for the request, ms")
    device: float | None = Field(None, ge=0, description="time on the device (or the model's compute), ms")


class PredictResponse(_Open):
    """`POST /predict` answer: one chunk of `action_horizon` actions per group, in the units `/info` names."""

    actions: dict[str, GroupValues] = Field(min_length=1, description="action group -> action_horizon rows of width")
    action_horizon: int = Field(ge=1)
    timing_ms: Timing


# ------------------------------------------------------------------------------------------------ GET /demo

class Gates(_Open):
    smoke_pcc_min_actions: float | None = Field(
        None, ge=-1, le=1, description="lowest Pearson correlation of all actions vs expected that passes")


class Expected(_Open):
    actions: dict[str, GroupValues] = Field(description="the reference chunk for the demo request")
    gates: Gates | None = None


class Demo(_Open):
    """`GET /demo`: a request that passes, and what it should return (optional)."""

    request: PredictRequest
    expected: Expected | None = None


MODELS: dict[str, type[BaseModel]] = {
    "health": Health, "info": Info, "demo": Demo, "predict-request": PredictRequest, "predict-response": PredictResponse,
}
#: PCC gate when a demo ships expected actions without its own
DEFAULT_PCC_MIN = 0.999


# ------------------------------------------------------------------------------------------------ problems

@dataclass
class FieldError:
    """One problem, named by its field: `images.wrist_image_left`, `state.joint_position`, `inputs.cameras`."""

    field: str
    problem: str
    expected: Any = None
    got: Any = None

    def to_dict(self) -> dict:
        return asdict(self)

    def __str__(self) -> str:
        tail = "".join(f"; {k} {v}" for k, v in (("expected", self.expected), ("got", self.got)) if v is not None)
        return f"{self.field}: {self.problem}{tail}"


class ContractError(Exception):
    def __init__(self, kind: str, errors: list[FieldError]):
        self.kind = kind
        self.errors = errors
        super().__init__(f"{kind} does not follow the policy-server contract: " + "; ".join(map(str, errors)))


def _loc(loc: tuple) -> str:
    out = ""
    for part in loc:
        if isinstance(part, int):
            out += f"[{part}]"
        elif part in ("list[float]", "list[list[float]]", "str", "list[str]", "function-after[_deltas_match_frames()]"):
            continue                                   # union branches pydantic names in the path
        else:
            out += ("." if out else "") + str(part)
    return out or "(document)"


def _short(v: Any) -> Any:
    s = json.dumps(v, default=str)
    return v if len(s) <= 80 else s[:77] + "..."


def validate(kind: str, doc: Any) -> list[FieldError]:
    """Problems of one document of `kind` (a key of MODELS) against the contract; [] when it follows it."""
    try:
        MODELS[kind].model_validate(doc)
    except ValidationError as e:
        seen: dict[str, FieldError] = {}
        for err in e.errors():
            field = _loc(err["loc"])
            if field in seen:                          # one line per field, whichever union branch failed
                continue
            got = None if err["type"] == "missing" else _short(err.get("input"))
            seen[field] = FieldError(field, "missing" if err["type"] == "missing" else err["msg"], got=got)
        return list(seen.values())
    return []


def parse(kind: str, doc: Any):
    """The document as its model, or ContractError naming every problem."""
    errors = validate(kind, doc)
    if errors:
        raise ContractError(kind, errors)
    return MODELS[kind].model_validate(doc)


# ------------------------------------------------------------------------------------------------ observations

def rows(values: GroupValues) -> list[list[float]] | None:
    """A group's values as rows: a flat list is one row (state) -- see `action_rows` for actions."""
    if not isinstance(values, list) or not values:
        return None
    if all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in values):
        return [[float(x) for x in values]]
    if all(isinstance(r, list) and r and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in r)
           for r in values):
        return [[float(x) for x in r] for r in values]
    return None


def action_rows(values: GroupValues) -> list[list[float]] | None:
    """An action group as horizon rows: a flat list is a width-1 group (one value per step)."""
    if isinstance(values, list) and values and all(isinstance(x, (int, float)) and not isinstance(x, bool)
                                                   for x in values):
        return [[float(x)] for x in values]
    return rows(values)


def _frame_size(b64: Any) -> tuple[int, int] | None:
    """(width, height) of a base64 PNG/JPEG, None when it is not one."""
    if not isinstance(b64, str) or not b64.strip():
        return None
    payload = b64.strip()
    if payload.startswith("data:") and "," in payload:
        payload = payload.split(",", 1)[1]
    try:
        raw = base64.b64decode(payload, validate=False)
        from PIL import Image

        with Image.open(io.BytesIO(raw)) as im:
            return im.size
    except (binascii.Error, ValueError, OSError):
        return None


def _accepted_sizes(inputs: Inputs) -> str:
    parts = []
    fs = inputs.frame_sizes
    if fs and fs.accepted_aspect_ratio_w_over_h:
        lo, hi = fs.accepted_aspect_ratio_w_over_h
        parts.append(f"width/height in [{lo}, {hi}]")
    if inputs.image_side_bounds:
        lo, hi = inputs.image_side_bounds
        parts.append(f"sides within [{lo}, {hi}] px")
    if inputs.canonical_image_hw:
        h, w = inputs.canonical_image_hw
        parts.append(f"validated at {w}x{h}")
    return ", ".join(parts) or "any size"


def validate_observation(request: Any, inputs: Inputs) -> list[FieldError]:
    """Problems of a `/predict` body against a server's `inputs`, by field, before anything is sent."""
    errors = validate("predict-request", request)
    if errors:
        return errors
    req = PredictRequest.model_validate(request)
    out: list[FieldError] = []
    want = list(inputs.cameras)
    n = inputs.frames_per_camera
    for cam in want:
        if cam not in req.images:
            out.append(FieldError(f"images.{cam}", "missing camera", expected=f"{n} frame(s)", got="nothing"))
    for cam in req.images:
        if cam not in want:
            out.append(FieldError(f"images.{cam}", "unexpected camera", expected=want or "no images"))
    lo_hi = inputs.frame_sizes.accepted_aspect_ratio_w_over_h if inputs.frame_sizes else None
    for cam in (c for c in want if c in req.images):
        frames = req.images[cam]
        frames = [frames] if isinstance(frames, str) else list(frames)
        if len(frames) != n:
            out.append(FieldError(f"images.{cam}", "wrong number of frames", expected=n, got=len(frames)))
        sizes = []
        for i, f in enumerate(frames):
            where = f"images.{cam}" if len(frames) == 1 else f"images.{cam}[{i}]"
            size = _frame_size(f)
            if size is None:
                out.append(FieldError(where, "not a base64 PNG or JPEG image"))
                continue
            sizes.append(size)
            w, h = size
            bad = False
            if inputs.image_side_bounds:
                a, b = inputs.image_side_bounds
                bad = min(w, h) < a or max(w, h) > b
            if lo_hi and not bad:
                bad = not (lo_hi[0] <= w / h <= lo_hi[1])
            if bad:
                out.append(FieldError(where, "wrong frame size", expected=_accepted_sizes(inputs), got=f"{w}x{h}"))
        if len(set(sizes)) > 1:
            out.append(FieldError(f"images.{cam}", "frames differ in size",
                                  got=", ".join(f"{w}x{h}" for w, h in sizes)))
    for g, width in inputs.state_groups.items():
        if g not in req.state:
            out.append(FieldError(f"state.{g}", "missing state group", expected=f"{width} values"))
            continue
        r = rows(req.state[g])
        if r is None:
            out.append(FieldError(f"state.{g}", "not a list of numbers", expected=f"{width} values"))
            continue
        if len({len(x) for x in r}) != 1 or len(r[0]) != width:
            out.append(FieldError(f"state.{g}", "wrong state width", expected=width, got=len(r[0])))
        if len(r) != inputs.state_steps:
            out.append(FieldError(f"state.{g}", "wrong number of state steps", expected=inputs.state_steps,
                                  got=len(r)))
        if any(not math.isfinite(x) for row in r for x in row):
            out.append(FieldError(f"state.{g}", "non-finite value", expected="finite numbers"))
    for g in req.state:
        if g not in inputs.state_groups:
            out.append(FieldError(f"state.{g}", "unexpected state group", expected=list(inputs.state_groups)))
    if not req.instruction.strip():
        out.append(FieldError("instruction", "missing instruction", expected="a sentence"))
    elif inputs.max_instruction_chars is not None and len(req.instruction) > inputs.max_instruction_chars:
        out.append(FieldError("instruction", "instruction too long", expected=f"<= {inputs.max_instruction_chars} chars",
                              got=len(req.instruction)))
    return out


def fields_in(detail: Any, inputs: Inputs) -> list[str]:
    """The request fields a server's error text names (cameras, state groups, the instruction), so a server
    rejection can be reported by field. Longest names first, so `image2` is not also reported as `image`."""
    text = json.dumps(detail) if not isinstance(detail, str) else detail
    names = [(f"images.{c}", c) for c in inputs.cameras] + [(f"state.{g}", g) for g in inputs.state_groups]
    names.append(("instruction", "instruction"))
    found: list[str] = []
    for field, name in sorted(names, key=lambda x: -len(x[1])):
        quoted = any(q in text for q in (f"'{name}'", f'"{name}"', f"[{name}]", f"\\\"{name}\\\""))
        if quoted and field not in found:
            found.append(field)
    return found


# ------------------------------------------------------------------------------------------------ JSON Schemas

SCHEMA_DIR = Path(__file__).resolve().parents[4] / "schemas" / "policy-server"
SCHEMA_ID = "https://github.com/tenstorrent/tt-robotics/schemas/policy-server/{}.schema.json"


def json_schema(kind: str) -> dict:
    schema = MODELS[kind].model_json_schema()
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": SCHEMA_ID.format(kind), **schema}


def schema_text(kind: str) -> str:
    return json.dumps(json_schema(kind), indent=2) + "\n"


def main(argv: list[str] | None = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(prog="python -m tt_robotics.robotics.policy.contract",
                                 description="Write or check the policy-server JSON Schemas.")
    ap.add_argument("--write", action="store_true", help=f"write them to {SCHEMA_DIR}")
    args = ap.parse_args(argv)
    stale = []
    for kind in MODELS:
        path = SCHEMA_DIR / f"{kind}.schema.json"
        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(schema_text(kind))
        elif not path.exists() or path.read_text() != schema_text(kind):
            stale.append(path.name)
    if stale:
        print("stale: " + ", ".join(stale) + " (run with --write)")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
