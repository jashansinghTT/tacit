# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt robotics finetune` (DEVSTACK-686): adapt a robot policy to your robot with your dataset.

The job has the shape `train`'s has (CONTRACT 6), so it can later run elsewhere unchanged:

    {"kind": "finetune", "inputs": {"model": "changh95/GR00T-N1.6-3B-p150", "dataset": "/data/my-robot",
     "config": {"chips": [2, 3], "steps": 2000}}, "target": "local", "outputs": {"checkpoint": null}}

`plan(job)` checks it as `train` checks its jobs: the dataset reads, the model is known, a backend fine-tunes it here,
the chips exist and are free. `run(plan)` claims those chips (`chips.claim`, the rule `train` follows: a job never
opens a chip someone else holds), runs the backend and releases them, also on a failure or Ctrl-C.

What runs a job is a backend (`BACKENDS`). None exists on Tenstorrent hardware for the robot policies here yet: no
framework fine-tunes a vision-language-action model on these chips (v3 D10). For each model family `FAMILIES` says why,
what it would need and what to do meanwhile, and the command exits 7 with that. Nothing is presented as fine-tuning a
model it does not fine-tune.
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from ...cli.common import prog
from ...cli.ui import Failure

JOB_CONFIG_KEYS = ("chips", "steps")
CHIP_GB = 32            # one Blackhole chip's device memory
FRAMEWORK = ("No framework fine-tunes a vision-language-action policy on Tenstorrent hardware yet: it needs the "
             "model's backward pass and an optimizer on the chips, and a checkpoint its bundle can serve. Hyunggi "
             "Chang, who ported these bundles, plans one for Q1 2027.")


@dataclass
class Backend:
    """Something that fine-tunes `models` here. `run(plan, ui)` returns the checkpoint it wrote."""

    name: str
    models: tuple[str, ...]
    framework: str
    chips: int
    run: Callable[[Any, Any], str]


#: What fine-tunes what on this machine. Empty until a framework exists (see FAMILIES); tests register a fake one.
BACKENDS: list[Backend] = []


@dataclass
class Family:
    """What is known about fine-tuning one family of models here."""

    name: str
    models: tuple[str, ...]
    params_b: float | None          # parameters, in billions (None: not published)
    needs: str                      # the hardware a job would need, and how that is estimated
    meanwhile: str                  # what to do until a backend exists

    def to_dict(self) -> dict:
        return asdict(self)


