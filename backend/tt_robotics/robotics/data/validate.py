# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt robotics dataset validate` (DEVSTACK-686): does a dataset fit a policy? Checked field by field against the
policy's own spec (its `/info`), through the policy-server contract (v3 D8), never per-model code:

- one `/predict` request is built from the dataset's first step (each camera's first frame, or a blank frame of its
  size when the frames are in a video; each state group's first row; the longest task string) and checked with
  `contract.validate_observation`, so cameras, frame sizes, state widths and the instruction meet exactly the rule
  `tt robotics check` applies before it sends a request;
- the dataset's action vectors against the policy's action groups (present, width);
- the frame rate against the policy's, when its `/info` gives one.

Fields are paired by name: `images.<camera>` with a camera of that name, `state.<group>` and `actions.<group>` with a
vector of that name. A policy with one camera (or state group, or action group) and a dataset with one pair whatever
their names. `--map FIELD=KEY[a:b]` pairs a field with any dataset key, or a slice of a vector.
"""
from __future__ import annotations

import base64
import difflib
import io
import json
import re
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any

from ..policy import contract
from ..policy.contract import FieldError
from .read import Dataset, Stream

MAP = re.compile(r"^(?P<field>(images|state|actions)\.[^=\s]+)=(?P<key>[^\[\]]+?)(\[(?P<a>\d+):(?P<b>\d+)\])?$")
FPS_TOLERANCE = 0.05


class MapError(ValueError):
    """A --map that does not parse or names a field or key that does not exist (a usage error)."""


class SpecError(ValueError):
    """A spec file that is none of the three kinds read here."""


@dataclass
class Row:
    """One field of the policy and what the dataset holds for it."""

    field: str                     # images.<camera> | state.<group> | actions.<group> | instruction | fps
    ok: bool
    expected: str
    found: str
    source: str | None = None      # the dataset key (and slice) it was read from
    paired: str | None = None      # "name", "only one" or "--map"


@dataclass
class ValidationReport:
    ok: bool
    dataset: dict
    policy: dict                   # {model, name, url, contract}
    fields: list[Row]
    errors: list[FieldError]
    unused: list[str]              # dataset keys no field reads
    notes: list[str] = field(default_factory=list)
    suggest: list[str] = field(default_factory=list)   # --map pairs for missing fields, by the closest unused name

    def to_dict(self) -> dict:
        return {"ok": self.ok, "dataset": self.dataset, "policy": self.policy,
                "fields": [asdict(r) for r in self.fields], "errors": [e.to_dict() for e in self.errors],
                "unused": self.unused, "notes": self.notes, "suggest": self.suggest}


# ------------------------------------------------------------------------------------------------ the spec

class _File:
    """A transport for a spec read from a file: only its /info is known."""

    def __init__(self, path: Path):
        self.url = f"file:{path}"

    def get(self, path: str):
        from ..policy.client import Reply
        return Reply(404, {"detail": "Not Found"})

    def post(self, path: str, body: Any):
        return self.get(path)

    def close(self) -> None:
        pass


def _is_spec_doc(doc: Any) -> bool:
    """What `tt robotics spec --json` prints."""
    return (isinstance(doc, dict) and isinstance(doc.get("cameras"), list) and isinstance(doc.get("state"), list)
            and isinstance(doc.get("actions"), list) and "horizon" in doc)


def _from_spec_doc(doc: dict) -> contract.Info:
    cams = doc.get("cameras") or []
    c0 = cams[0] if cams else {}
    cw = c0.get("canonical_wh")
    state = doc.get("state") or []
    instr = doc.get("instruction") or {}
    inputs = {
        "embodiment": doc.get("embodiment"), "cameras": [c.get("name") for c in cams],
        "frames_per_camera": int(c0.get("frames") or 1), "video_delta_indices": c0.get("offsets_steps"),
        "fps": doc.get("fps"), "canonical_image_hw": [cw[1], cw[0]] if cw else None,
        "image_side_bounds": c0.get("side_bounds"),
        "frame_sizes": {"accepted_aspect_ratio_w_over_h": c0["aspect_w_over_h"]} if c0.get("aspect_w_over_h") else None,
        "state_groups": {g.get("name"): g.get("width") for g in state},
        "state_steps": int((state[0].get("steps") if state else None) or 1),
        "max_instruction_chars": instr.get("max_chars"), "instruction_token_budget": instr.get("token_budget"),
        "action_groups": {g.get("name"): g.get("width") for g in doc.get("actions") or []},
        "action_horizon": doc.get("horizon"),
    }
    return contract.parse("info", {"model": doc.get("model") or doc.get("name") or "policy", "name": doc.get("name"),
                                   "inputs": inputs})


def load_spec(path: str | Path) -> tuple[contract.Info, dict, list[str]]:
    """A policy's spec on disk: a recording directory (`tt robotics check MODEL --record DIR`; the policy fixtures
    are ones), its `/info` as JSON (`curl URL/info`), or what `tt robotics spec --json` printed. Returns (info,
    policy, notes); the notes say what cannot be checked with this spec (the policy's own notes are about the policy,
    not the dataset, and are left out). Raises SpecError, or contract.ContractError when the document does not follow
    the contract."""
    from ..policy import adapter
    from ..policy import client as pc

    p = Path(path).expanduser()
    notes: list[str] = []
    if p.is_dir():
        try:
            c = pc.connect(recorded=p)
        except FileNotFoundError:
            raise SpecError(f"{path}: no info.json (a recording holds the policy's /info as info.json)") from None
        info = c.info()
        return info, _policy(info, f"recorded:{path}", c.contract), []
    try:
        doc = json.loads(p.read_text())
    except (OSError, ValueError) as e:
        raise SpecError(f"{path}: not a JSON document ({e})") from None
    if isinstance(doc, dict) and not _is_spec_doc(doc):
        plain = pc.PolicyClient(_File(p), raw_info=doc)
        c = adapter.adapt(plain)                       # the adapter's client when /info is in a shape it reads
        if "inputs" in doc or c is not plain:
            info = c.info()
            return info, _policy(info, f"file:{path}", c.contract), []
    if _is_spec_doc(doc):
        info = _from_spec_doc(doc)
        if not info.inputs.image_side_bounds and not info.inputs.frame_sizes:
            notes.append("Frame sizes are not checked: this spec file gives them in words only. Pass the policy's "
                         "/info or a recording (tt robotics check MODEL --record DIR) to check them.")
        return info, _policy(info, f"file:{path}", doc.get("contract") or "full"), notes
    raise SpecError(f"{path}: not a policy spec (a recording directory, the policy's /info, or spec --json output)")


def _policy(info: contract.Info, url: str, contract_kind: str) -> dict:
    return {"model": info.model, "name": info.name or info.model, "url": url, "contract": contract_kind}


# ------------------------------------------------------------------------------------------------ pairing

def parse_maps(items: list[str] | None) -> dict[str, tuple[str, int | None, int | None]]:
    """`images.wrist=observation.images.wrist`, `state.arm=/joint_states[0:7]` -> {field: (key, start, end)}."""
    out: dict[str, tuple[str, int | None, int | None]] = {}
    for item in items or []:
        m = MAP.match(item.strip())
        if not m:
            raise MapError(f"--map {item}: write FIELD=KEY or FIELD=KEY[START:END], FIELD being images.<camera>, "
                           "state.<group> or actions.<group>")
        a, b = m.group("a"), m.group("b")
        if a is not None and int(a) >= int(b):
            raise MapError(f"--map {item}: the slice [{a}:{b}] is empty")
        out[m.group("field")] = (m.group("key").strip(), int(a) if a is not None else None,
                                 int(b) if b is not None else None)
    return out


KINDS = {"images": "camera", "state": "state", "actions": "action"}


def mapped(ds: Dataset, fld: str, key: str, a: int | None = None, b: int | None = None) -> Stream:
    """The dataset stream `--map FIELD=KEY[a:b]` names, as field FIELD (images.CAMERA, state.GROUP, actions.GROUP).
    Raises MapError when KEY is not in the dataset or is the wrong kind, or the slice is out of range."""
    prefix, name = fld.split(".", 1)
    kind = KINDS[prefix]
    whole = ds.keys.get(key)
    if whole is None:
        raise MapError(f"--map {fld}={key}: the dataset has no {key} (it has {', '.join(ds.keys) or 'nothing'})")
    if (kind == "camera") != (whole.kind == "camera"):
        raise MapError(f"--map {fld}={key}: {key} is {'a camera' if whole.kind == 'camera' else 'a vector'}, "
                       f"{fld} needs {'a camera' if kind == 'camera' else 'a vector'}")
    if a is None:
        return replace(whole, name=name, kind=kind)
    if kind == "camera":
        raise MapError(f"--map {fld}={key}[{a}:{b}]: a camera cannot be sliced")
    if b > whole.width:
        raise MapError(f"--map {fld}={key}[{a}:{b}]: {key} has {whole.width} values")
    return whole.part(a, b, name, kind)


def _fields(inputs: contract.Inputs) -> list[tuple[str, str, str]]:
    return ([(f"images.{c}", c, "camera") for c in inputs.cameras]
            + [(f"state.{g}", g, "state") for g in inputs.state_groups]
            + [(f"actions.{g}", g, "action") for g in inputs.action_groups])


def pair(ds: Dataset, inputs: contract.Inputs, maps: dict | None = None) -> dict[str, tuple[Stream | None, str | None]]:
    """Each policy field -> (the dataset stream it reads, how they were paired). Raises MapError."""
    maps = maps or {}
    fields = _fields(inputs)
    names = [f for f, _, _ in fields]
    for f in maps:
        if f not in names:
            raise MapError(f"--map {f}: the policy has no field {f} (it has {', '.join(names)})")
    per_kind = {k: sum(1 for _, _, kk in fields if kk == k) for k in ("camera", "state", "action")}
    out: dict[str, tuple[Stream | None, str | None]] = {}
    for fld, name, kind in fields:
        if fld in maps:
            out[fld] = (mapped(ds, fld, *maps[fld]), "--map")
            continue
        same = [s for s in ds.of(kind) if s.name == name]
        if same:
            out[fld] = (same[0], "name")
        elif per_kind[kind] == 1 and len(ds.of(kind)) == 1:
            out[fld] = (ds.of(kind)[0], "only one")
        else:
            out[fld] = (None, None)
    return out


def suggest(ds: Dataset, pairs: dict[str, tuple[Stream | None, str | None]], inputs: contract.Inputs) -> list[str]:
    """`FIELD=KEY` for each field nothing paired, with the unused dataset stream of its kind whose name is closest
    (`exterior_image_1_left` -> `exterior_1_left`) and, for a vector, of the field's width. A suggestion only: nothing
    is paired by it."""
    widths = {f"state.{g}": w for g, w in inputs.state_groups.items()}
    widths.update({f"actions.{g}": w for g, w in inputs.action_groups.items()})
    used = {(s.key, s.start, s.end) for s, _ in pairs.values() if s is not None}
    free = [s for s in ds.streams if (s.key, s.start, s.end) not in used]
    out = []
    for fld, (s, _) in pairs.items():
        if s is not None:
            continue
        prefix, name = fld.split(".", 1)
        kind = KINDS[prefix]
        names = [c.name for c in free if c.kind == kind and c.width == widths.get(fld, c.width)]
        best = difflib.get_close_matches(name, names, n=1, cutoff=0.6)
        if best:
            c = next(c for c in free if c.kind == kind and c.name == best[0])
            free.remove(c)
            out.append(f"{fld}={c.source}")
    return out


# ------------------------------------------------------------------------------------------------ the check

def grouped(problems: list[str], cap: int = 20) -> list[str]:
    """Problems that differ only in their numbers (one per episode or file) as one line each. A list of `cap`
    problems (the LeRobot validator stops there) may have more than it shows, so then no count is given."""
    seen: dict[str, list[str]] = {}
    for p in problems:
        seen.setdefault(re.sub(r"\d+", "N", p), []).append(p)
    out = []
    for ps in seen.values():
        if len(ps) == 1:
            out.append(ps[0])
        else:
            more = "more" if len(problems) >= cap else f"{len(ps) - 1} more"
            out.append(f"{ps[0]} (and {more} like it)")
    return out


def _blank_png(width: int, height: int) -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (max(1, width), max(1, height)), (127, 127, 127)).save(buf, format="PNG")
    return buf.getvalue()


def _sizes(inputs: contract.Inputs) -> str:
    parts = []
    if inputs.frame_sizes and inputs.frame_sizes.accepted_aspect_ratio_w_over_h:
        lo, hi = inputs.frame_sizes.accepted_aspect_ratio_w_over_h
        parts.append(f"width/height {lo}-{hi}")
    if inputs.image_side_bounds:
        lo, hi = inputs.image_side_bounds
        parts.append(f"sides {lo}-{hi} px")
    return ", ".join(parts) or "any size"


def _values(n: int) -> str:
    return f"{n} value{'' if n == 1 else 's'}"


def _plural(n: int, word: str) -> str:
    return f"{n:,} {word}{'' if n == 1 else 's'}"


def takes(inputs: contract.Inputs) -> str:
    """What the policy takes and returns, in one line."""
    n, deltas = inputs.frames_per_camera, inputs.video_delta_indices
    parts = []
    if inputs.cameras:
        frames = (f"{n} frames each at steps {list(deltas)}" if deltas else f"{n} frames each") if n > 1 else ""
        how = "; ".join(x for x in (frames, _sizes(inputs)) if x)
        parts.append(f"{_plural(len(inputs.cameras), 'camera')} ({how})")
    parts.append(_plural(len(inputs.state_groups), "state group"))
    rate = f" at {inputs.fps:g} fps" if inputs.fps else ""
    return (", ".join(parts) + " and an instruction; returns "
            + f"{_plural(len(inputs.action_groups), 'action group')} x {inputs.action_horizon} steps{rate}")


def _camera_found(s: Stream) -> str:
    how = {"video": "video", "image": "image"}.get(s.encoding or "", (s.encoding or "").rsplit("/", 1)[-1])
    return f"{s.source}: {s.width}x{s.height} {how}".rstrip()


def _missing(kind: str, name: str, ds: Dataset) -> str:
    have = ds.of(kind)
    listed = ", ".join(s.source if kind == "camera" else f"{s.source} ({s.width})" for s in have) or "none"
    what = {"camera": "cameras", "state": "state vectors", "action": "action vectors"}[kind]
    return f"nothing named {name} (the dataset's {what}: {listed})"


def validate(ds: Dataset, info: contract.Info, policy: dict | None = None, maps: dict | None = None,
             notes: list[str] | None = None) -> ValidationReport:
    """Check `ds` against a policy's `/info`. Raises MapError for a --map that names nothing."""
    inputs = info.inputs
    pairs = pair(ds, inputs, maps)
    n = inputs.frames_per_camera
    images: dict[str, Any] = {}
    for cam in inputs.cameras:
        s = pairs[f"images.{cam}"][0]
        if s is not None:
            frame = s.sample if isinstance(s.sample, bytes) and s.sample else _blank_png(s.width, s.height or s.width)
            b64 = base64.b64encode(frame).decode("ascii")
            images[cam] = b64 if n == 1 else [b64] * n
    state: dict[str, Any] = {}
    for g in inputs.state_groups:
        s = pairs[f"state.{g}"][0]
        if s is not None:
            row = s.sample if isinstance(s.sample, list) and len(s.sample) == s.width else [0.0] * s.width
            state[g] = row if inputs.state_steps == 1 else [row] * inputs.state_steps
    instruction = max(ds.tasks, key=len, default="")
    errors = []
    for e in contract.validate_observation({"images": images, "state": state, "instruction": instruction}, inputs):
        e.field = re.sub(r"\[\d+\]$", "", e.field)    # each frame is the same one: one error per camera
        if not any((x.field, x.problem) == (e.field, e.problem) for x in errors):
            errors.append(e)
    for e in errors:                                   # say what the dataset has instead of "nothing"
        if e.problem in ("missing camera", "missing state group"):
            kind = "camera" if e.field.startswith("images.") else "state"
            e.got = _missing(kind, e.field.split(".", 1)[1], ds)
    blank = [t for t in ds.tasks if not t.strip()]
    for g, width in inputs.action_groups.items():
        s = pairs[f"actions.{g}"][0]
        if s is None:
            errors.append(FieldError(f"actions.{g}", "missing action group", expected=_values(width),
                                     got=_missing("action", g, ds)))
        elif s.width != width:
            errors.append(FieldError(f"actions.{g}", "wrong action width", expected=width, got=s.width))
    if inputs.fps and ds.fps and abs(ds.fps - inputs.fps) > FPS_TOLERANCE * inputs.fps:
        errors.append(FieldError("fps", "wrong frame rate", expected=inputs.fps, got=ds.fps))
    errors = [FieldError("dataset", p) for p in grouped(ds.problems)] + errors

    def bad(f: str) -> bool:
        return any(e.field == f or e.field.startswith(f + "[") for e in errors)

    rows: list[Row] = []
    deltas = inputs.video_delta_indices
    for cam in inputs.cameras:
        f = f"images.{cam}"
        s, how = pairs[f]
        want = (f"{n} frames at steps {list(deltas)}" if n > 1 and deltas else f"{n} frame{'s' if n > 1 else ''}")
        rows.append(Row(f, not bad(f), f"{want}; {_sizes(inputs)}", _camera_found(s) if s else "nothing",
                        s.source if s else None, how))
    for g, width in inputs.state_groups.items():
        f = f"state.{g}"
        s, how = pairs[f]
        want = _values(width) + (f" x {inputs.state_steps} steps" if inputs.state_steps > 1 else "")
        rows.append(Row(f, not bad(f), want, f"{s.source}: {_values(s.width)}" if s else "nothing",
                        s.source if s else None, how))
    longest = max((len(t) for t in ds.tasks), default=0)
    limit = inputs.max_instruction_chars
    rows.append(Row("instruction", not bad("instruction"),
                    "a task string" + (f", at most {limit:,} characters" if limit is not None else ""),
                    f"{_plural(len(ds.tasks), 'task string')}, the longest {longest:,} characters"
                    if ds.tasks else "no task strings"))
    for g, width in inputs.action_groups.items():
        f = f"actions.{g}"
        s, how = pairs[f]
        found = f"{s.source}: {_values(s.width)}" if s else "nothing"
        rows.append(Row(f, not bad(f), f"{_values(width)} per step", found,
                        s.source if s else None, how))
    if inputs.fps:
        rows.append(Row("fps", not bad("fps"), f"{inputs.fps:g} fps", f"{ds.fps:g} fps" if ds.fps else "unknown"))

    used = {(s.key, s.start, s.end) for s, _ in pairs.values() if s is not None}
    used_keys = {k for k, _, _ in used}
    unused = [s.source for s in ds.streams                # a slice of a used vector is still unused itself
              if s.key not in used_keys or (s.start is not None and (s.key, s.start, s.end) not in used)]
    unused += [k for k in ds.keys if k not in used_keys and not any(s.key == k for s in ds.streams)]
    out_notes = list(notes or []) + list(ds.notes)
    if blank and instruction.strip():
        out_notes.append(f"{len(blank)} of {len(ds.tasks)} task strings are empty: those episodes carry no "
                         "instruction, and the policy learns them without one.")
    if ds.bookkeeping:
        files = list(dict.fromkeys(m.group(0) for b in ds.bookkeeping if (m := re.search(r"meta/[\w.]+", b))))
        out_notes.append(f"Not needed to fit the policy: LeRobot's own loader would also want more in "
                         f"{', '.join(files) or 'meta/'} (statistics and totals; dataset.bookkeeping lists them).")
    if n > 1 and deltas:
        at = ", ".join(f"t{d:+d}" if d else "t" for d in deltas)
        span = f" ({(deltas[-1] - deltas[0]) / ds.fps:.2g} s apart at the dataset's {ds.fps:g} fps)" if ds.fps else ""
        out_notes.append(f"The policy takes {n} frames per camera: a request at step t carries steps {at}{span}.")
    return ValidationReport(ok=not errors, dataset=ds.to_dict(), policy={**(policy or {}), "takes": takes(inputs)},
                            suggest=suggest(ds, pairs, inputs), fields=rows,
                            errors=errors, unused=unused, notes=out_notes)