def _memory(params_b: float, extra: str = "") -> str:
    full = params_b * 16
    chips = max(1, -(-int(full) // CHIP_GB))
    return (f"About {params_b:g}B parameters: a full fine-tune with AdamW keeps about 16 bytes per parameter "
            f"(weights, gradients, two moments), about {full:.0f} GB before activations, "
            + (f"so at least {chips} Blackhole chips ({CHIP_GB} GB each) with the model split across them"
               if chips > 1 else f"within one Blackhole chip's {CHIP_GB} GB")
            + f"{extra}. An estimate, not a measurement.")


FAMILIES: list[Family] = [
    Family("GR00T N1.x", ("changh95/GR00T-N1.5-3B-p150", "changh95/GR00T-N1.6-3B-p150", "changh95/GR00T-N1.7-3B-p150"),
           3.0, _memory(3.0, "; tuning only the action head and its projector, as GR00T's fine-tuning script does by "
                        "default (the vision-language backbone frozen), needs far less"),
           "Fine-tune with NVIDIA's Isaac GR00T code on a GPU host; serving that checkpoint here needs the bundle "
           "rebuilt from it by its author."),
    Family("X-VLA", ("changh95/xvla-base-p150",), 0.9, _memory(0.9),
           "Fine-tune where X-VLA's training code runs (LeRobot, on a GPU host); serving that checkpoint here needs "
           "the bundle rebuilt from it by its author."),
    Family("RLDX-1", ("changh95/RLDX-1-PT-p150", "changh95/RLDX-1-PT-IMG-p150"), None,
           "Not estimated: its size is not recorded here.", "Ask the bundle's author how it was trained."),
]


@dataclass
class Plan:
    model: str
    dataset: str
    dataset_summary: str
    backend: Backend
    chips: list[int]
    config: dict
    job: dict


@dataclass
class FinetuneRun:
    model: str
    dataset: str
    backend: str
    chips: list[int]
    state: str                      # done | failed | stopped
    checkpoint: str | None
    job: dict
    error: dict | None = None
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


# ------------------------------------------------------------------------------------------------ the job

def job_from_options(model: str | None, dataset: str | None, **config) -> dict:
    cfg = {k: v for k, v in config.items() if v is not None}
    return {"kind": "finetune", "inputs": {"model": model, "dataset": dataset, "config": cfg}, "target": "local",
            "outputs": {"checkpoint": None}}


def read_job(path: Path) -> dict:
    try:
        return json.loads(Path(path).read_text())
    except OSError as e:
        raise Failure(f"Cannot read the job file {path}", detail=str(e), code=2) from None
    except ValueError as e:
        raise Failure(f"The job file {path} is not JSON", detail=str(e), code=2) from None


def family(model: str) -> Family | None:
    return next((f for f in FAMILIES if model in f.models), None)


def backend_for(model: str) -> Backend | None:
    return next((b for b in BACKENDS if model in b.models), None)


def backends() -> list[dict]:
    """Every model family known here: whether a backend fine-tunes it on this machine, why not, what it would need."""
    out = []
    for f in FAMILIES:
        b = next((b for m in f.models if (b := backend_for(m))), None)
        out.append({**f.to_dict(), "available": b is not None, "backend": b.name if b else None,
                    "framework": b.framework if b else None, "why_not": None if b else FRAMEWORK})
    for b in BACKENDS:
        if not any(m in f.models for f in FAMILIES for m in b.models):
            out.append({"name": b.name, "models": list(b.models), "params_b": None, "needs": f"{b.chips} chip(s)",
                        "meanwhile": "", "available": True, "backend": b.name, "framework": b.framework,
                        "why_not": None})
    return out


def model_id(model: str) -> str:
    """MODEL -> the bundle id: a Hub id as is; an instance name or URL through `tt robotics status`."""
    if not model.startswith(("http://", "https://")) and "/" in model:
        return model
    from .. import running

    try:
        rows = running.resolve(model)
    except running.NotRunning:
        raise Failure(f"Nothing running goes by {model!r}", detail="Name the model by its Hub id, or by a name from "
                      f"`{prog()} status`.", actions=[f"{prog()} list", f"{prog()} status"], code=2) from None
    ids = sorted({r.model for r in rows if r.model})
    if len(ids) != 1:
        raise Failure(f"{model!r} names {len(ids)} models", detail=", ".join(ids) or "none", code=2)
    return ids[0]


def _chips(value) -> list[int]:
    if value in (None, "", []):
        return []
    items = value if isinstance(value, list) else re.split(r"[,\s]+", str(value).strip())
    try:
        return sorted({int(c) for c in items if str(c) != ""})
    except (TypeError, ValueError):
        raise Failure(f"Chips are numbers, like 3 or 2,3 (got {value!r})", code=2) from None


def not_available(model: str, dataset: str | None = None) -> Failure:
    f = family(model)
    if f is None:
        return Failure(f"No fine-tuning backend knows {model}",
                       detail="Fine-tuning is for the robot policies `tt robotics list` shows.",
                       actions=[f"{prog()} finetune --list", f"{prog()} list"], code=7)
    return Failure(f"Fine-tuning {f.name} is not available on Tenstorrent hardware yet", detail=FRAMEWORK,
                   evidence=f"What a job would need: {f.needs}", consequence="Nothing was started.",
                   actions=[f"Meanwhile: {f.meanwhile}", f"Check the dataset fits the model: {prog()} dataset validate "
                            f"{dataset or 'PATH'} --model {model}"], code=7)


def plan(job: dict) -> Plan:
    """Check a job and resolve it: the dataset, the model's backend, the chips. Raises Failure (2 usage, 7 nothing
    here fine-tunes the model, 1 the chips are held)."""
    from . import read as rd

    if not isinstance(job, dict) or job.get("kind") != "finetune":
        raise Failure("Not a fine-tuning job", detail='A job file is {"kind": "finetune", "inputs": {"model": …, '
                      '"dataset": …, "config": {…}}, "target": "local"}.', code=2)
    if job.get("target", "local") != "local":
        raise Failure(f"Fine-tuning jobs run here only (target {job.get('target')!r})", detail='Set "target": "local".',
                      consequence="Nothing was started.", code=7)
    inputs = job.get("inputs") or {}
    cfg = dict(inputs.get("config") or {})
    unknown = sorted(set(cfg) - set(JOB_CONFIG_KEYS))
    if unknown:
        raise Failure(f"Unknown fine-tuning option{'s' if len(unknown) > 1 else ''}: {', '.join(unknown)}",
                      detail="Options: " + ", ".join(JOB_CONFIG_KEYS) + ".", code=2)
    if not inputs.get("model") or not inputs.get("dataset"):
        raise Failure("A fine-tuning job names a model and a dataset",
                      detail=f"{prog()} finetune MODEL --dataset PATH", code=2)
    try:
        ds = rd.read(inputs["dataset"])
    except rd.Unsupported as e:
        raise Failure(str(e), actions=[f"Convert it first: {e.next_step}"], code=7) from None
    except rd.NotADataset as e:
        raise Failure("Not a dataset", detail=str(e), code=2) from None
    model = model_id(str(inputs["model"]))
    backend = backend_for(model)
    if backend is None:
        raise not_available(model, str(inputs["dataset"]))
    chips = _pick(_chips(cfg.get("chips")), backend.chips)
    job = {**job, "inputs": {**inputs, "model": model, "config": {**cfg, "chips": chips}}}
    return Plan(model, str(inputs["dataset"]), ds.summary(), backend, chips, cfg, job)


def _pick(wanted: list[int], n: int) -> list[int]:
    """The chips a job uses: the ones asked for (they must exist and be free), else the first `n` free ones."""
    from .. import chips as box

    present = box.chip_ids()
    if not present:
        raise Failure("This machine has no Tenstorrent chips", detail="/dev/tenstorrent lists none.", code=7)
    missing = [c for c in wanted if c not in present]
    if missing:
        raise Failure(f"No chip {', '.join(map(str, missing))} on this machine",
                      detail=f"Chips here: {', '.join(map(str, present))}.", code=2)
    held = box.holders()
    chosen = wanted or [c for c, h in held.items() if h is None][:n]
    busy = {c: held[c] for c in chosen if held.get(c) is not None}
    if busy or len(chosen) < n:
        busy = busy or {c: h for c, h in held.items() if h is not None}
        raise Failure(f"A fine-tuning job needs {n} free chip{'s' if n > 1 else ''}",
                      detail="\n".join(f"chip {c}: {h.describe()}" for c, h in sorted(busy.items())),
                      consequence="Nothing was started; a job never opens a chip someone else holds.",
                      actions=[f"See who holds what: {prog()} status"])
    return chosen


def run(p: Plan, ui=None) -> FinetuneRun:
    """Claim the plan's chips, run its backend, release them (also on a failure or Ctrl-C)."""
    from .. import chips as box

    rec = FinetuneRun(p.model, p.dataset, p.backend.name, p.chips, "failed", None, p.job)
    try:
        with box.claim(p.chips, f"finetune {p.model}"):
            rec.checkpoint = p.backend.run(p, ui)
            rec.state = "done"
    except box.ChipBusy as e:
        raise Failure(f"Chip{'s' if len(e.busy) > 1 else ''} {', '.join(map(str, sorted(e.busy)))} in use",
                      detail="\n".join(f"chip {c}: {h.describe()}" for c, h in sorted(e.busy.items())),
                      consequence="Nothing was started.", actions=[f"{prog()} status"]) from None
    except KeyboardInterrupt:
        rec.state = "stopped"
    rec.job = {**p.job, "outputs": {"checkpoint": rec.checkpoint}}
    return rec
