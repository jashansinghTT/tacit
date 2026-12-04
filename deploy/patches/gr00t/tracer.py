# SPDX-FileCopyrightText: © 2026 Tenstorrent USA, Inc.
# SPDX-License-Identifier: Apache-2.0

"""``TraceExecutor``: the static-shape trace runner of the port (IMPLEMENTATION_PLAN.md §2.2 row ``tt/tracer.py``, §4
"Trace plan"; static-shape-plan.md §9 (fixed at load vs per call) and §10 (the asserts the traced path must carry);
pi05-template-lessons.md §4.1 (the capture pattern and its two lost safety checks); WP-12).

The executor owns the **per-call input buffers** (persistent bf16 TILE DRAM tensors whose addresses the traces bake
in), runs the registered stages once untraced (``warm``: program-cache warm-up and every lazily allocated buffer,
static-shape §10 item 10), captures them (``capture``) in one of two layouts (plan §4 / ``TTPolicy.trace_layout``)::

    per_stage   one Metal trace per registered stage (bring-up: A_vis, A_llm, A_adp, B)
    two         one trace per tag: "A" (backbone + adapter) and "B" (denoise) -- plan D1 end state

and replays them (``replay``).  Before **every** replay (static-shape §10 items 1-9, pi05 §4.1 item 6):

1. ``DeviceLayout.assert_call(mi, noise, loaded_embodiment_ids)`` -- the 11 host-side static-shape asserts;
2. the host inputs must name **exactly** the registered per-call inputs (a mask that toggles between ``None`` and a
   tensor, a missing or an extra input raises -- mask presence is fixed per layout, §10 item 4);
3. every host tensor must match its registered shape / dtype and be finite;
4. every per-call input is written with ``copy_host_to_device_tensor`` **unconditionally** (never "skip if unchanged":
   Python-level de-duplication drops work from the captured semantics, pi05 §4.1 item 8);
5. ``buffer_address()`` of every input buffer and every trace output must equal the address recorded at capture (the
   tt_cnn executor pattern, §10 item 9);
6. ``execute_trace(blocking=False)`` for every trace but the last, ``blocking=True`` for the last (plan §4 rules).

``TT_METAL_TRACE_ALLOC_TRACKING=1`` (ttnn's allocation-safety verifier, ``ttnn/__init__.py`` ``execute_trace`` wrapper)
is honoured: the value ttnn captured at import is recorded, and an executor built while the environment variable is
set but ttnn was imported without it raises (the tests set the variable before the first ``import ttnn``).  Every
capture window (``begin_trace_capture`` .. ``end_trace_capture``) runs inside ``ttnn.corruptible_allocation_scope``
(D1 device fact, ``tests/tt/results/d1_summary.md`` §2): recording N traces means the outputs of trace ``i`` are
allocated while traces ``0 .. i-1`` are live, and the verifier flags them as "corruptible on replay" of the earlier
traces (the n15 backbone: ``features`` of the ``llm`` trace vs the ``vision`` trace).  The replay order is fixed
(every trace, in plan order, once per call), each trace rewrites its outputs after any earlier trace ran, and nothing
reads a later trace's output in between, so the window is acknowledged the way ``models/tt_transformers/tt/generator.py``
and ``models/common/llm_runtime/trace_compiler.py`` do -- the executor's own address asserts (item 5) and the
traced == untraced bit-equality of ``test_tt_backbone.py`` stay in force.  Under ``TT_METAL_TRACE_ALLOC_TRACKING=1``
``ttnn.execute_trace`` runs ``gc.collect()`` before every replay (~0.1 s on this process' heap), so replay wall times
measured with the verifier on are host-bound; timing runs leave the variable unset.

WP-P levers (plan §6 Stage 3 "2 CQ", §8 session P; measured in ``tests/tt/results/p_summary.md``):

* ``cq1_uploads=True`` -- the per-call input writes go to command queue 1 while the traces execute on CQ 0 (the
  device must be opened with ``open_gr00t_device(num_command_queues=2)``).  ``replay`` writes the inputs of trace
  ``i`` (tilize on the host + ``copy_host_to_device_tensor`` on CQ 1), records an event on CQ 1 that CQ 0 waits for
  before ``execute_trace(i)``, and moves on to the inputs of trace ``i + 1`` while trace ``i`` runs -- the host
  tilize and the DMA of every later trace's inputs overlap the earlier traces.  One event recorded on CQ 0 after the
  last trace of a call gates the first write of the next call (the traces of call ``c`` must have finished reading
  their inputs before call ``c + 1`` overwrites them; the ``models/tt_cnn/tt/executor.py`` pattern).  Every input is
  written exactly once per call, before the first trace that lists it.
* :class:`DeviceEmbeddingGather` -- the resident-table ``ttnn.embedding`` gather of the text rows (mb2 §B.7: 38 / 50
  µs traced vs 136 / 354 µs host gather + tilize + upload at L = 128 / 512): the LLM's ``embed_tokens`` table lives
  in DRAM ROW_MAJOR (``TransformOptions(include_embed_table=True)``, 621 MB), the per-call input becomes the uint32
  ``[1, 1, 1, S_pad]`` token ids (``InputSpec(dtype="uint32", layout="ROW_MAJOR")``) and the gather runs inside the
  LLM trace; an optional constant row mask zeroes the image slots so the result equals ``TTWeights.embed_rows`` bit
  for bit.  Wiring it into ``tt/backbone.py`` (``IN_TEXT`` spec -> ids spec + gather in ``llm_fn``) is the WP-P open
  issue; this module provides the pieces and ``benchmarks/sweep_backbone.py --what embed`` measures them.

Upload accounting and the host-side cost of a call (``docs/plan/n17-perf.md``):

* every input write records ``{bytes, host_s (from_torch = tilize), copy_s (copy_host_to_device_tensor)}`` in
  :attr:`TraceExecutor.upload_stats` (the last call; ``benchmarks/bench_e2e.py`` reports the per-tensor medians);
* the finiteness check of every per-call input runs **once** per call (``check_host_inputs``, before anything is
  written); :func:`is_finite` is ``amax(|t|) < inf`` (NaN-safe, no bool temporary: 0.04 ms vs 0.55 ms for the 5.5 MB
  N1.7 patch rows), the writes themselves re-check shape / dtype only;
* ``prepare_asserts=True`` declares that the ``prepare`` callable runs ``DeviceLayout.assert_call`` itself
  (``Gr00tTT.host_inputs`` does, through ``BackboneTT.check_call``), so ``warm`` / ``replay`` do not run the same
  0.9 ms pass a second time; with explicit ``host_inputs`` the executor always asserts.

The capture plan (:class:`CapturePlan`) is plain data, and every ``ttnn`` call goes through a small backend seam
(:class:`TTNNTraceBackend`, ``ttnn`` imported lazily), so ``tests/tt/test_tracer_cpu.py`` exercises the whole assert
logic with a fake device / backend and no ``ttnn``.  Nothing here is version specific: the stages are closures the
model (``tt/backbone.py``, ``tt/model.py``) registers.
"""

from __future__ import annotations

import contextlib
import math
import os
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Collection, Dict, List, Mapping, Optional, Sequence, Tuple

import torch

from models.experimental.gr00t.tt.device import EXPECTED_COMPUTE_GRID
from models.experimental.gr00t.tt.layout import DeviceLayout, StaticShapeError
from models.experimental.gr00t.tt.policy import TRACE_LAYOUTS

ALLOC_TRACKING_ENV = "TT_METAL_TRACE_ALLOC_TRACKING"
TRACE_TAGS: Tuple[str, ...] = ("A", "B")  # plan §4: A = backbone / adapter, B = denoise
INPUT_DTYPES: Tuple[str, ...] = ("bf16", "fp32", "uint32", "int32")
INPUT_LAYOUTS: Tuple[str, ...] = ("TILE", "ROW_MAJOR")
INPUT_MEMS: Tuple[str, ...] = ("DRAM", "L1")
_TORCH_DTYPES: Dict[str, torch.dtype] = {
    "bf16": torch.bfloat16,
    "fp32": torch.float32,
    "uint32": torch.int32,  # torch has no uint32 tensor dtype at this version; ttnn casts on upload
    "int32": torch.int32,
}

StageFn = Callable[[Mapping[str, Any], Mapping[str, Any]], Mapping[str, Any]]
PrepareFn = Callable[[Any, Optional[torch.Tensor]], Mapping[str, torch.Tensor]]
ConstantsFn = Callable[[Any], Mapping[str, torch.Tensor]]


class TraceStateError(RuntimeError):
    """The executor was used out of order (capture before warm, replay before capture, ...)."""


def alloc_tracking_requested() -> bool:
    """``TT_METAL_TRACE_ALLOC_TRACKING == "1"`` in this process' environment (ttnn reads it once at import)."""
    return os.environ.get(ALLOC_TRACKING_ENV) == "1"


def is_finite(t: torch.Tensor) -> bool:
    """Every element of a floating tensor is finite; integer tensors are finite by definition.

    ``amax(|t|) < inf``: a NaN anywhere propagates through ``abs`` / ``amax`` and compares false, an infinity compares
    false, so the result equals ``torch.isfinite(t).all()`` without materialising the bool tensor (module docstring).
    """
    if not t.is_floating_point() or t.numel() == 0:
        return True
    return bool(t.abs().amax() < math.inf)


# --------------------------------------------------------------------------------------------------------------------
# plain-data plan
# --------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class InputSpec:
    """One executor-owned device buffer: a per-call input (refreshed before every replay) or a constant (uploaded once
    in ``warm``; static-shape §9 "fixed at load" vs "varies per call")."""

    name: str
    shape: Tuple[int, ...]
    dtype: str = "bf16"
    per_call: bool = True
    layout: str = "TILE"
    mem: str = "DRAM"

    def __post_init__(self) -> None:
        if not self.name or not isinstance(self.name, str):
            raise ValueError("InputSpec.name must be a non-empty string")
        shape = tuple(int(d) for d in self.shape)
        if not shape or any(d <= 0 for d in shape):
            raise ValueError(f"{self.name}: shape {self.shape} must be non-empty with positive dims")
        object.__setattr__(self, "shape", shape)
        if self.dtype not in INPUT_DTYPES:
            raise ValueError(f"{self.name}: dtype {self.dtype!r} not in {INPUT_DTYPES}")
        if self.layout not in INPUT_LAYOUTS:
            raise ValueError(f"{self.name}: layout {self.layout!r} not in {INPUT_LAYOUTS}")
        if self.mem not in INPUT_MEMS:
            raise ValueError(f"{self.name}: mem {self.mem!r} not in {INPUT_MEMS}")

    @property
    def torch_dtype(self) -> torch.dtype:
        return _TORCH_DTYPES[self.dtype]

    def check_host(self, t: Any, *, finite: bool = True) -> torch.Tensor:
        """Validate a host tensor against the spec (shape, dtype and -- ``finite=True`` -- finiteness); raises
        :class:`StaticShapeError`.  The executor checks finiteness once per call (``check_host_inputs``) and passes
        ``finite=False`` at write time (module docstring)."""
        if not isinstance(t, torch.Tensor):
            raise StaticShapeError(f"input {self.name!r}: expected a torch.Tensor, got {type(t).__name__}")
        if tuple(t.shape) != self.shape:
            raise StaticShapeError(f"input {self.name!r}: host shape {tuple(t.shape)} != registered {self.shape}")
        if t.dtype != self.torch_dtype:
            raise StaticShapeError(f"input {self.name!r}: host dtype {t.dtype} != registered {self.torch_dtype}")
        if finite and not is_finite(t):
            raise StaticShapeError(f"input {self.name!r}: host tensor contains non-finite values")
        return t

    @property
    def nbytes(self) -> int:
        return _nbytes(self)

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "shape": list(self.shape),
            "dtype": self.dtype,
            "per_call": self.per_call,
            "layout": self.layout,
            "mem": self.mem,
        }


def as_input_spec(name: str, spec: Any, per_call: bool) -> InputSpec:
    """``InputSpec`` from an ``InputSpec`` or a ``(shape, dtype)`` pair (the ``register_stage`` calling convention)."""
    if isinstance(spec, InputSpec):
        if spec.name != name:
            raise ValueError(f"InputSpec.name {spec.name!r} != key {name!r}")
        if spec.per_call != per_call:
            raise ValueError(f"input {name!r}: per_call={spec.per_call} registered under the {per_call} group")
        return spec
    if not isinstance(spec, (tuple, list)) or len(spec) != 2:
        raise TypeError(f"input {name!r}: expected (shape, dtype) or an InputSpec, got {spec!r}")
    shape, dtype = spec
    return InputSpec(name, tuple(int(d) for d in shape), str(dtype), per_call=per_call)


@dataclass(frozen=True)
class StageSpec:
    """One registered stage: ``fn(inputs, state) -> outputs`` (device tensors), executed in registration order.

    ``inputs`` are executor buffers (per-call and constants) handed to ``fn``; ``reads`` are outputs of earlier stages
    ``fn`` consumes through ``state`` (their addresses are baked into this stage's trace, static-shape §9 "nothing
    copied between A and B"); ``outputs`` are the names ``fn`` must return.
    """

    name: str
    fn: StageFn = field(repr=False, compare=False)
    inputs: Tuple[str, ...]
    outputs: Tuple[str, ...]
    reads: Tuple[str, ...] = ()
    trace: str = "A"

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "inputs": list(self.inputs),
            "reads": list(self.reads),
            "outputs": list(self.outputs),
            "trace": self.trace,
        }


@dataclass(frozen=True)
class TracePlan:
    """One Metal trace: the stages it captures, the executor inputs it consumes and the outputs it produces."""

    name: str
    stages: Tuple[str, ...]
    inputs: Tuple[str, ...]  # per-call executor inputs consumed by these stages
    constants: Tuple[str, ...]
    reads: Tuple[str, ...]  # outputs of earlier traces consumed here
    outputs: Tuple[str, ...]
    blocking: bool  # execute_trace(blocking=...) -- True only for the last trace (plan §4)

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "stages": list(self.stages),
            "inputs": list(self.inputs),
            "constants": list(self.constants),
            "reads": list(self.reads),
            "outputs": list(self.outputs),
            "blocking": self.blocking,
        }


@dataclass(frozen=True)
class CapturePlan:
    """The whole plan as data: ``inputs`` lists every per-call input exactly once (one buffer each, however many
    stages read it), ``constants`` every constant buffer, ``traces`` in execution order, ``result`` the output name
    ``replay`` returns."""

    layout: str
    stages: Tuple[StageSpec, ...]
    traces: Tuple[TracePlan, ...]
    inputs: Tuple[InputSpec, ...]
    constants: Tuple[InputSpec, ...]
    result: str

    def input_names(self) -> Tuple[str, ...]:
        return tuple(s.name for s in self.inputs)

    def constant_names(self) -> Tuple[str, ...]:
        return tuple(s.name for s in self.constants)

    def output_names(self) -> Tuple[str, ...]:
        return tuple(o for st in self.stages for o in st.outputs)

    def check(self) -> None:
        """Internal consistency (raises ``AssertionError``): every per-call input once, every stage in exactly one
        trace, every read produced by an earlier stage, the result an output."""
        names = self.input_names()
        if len(set(names)) != len(names):
            raise AssertionError(f"capture plan lists a per-call input twice: {names}")
        consts = self.constant_names()
        if len(set(consts)) != len(consts) or set(consts) & set(names):
            raise AssertionError(f"constants {consts} overlap / repeat (inputs {names})")
        covered = [s for t in self.traces for s in t.stages]
        if sorted(covered) != sorted(st.name for st in self.stages) or len(set(covered)) != len(covered):
            raise AssertionError(f"traces {covered} do not cover the stages exactly once")
        consumed = {n for t in self.traces for n in t.inputs}
        if consumed != set(names):
            raise AssertionError(f"per-call inputs {sorted(set(names) - consumed)} are consumed by no stage")
        produced: List[str] = []
        for st in self.stages:
            for r in st.reads:
                if r not in produced:
                    raise AssertionError(f"stage {st.name!r} reads {r!r} before any stage produces it")
            produced.extend(st.outputs)
        if len(set(produced)) != len(produced):
            raise AssertionError(f"duplicate output names {produced}")
        if self.result not in produced:
            raise AssertionError(f"result {self.result!r} is not a stage output {produced}")
        blocking = [t.blocking for t in self.traces]
        if blocking != [False] * (len(blocking) - 1) + [True]:
            raise AssertionError(f"only the last trace may block: {blocking}")

    def describe(self) -> Dict[str, Any]:
        return {
            "layout": self.layout,
            "stages": [s.describe() for s in self.stages],
            "traces": [t.describe() for t in self.traces],
            "inputs": [s.describe() for s in self.inputs],
            "constants": [s.describe() for s in self.constants],
            "result": self.result,
            "n_traces": len(self.traces),
            "n_per_call_inputs": len(self.inputs),
            "per_call_bytes": sum(_nbytes(s) for s in self.inputs),
        }


def _nbytes(spec: InputSpec) -> int:
    n = 1
    for d in spec.shape:
        n *= d
    return n * (2 if spec.dtype == "bf16" else 4)


def build_capture_plan(
    layout: str, stages: Sequence[StageSpec], specs: Mapping[str, InputSpec], result: Optional[str] = None
) -> CapturePlan:
    """Group ``stages`` into traces per ``layout`` (plan §4): ``per_stage`` -> one trace per stage (named after it);
    ``two`` -> one trace per tag in :data:`TRACE_TAGS` order ("A" then "B"; tags without stages are dropped)."""
    if layout not in TRACE_LAYOUTS:
        raise ValueError(f"trace layout must be one of {TRACE_LAYOUTS}, got {layout!r}")
    if not stages:
        raise ValueError("no stages registered")
    groups: List[Tuple[str, List[StageSpec]]]
    if layout == "per_stage":
        groups = [(st.name, [st]) for st in stages]
    else:
        by_tag: Dict[str, List[StageSpec]] = {tag: [] for tag in TRACE_TAGS}
        for st in stages:
            by_tag[st.trace].append(st)
        order = [st.trace for st in stages]
        if order != sorted(order, key=TRACE_TAGS.index):
            raise ValueError(f"layout 'two' needs every 'A' stage registered before the 'B' stages, got {order}")
        groups = [(tag, sts) for tag, sts in by_tag.items() if sts]
    traces: List[TracePlan] = []
    produced: List[str] = []
    for i, (name, sts) in enumerate(groups):
        ins = _unique(n for st in sts for n in st.inputs if specs[n].per_call)
        consts = _unique(n for st in sts for n in st.inputs if not specs[n].per_call)
        outs = _unique(o for st in sts for o in st.outputs)
        reads = _unique(r for st in sts for r in st.reads if r not in outs and r in produced)
        produced.extend(outs)
        traces.append(
            TracePlan(
                name=name,
                stages=tuple(st.name for st in sts),
                inputs=ins,
                constants=consts,
                reads=reads,
                outputs=outs,
                blocking=(i == len(groups) - 1),
            )
        )
    res = result if result is not None else stages[-1].outputs[-1]
    plan = CapturePlan(
        layout=layout,
        stages=tuple(stages),
        traces=tuple(traces),
        inputs=tuple(s for s in specs.values() if s.per_call),
        constants=tuple(s for s in specs.values() if not s.per_call),
        result=res,
    )
    plan.check()
    return plan


def _unique(items: Any) -> Tuple[str, ...]:
    out: List[str] = []
    for x in items:
        if x not in out:
            out.append(x)
    return tuple(out)


# --------------------------------------------------------------------------------------------------------------------
# backend seam (ttnn imported lazily)
# --------------------------------------------------------------------------------------------------------------------


class TTNNTraceBackend:
    """The real backend: the ``ttnn`` calls of the module docstring, nothing else."""

    def __init__(self) -> None:
        import ttnn  # lazy: never at module import (plan §2.1 rule)

        self.ttnn = ttnn

    def alloc_tracking(self) -> bool:
        """The value ttnn captured at import (``ttnn.TRACE_ALLOC_TRACKING``)."""
        return bool(getattr(self.ttnn, "TRACE_ALLOC_TRACKING", False))

    def compute_grid(self, device: Any) -> Tuple[int, int]:
        g = device.compute_with_storage_grid_size()
        return int(g.x), int(g.y)

    def allocate(self, spec: InputSpec, device: Any) -> Any:
        from models.experimental.gr00t.tt.layers import to_device

        zeros = torch.zeros(spec.shape, dtype=spec.torch_dtype)
        return to_device(zeros, device, dtype=spec.dtype, mem=spec.mem, layout=spec.layout)

    def write(self, host: torch.Tensor, dev: Any, spec: InputSpec, cq_id: Optional[int]) -> Tuple[float, float]:
        """``copy_host_to_device_tensor`` of a freshly tilized host copy into the persistent buffer ``dev``; returns
        ``(host_s, copy_s)`` -- the ``from_torch`` (host tilize) and the enqueue time (module docstring)."""
        from models.experimental.gr00t.tt.layers import tt_dtype

        ttnn = self.ttnn
        lay = ttnn.TILE_LAYOUT if spec.layout == "TILE" else ttnn.ROW_MAJOR_LAYOUT
        t0 = time.perf_counter()
        h = ttnn.from_torch(host.contiguous(), dtype=tt_dtype(spec.dtype), layout=lay)
        t1 = time.perf_counter()
        if cq_id is None:
            ttnn.copy_host_to_device_tensor(h, dev)
        else:
            ttnn.copy_host_to_device_tensor(h, dev, cq_id)
        return t1 - t0, time.perf_counter() - t1

    def shape(self, t: Any) -> Tuple[int, ...]:
        return tuple(int(d) for d in t.shape)

    def buffer_address(self, t: Any) -> int:
        return int(t.buffer_address())

    def capture_scope(self, device: Any) -> Any:
        """``ttnn.corruptible_allocation_scope(device)`` around one capture window (module docstring): a no-op context
        when ttnn runs without ``TT_METAL_TRACE_ALLOC_TRACKING``, the acknowledgement of the later-trace outputs with it.
        """
        return self.ttnn.corruptible_allocation_scope(device)

    def begin_capture(self, device: Any, cq_id: Optional[int]) -> Any:
        return self.ttnn.begin_trace_capture(device, cq_id=cq_id)

    def end_capture(self, device: Any, tid: Any, cq_id: Optional[int]) -> None:
        self.ttnn.end_trace_capture(device, tid, cq_id=cq_id)

    def execute(self, device: Any, tid: Any, cq_id: Optional[int], blocking: bool) -> None:
        self.ttnn.execute_trace(device, tid, cq_id=cq_id, blocking=blocking)

    def release(self, device: Any, tid: Any) -> None:
        self.ttnn.release_trace(device, tid)

    def deallocate(self, t: Any) -> None:
        self.ttnn.deallocate(t)

    def synchronize(self, device: Any) -> None:
        self.ttnn.synchronize_device(device)

    def record_event(self, device: Any, cq_id: int) -> Any:
        """``ttnn.record_event(device, cq_id)``: completion marker of every command enqueued so far on ``cq_id``."""
        return self.ttnn.record_event(device, cq_id)

    def wait_for_event(self, cq_id: int, event: Any) -> None:
        """``ttnn.wait_for_event(cq_id, event)``: CQ ``cq_id`` stalls until ``event`` completes."""
        self.ttnn.wait_for_event(cq_id, event)

    def num_command_queues(self, device: Any) -> int:
        """Command queues the device was opened with: ``MeshDevice.num_hw_cqs()`` when bound, else a probe that records
        an event on CQ 1 (the binding on this tree exposes no count; ``record_event`` on a missing CQ raises)."""
        fn = getattr(device, "num_hw_cqs", None)
        if fn is not None:
            return int(fn())
        record = getattr(self.ttnn, "record_event", None)
        if record is None:  # a ttnn without events (torch-backed stubs) has no second queue to offer
            return 1
        try:
            record(device, 1)
        except RuntimeError:
            return 1
        return 2


# --------------------------------------------------------------------------------------------------------------------
# executor
# --------------------------------------------------------------------------------------------------------------------


@dataclass
class TraceRecord:
    """A captured trace: its id and the addresses baked into it (checked before every replay, §10 item 9)."""

    plan: TracePlan
    trace_id: Any
    input_addresses: Dict[str, int]
    output_addresses: Dict[str, int]
    capture_s: float


class TraceExecutor:
    """Owns the per-call input buffers; ``register_stage`` -> ``warm`` -> ``capture`` -> ``replay`` x N -> ``release``.

    Args:
        device: the open mesh device (``tt.device.open_gr00t_device``; a fake object in CPU tests).
        dlayout: the baked :class:`~tt.layout.DeviceLayout` whose ``assert_call`` guards every replay.
        layout: ``"per_stage"`` | ``"two"`` (``TTPolicy.trace_layout``, plan §4).
        backend: the ``ttnn`` seam (default :class:`TTNNTraceBackend`; CPU tests inject a fake).
        cq_id: command queue of every capture / replay / input write (plan §4: CQ0; CQ1 writes are a WP-P option).
        prepare: ``prepare(mi, noise) -> {name: host tensor}`` of every per-call input (plan §3.1 host side); used by
            ``warm`` / ``replay`` when ``host_inputs`` is not passed explicitly.
        prepare_constants: ``prepare_constants(mi) -> {name: host tensor}`` of every constant input (uploaded in ``warm``).
        loaded_embodiment_ids: forwarded to ``assert_call`` (§10 item 6).
        require_alloc_tracking: raise unless ttnn runs with ``TT_METAL_TRACE_ALLOC_TRACKING=1`` (CI / traced tests).
        result: the output ``replay`` returns (default: the last output of the last stage).
        cq1_uploads: WP-P lever -- per-call input writes on command queue 1 overlapping the traces on ``cq_id``
            (module docstring; needs ``num_command_queues=2``).  Also :meth:`set_cq1_uploads` before ``warm``.
        prepare_asserts: ``prepare`` runs ``DeviceLayout.assert_call(mi, noise, loaded_embodiment_ids)`` itself, so
            ``warm`` / ``replay`` skip their own pass when they call ``prepare`` (module docstring); ignored -- the
            executor asserts -- whenever ``host_inputs`` are passed explicitly.
    """

    def __init__(
        self,
        device: Any,
        dlayout: DeviceLayout,
        layout: str = "per_stage",
        *,
        backend: Any = None,
        cq_id: Optional[int] = 0,
        prepare: Optional[PrepareFn] = None,
        prepare_constants: Optional[ConstantsFn] = None,
        loaded_embodiment_ids: Optional[Collection[int]] = None,
        require_alloc_tracking: bool = False,
        result: Optional[str] = None,
        cq1_uploads: bool = False,
        prepare_asserts: bool = False,
    ) -> None:
        if not isinstance(dlayout, DeviceLayout):
            raise TypeError(f"dlayout must be a tt.layout.DeviceLayout, got {type(dlayout).__name__}")
        if layout not in TRACE_LAYOUTS:
            raise ValueError(f"layout must be one of {TRACE_LAYOUTS}, got {layout!r}")
        self.device = device
        self.dlayout = dlayout
        self.layout = layout
        self.backend = backend if backend is not None else TTNNTraceBackend()
        self.cq_id = cq_id
        self.prepare = prepare
        self.prepare_constants = prepare_constants
        if prepare_asserts and prepare is None:
            raise ValueError("prepare_asserts=True needs a prepare callable (it is the one that asserts)")
        self.prepare_asserts = bool(prepare_asserts)
        self.loaded_embodiment_ids = (
            None if loaded_embodiment_ids is None else tuple(int(e) for e in loaded_embodiment_ids)
        )
        self._result = result
        # static-shape §10 item 11: refuse a device whose grid differs from the one every config was generated for
        grid = tuple(int(x) for x in self.backend.compute_grid(device))
        if grid != EXPECTED_COMPUTE_GRID:
            raise RuntimeError(f"compute grid {grid} != {EXPECTED_COMPUTE_GRID}; the traced configs are for the p150a")
        # TT_METAL_TRACE_ALLOC_TRACKING: honour the request, never silently run without it
        self.alloc_tracking = bool(self.backend.alloc_tracking())
        if alloc_tracking_requested() and not self.alloc_tracking:
            raise RuntimeError(
                f"{ALLOC_TRACKING_ENV}=1 is set but ttnn was imported without it (set the variable before the first "
                "import ttnn; ttnn reads it once in trace_allocation_config.py)"
            )
        if require_alloc_tracking and not self.alloc_tracking:
            raise RuntimeError(f"this executor requires {ALLOC_TRACKING_ENV}=1 (static-shape §10 item 9)")
        self._stages: List[StageSpec] = []
        self._specs: Dict[str, InputSpec] = {}
        self.buffers: Dict[str, Any] = {}
        self.outputs: Dict[str, Any] = {}
        self.records: List[TraceRecord] = []
        self._plan: Optional[CapturePlan] = None
        self._constants_written = False
        self.warmed = False
        self.captured = False
        self.n_replays = 0
        self.n_warm = 0
        self.timing: Dict[str, float] = {}
        #: per-tensor accounting of the last call's input writes: name -> {bytes, host_s, copy_s} (module docstring)
        self.upload_stats: Dict[str, Dict[str, float]] = {}
        # WP-P 2-CQ uploads (module docstring): writes on CQ 1, traces on ``cq_id``; events serialise them
        self.cq1_uploads = False
        self.write_cq: Optional[int] = cq_id
        self._op_event: Any = None
        self._staging: List[Any] = []  # host tensors of in-flight CQ-1 writes (kept alive until the next sync point)
        if cq1_uploads:
            self.set_cq1_uploads(True)

    # ------------------------------------------------------------------ 2-CQ uploads (WP-P)
    def set_cq1_uploads(self, flag: bool) -> None:
        """Enable / disable the CQ-1 input writes (before ``warm``; the device must have 2 command queues)."""
        if self.warmed or self.captured:
            raise TraceStateError("set_cq1_uploads after warm/capture; release() first")
        flag = bool(flag)
        if flag:
            if self.cq_id is None or int(self.cq_id) != 0:
                raise ValueError(f"cq1_uploads needs the traces on CQ 0, executor cq_id is {self.cq_id}")
            n = self.backend.num_command_queues(self.device)
            if n < 2:
                raise RuntimeError(
                    f"cq1_uploads needs a device opened with num_command_queues=2 (tt.device.open_gr00t_device), got {n}"
                )
            self.write_cq = 1
        else:
            self.write_cq = self.cq_id
        self.cq1_uploads = flag

    def _wait_previous_call(self) -> None:
        """CQ 1 must not overwrite an input buffer a trace of the previous call may still be reading."""
        if self.cq1_uploads and self._op_event is not None:
            self.backend.wait_for_event(self.write_cq, self._op_event)
        self._staging = []

    def _fence_writes(self) -> None:
        """CQ 0 waits for every input write enqueued so far on CQ 1."""
        if self.cq1_uploads:
            ev = self.backend.record_event(self.device, self.write_cq)
            self.backend.wait_for_event(self.cq_id, ev)

    def _mark_call_done(self) -> None:
        if self.cq1_uploads:
            self._op_event = self.backend.record_event(self.device, self.cq_id)

    # ------------------------------------------------------------------ registration
    def register_stage(
        self,
        name: str,
        fn: StageFn,
        inputs: Mapping[str, Any],
        outputs: Sequence[str],
        *,
        constants: Optional[Mapping[str, Any]] = None,
        reads: Sequence[str] = (),
        trace: str = "A",
    ) -> StageSpec:
        """Register ``fn(inputs, state) -> outputs`` (device tensors) as the next stage.

        ``inputs`` / ``constants`` map executor buffer names to ``(shape, dtype)`` (or an :class:`InputSpec`): a name
        registered by an earlier stage must carry the identical spec (one buffer, listed once in the plan); ``reads``
        are outputs of earlier stages; ``outputs`` must be unique across stages; ``trace`` is the ``"A"`` / ``"B"``
        tag of the ``two`` layout.  Registration is closed once ``warm`` ran.
        """
        if self.warmed or self.captured:
            raise TraceStateError("register_stage after warm/capture; build a new executor")
        if not name or any(st.name == name for st in self._stages):
            raise ValueError(f"stage name {name!r} is empty or already registered")
        if not callable(fn):
            raise TypeError(f"stage {name!r}: fn must be callable")
        if trace not in TRACE_TAGS:
            raise ValueError(f"stage {name!r}: trace tag {trace!r} not in {TRACE_TAGS}")
        outs = tuple(str(o) for o in outputs)
        if not outs or len(set(outs)) != len(outs):
            raise ValueError(f"stage {name!r}: outputs {outs} must be non-empty and unique")
        produced = {o for st in self._stages for o in st.outputs}
        clash = set(outs) & (produced | set(self._specs) | set(inputs) | set(constants or {}))
        if clash:
            raise ValueError(f"stage {name!r}: output names {sorted(clash)} clash with existing inputs / outputs")
        rd = tuple(str(r) for r in reads)
        missing = [r for r in rd if r not in produced]
        if missing:
            raise ValueError(f"stage {name!r}: reads {missing} that no earlier stage produces")
        new_specs: Dict[str, InputSpec] = {}
        for group, per_call in ((inputs, True), (constants or {}, False)):
            for n, spec in group.items():
                s = as_input_spec(str(n), spec, per_call)
                if n in new_specs:
                    raise ValueError(f"stage {name!r}: input {n!r} listed twice")
                prev = self._specs.get(n)
                if prev is not None and prev != s:
                    raise ValueError(f"input {n!r} already registered as {prev}, stage {name!r} asks for {s}")
                new_specs[n] = s
        self._specs.update(new_specs)
        st = StageSpec(name=name, fn=fn, inputs=tuple(new_specs), outputs=outs, reads=rd, trace=trace)
        self._stages.append(st)
        self._plan = None
        return st

    @property
    def stages(self) -> Tuple[StageSpec, ...]:
        return tuple(self._stages)

    @property
    def specs(self) -> Dict[str, InputSpec]:
        return dict(self._specs)

    def plan(self) -> CapturePlan:
        """The capture plan as data (``per_stage``: one trace per stage; ``two``: A / B); cached until registration changes."""
        if self._plan is None:
            self._plan = build_capture_plan(self.layout, self._stages, self._specs, self._result)
        return self._plan

    # ------------------------------------------------------------------ buffers
    def allocate(self) -> Dict[str, Any]:
        """Create every input buffer (zeros; persistent, addresses baked at capture).  Idempotent."""
        if not self._stages:
            raise TraceStateError("no stages registered")
        for name, spec in self._specs.items():
            if name not in self.buffers:
                self.buffers[name] = self.backend.allocate(spec, self.device)
        return self.buffers

    def _write(
        self, host_inputs: Mapping[str, torch.Tensor], names: Sequence[str], *, cq: Optional[int] = None
    ) -> None:
        """Write ``names`` from ``host_inputs`` into their buffers on CQ ``cq`` (default ``write_cq``), recording the
        per-tensor cost in :attr:`upload_stats`.  Shape / dtype are re-checked; finiteness was checked by
        :meth:`check_host_inputs` (per-call inputs) or :meth:`_write_constants` (constants) before."""
        cq_id = self.write_cq if cq is None else cq
        for name in names:
            spec = self._specs[name]
            t = spec.check_host(host_inputs[name], finite=False)
            if self.cq1_uploads:
                self._staging.append(t)  # keep the source alive while the CQ-1 DMA may still read it
            t0 = time.perf_counter()
            timing = self.backend.write(t, self.buffers[name], spec, cq_id)
            total = time.perf_counter() - t0
            host_s, copy_s = timing if timing is not None else (float("nan"), float("nan"))
            self.upload_stats[name] = {"bytes": spec.nbytes, "host_s": host_s, "copy_s": copy_s, "total_s": total}

    def write_inputs(
        self, host_inputs: Mapping[str, torch.Tensor], names: Sequence[str], *, cq: Optional[int] = None
    ) -> None:
        """Public entry of :meth:`_write` for callers that drive the traces themselves (``tt.model.TraceReplayer``,
        ``Gr00tTT.run_untraced``): ``check_host_inputs`` first, then this."""
        if not self.buffers:
            raise TraceStateError("no buffers allocated: allocate() / warm() first")
        self._write(host_inputs, names, cq=cq)

    def check_host_inputs(self, host_inputs: Mapping[str, Any]) -> None:
        """Exactly the registered per-call inputs, each matching its spec and finite (mask presence never toggles,
        §10 item 4); the one finiteness pass of a call (module docstring)."""
        want = set(self.plan().input_names())
        got = set(host_inputs)
        if got != want:
            raise StaticShapeError(
                f"per-call inputs {sorted(got)} != registered {sorted(want)} (missing {sorted(want - got)}, extra "
                f"{sorted(got - want)}; a mask toggling between None and a tensor changes the trace, static-shape §10.4)"
            )
        for name in self.plan().input_names():
            self._specs[name].check_host(host_inputs[name], finite=True)

    def _assert_call(self, mi: Any, noise: Optional[torch.Tensor], host_inputs: Optional[Mapping[str, Any]]) -> None:
        """The executor's own static-shape pass -- skipped only when ``prepare`` is about to run and declared that it
        asserts (``prepare_asserts``); explicit ``host_inputs`` always get the executor's pass."""
        if host_inputs is None and self.prepare_asserts:
            return
        self.dlayout.assert_call(mi, noise, self.loaded_embodiment_ids)

    def _host_inputs(self, mi: Any, noise: Optional[torch.Tensor], host_inputs: Optional[Mapping[str, Any]]) -> Any:
        if host_inputs is None:
            if self.prepare is None:
                raise TraceStateError("no host_inputs given and no prepare callable configured")
            host_inputs = self.prepare(mi, noise)
        self.check_host_inputs(host_inputs)
        return host_inputs

    def _write_constants(self, mi: Any, constants: Optional[Mapping[str, Any]]) -> None:
        names = self.plan().constant_names()
        if not names:
            self._constants_written = True
            return
        if constants is None:
            if self.prepare_constants is None:
                raise TraceStateError("constant inputs are registered but no constants / prepare_constants given")
            constants = self.prepare_constants(mi)
        if set(constants) != set(names):
            raise StaticShapeError(f"constant inputs {sorted(constants)} != registered {sorted(names)}")
        for name in names:
            self._specs[name].check_host(constants[name], finite=True)
        self._write(constants, names)
        self._constants_written = True

    # ------------------------------------------------------------------ stage execution
    def _run_stage(self, st: StageSpec) -> None:
        ins = {n: self.buffers[n] for n in st.inputs}
        outs = st.fn(ins, dict(self.outputs))
        if not isinstance(outs, Mapping) or set(outs) != set(st.outputs):
            raise RuntimeError(
                f"stage {st.name!r} returned {sorted(outs) if isinstance(outs, Mapping) else type(outs).__name__}, "
                f"registered outputs are {list(st.outputs)}"
            )
        for n in st.outputs:
            self.outputs[n] = outs[n]

    def _free_outputs(self) -> None:
        seen: List[int] = []
        for t in self.outputs.values():
            if t is None or id(t) in seen:
                continue
            seen.append(id(t))
            self.backend.deallocate(t)
        self.outputs = {}

    # ------------------------------------------------------------------ warm / capture / replay
    def warm(
        self,
        mi: Any,
        noise: Optional[torch.Tensor] = None,
        host_inputs: Optional[Mapping[str, Any]] = None,
        constants: Optional[Mapping[str, Any]] = None,
    ) -> Any:
        """One untraced pass with the real shapes: compiles every program, allocates every lazy buffer, uploads the
        constants (static-shape §10 item 10).  Returns the ``result`` output (a device tensor of the untraced run)."""
        if self.captured:
            raise TraceStateError("warm after capture: release() first")
        plan = self.plan()
        self._assert_call(mi, noise, host_inputs)
        self.allocate()
        t0 = time.perf_counter()
        self._wait_previous_call()
        self._write_constants(mi, constants)
        hi = self._host_inputs(mi, noise, host_inputs)
        self._write(hi, plan.input_names())
        self._fence_writes()
        self._free_outputs()
        self.backend.synchronize(self.device)
        t1 = time.perf_counter()
        for st in self._stages:
            self._run_stage(st)
        self._mark_call_done()
        self.backend.synchronize(self.device)
        self.timing["warm_upload_s"] = t1 - t0
        self.timing["warm_run_s"] = time.perf_counter() - t1
        self.warmed = True
        self.n_warm += 1
        return self.outputs[plan.result]

    def capture(self) -> CapturePlan:
        """Capture every trace of the plan (``begin_trace_capture`` ... ``end_trace_capture``, CQ ``cq_id``) on the
        warm program cache; records the trace ids and every input / output address.  The warm outputs are freed
        first (the captured pass allocates the persistent output buffers)."""
        if not self.warmed:
            raise TraceStateError("capture before warm: the program cache must be warm and every buffer allocated")
        if self.captured:
            raise TraceStateError("already captured; release() before capturing again")
        plan = self.plan()
        self._free_outputs()
        self.backend.synchronize(self.device)
        records: List[TraceRecord] = []
        for tp in plan.traces:
            t0 = time.perf_counter()
            # the outputs of this trace are allocated while the earlier traces are live: acknowledged window (docstring)
            with self._capture_scope():
                tid = self.backend.begin_capture(self.device, self.cq_id)
                try:
                    for st in self._stages:
                        if st.name in tp.stages:
                            self._run_stage(st)
                finally:
                    self.backend.end_capture(self.device, tid, self.cq_id)
            in_addr = {n: self.backend.buffer_address(self.buffers[n]) for n in tp.inputs + tp.constants}
            out_addr = {n: self.backend.buffer_address(self.outputs[n]) for n in tp.outputs}
            records.append(TraceRecord(tp, tid, in_addr, out_addr, time.perf_counter() - t0))
        self.backend.synchronize(self.device)
        self.records = records
        self.captured = True
        self.timing["capture_s"] = sum(r.capture_s for r in records)
        return plan

    def _capture_scope(self) -> Any:
        """The backend's capture-window scope (``TTNNTraceBackend.capture_scope``); a null context for backends without one."""
        scope = getattr(self.backend, "capture_scope", None)
        if scope is None:
            return contextlib.nullcontext()
        return scope(self.device)

    def check_addresses(self) -> None:
        """Every traced input buffer and output tensor still lives at its captured address (§10 item 9)."""
        if not self.captured:
            raise TraceStateError("no captured trace")
        for rec in self.records:
            for name, addr in rec.input_addresses.items():
                now = self.backend.buffer_address(self.buffers[name])
                if now != addr:
                    raise StaticShapeError(
                        f"trace {rec.plan.name!r}: input buffer {name!r} moved {addr:#x} -> {now:#x} (reallocated after capture)"
                    )
            for name, addr in rec.output_addresses.items():
                now = self.backend.buffer_address(self.outputs[name])
                if now != addr:
                    raise StaticShapeError(
                        f"trace {rec.plan.name!r}: output {name!r} moved {addr:#x} -> {now:#x} (deallocated / replaced?)"
                    )

    def replay(
        self, mi: Any, host_inputs: Optional[Mapping[str, Any]] = None, noise: Optional[torch.Tensor] = None
    ) -> Any:
        """Static-shape asserts -> address asserts -> write every per-call input -> execute every trace (non-blocking
        except the last).  Returns the ``result`` output tensor (its buffer holds the new result after the call).
        The addresses are checked before any buffer is written so a moved buffer is refused untouched.

        Timings (seconds, ``timing``): ``last_replay_prepare_s`` (asserts + host inputs + finiteness),
        ``last_replay_upload_s`` (from the call start to the first ``execute_trace``: prepare + the writes that gate
        the first trace -- every write on 1 CQ, the first trace's inputs with ``cq1_uploads``), ``last_replay_s``.
        """
        if not self.captured:
            raise TraceStateError("replay before capture")
        plan = self.plan()
        t0 = time.perf_counter()
        self._assert_call(mi, noise, host_inputs)
        hi = self._host_inputs(mi, noise, host_inputs)
        self.check_addresses()
        t_prep = time.perf_counter()
        if not self.cq1_uploads:
            self._write(hi, plan.input_names())  # unconditionally, every call (pi05 §4.1 item 8)
            t1 = time.perf_counter()
            for rec in self.records:
                self.backend.execute(self.device, rec.trace_id, self.cq_id, rec.plan.blocking)
        else:
            # every input exactly once, before the first trace that lists it; CQ 1 writes overlap the earlier traces
            self._wait_previous_call()
            remaining = list(plan.input_names())
            t1 = t0
            for rec in self.records:
                names = [n for n in rec.plan.inputs if n in remaining]
                for n in names:
                    remaining.remove(n)
                self._write(hi, names)
                self._fence_writes()
                if t1 == t0:
                    t1 = time.perf_counter()
                self.backend.execute(self.device, rec.trace_id, self.cq_id, rec.plan.blocking)
            if remaining:
                raise AssertionError(f"per-call inputs {remaining} are consumed by no trace")
            self._mark_call_done()
        self.n_replays += 1
        self.timing["last_replay_prepare_s"] = t_prep - t0
        self.timing["last_replay_upload_s"] = t1 - t0
        self.timing["last_replay_s"] = time.perf_counter() - t0
        return self.outputs[plan.result]

    def mark_external_call(self) -> None:
        """Record the completion marker of traces / eager stages enqueued on CQ ``cq_id`` outside :meth:`replay`
        (``TraceReplayer.replay``, ``Gr00tTT.run_untraced``): with ``cq1_uploads`` the next call's CQ-1 writes wait
        for it before overwriting an input buffer (module docstring).  A no-op on 1 CQ."""
        self._mark_call_done()

    def wait_previous_call(self) -> None:
        """Public :meth:`_wait_previous_call` for callers that write on CQ 1 outside :meth:`replay`; a no-op on 1 CQ
        (writes on the trace CQ are ordered with the traces by the queue itself)."""
        self._wait_previous_call()

    def result(self) -> Any:
        """The ``result`` output tensor of the last warm / replay."""
        return self.outputs[self.plan().result]

    def release(self) -> None:
        """Release every trace, free the outputs and the input buffers; the executor can be warmed again."""
        for rec in self.records:
            self.backend.release(self.device, rec.trace_id)
        self.records = []
        self.captured = False
        self._free_outputs()
        for t in self.buffers.values():
            self.backend.deallocate(t)
        self.buffers = {}
        self._constants_written = False
        self._op_event = None
        self._staging = []
        self.warmed = False

    # ------------------------------------------------------------------ reporting
    def describe(self) -> Dict[str, Any]:
        """JSON-able summary: the plan, the captured addresses, alloc tracking, counters and timings."""
        d: Dict[str, Any] = {
            "layout": self.layout,
            "cq_id": self.cq_id,
            "cq1_uploads": self.cq1_uploads,
            "write_cq": self.write_cq,
            "prepare_asserts": self.prepare_asserts,
            "upload_stats": {k: dict(v) for k, v in self.upload_stats.items()},
            "alloc_tracking": self.alloc_tracking,
            "alloc_tracking_env": os.environ.get(ALLOC_TRACKING_ENV),
            "warmed": self.warmed,
            "captured": self.captured,
            "n_warm": self.n_warm,
            "n_replays": self.n_replays,
            "timing": dict(self.timing),
            "dlayout": {"version": self.dlayout.version, "layout": self.dlayout.layout_name},
        }
        if self._stages:
            d["plan"] = self.plan().describe()
        if self.captured:
            d["traces"] = [
                {
                    "name": r.plan.name,
                    "inputs": {k: hex(v) for k, v in r.input_addresses.items()},
                    "outputs": {k: hex(v) for k, v in r.output_addresses.items()},
                    "capture_s": r.capture_s,
                }
                for r in self.records
            ]
        return d


# --------------------------------------------------------------------------------------------------------------------
# WP-P: resident-table token embedding gather (mb2 §B.7)
# --------------------------------------------------------------------------------------------------------------------


class DeviceEmbeddingGather:
    """``ttnn.embedding`` of the text rows from a resident ROW_MAJOR bf16 table (module docstring, WP-P lever).

    Args:
        table: the LLM ``embed_tokens`` table ``[V, E]`` bf16 (``TTWeights._embed_table_tensor()`` / the plan tensor
            ``llm.embed_tokens`` under ``include_embed_table=True``); uploaded once as ``[1, 1, V, E]`` ROW_MAJOR DRAM.
        device: the open mesh device.
        s_pad: the padded prompt length (a tile multiple; the TILE output needs ``L % 32 == 0``).
        name: executor input name of the ids (:attr:`spec`).
        zero_slots: half-open ``(lo, hi)`` row runs to zero (the image slots of the layout, ``SlotLayout.image_slots``)
            so the gather equals ``TTWeights.embed_rows(ids, slots)`` exactly; ``()`` = no zeroing (the ``TokenSplicer``
            overwrites those rows anyway).
        mem: memory preset of the gathered rows (``"L1"`` | ``"DRAM"``).
    """

    def __init__(
        self,
        table: torch.Tensor,
        device: Any,
        *,
        s_pad: int,
        name: str = "input_ids",
        zero_slots: Sequence[Tuple[int, int]] = (),
        mem: str = "L1",
    ) -> None:
        import ttnn

        from models.experimental.gr00t.tt.layers import to_device

        if not isinstance(table, torch.Tensor) or table.ndim != 2 or table.dtype != torch.bfloat16:
            raise TypeError(
                f"table must be a bf16 [V, E] torch tensor, got {getattr(table, 'shape', None)} {getattr(table, 'dtype', None)}"
            )
        if int(s_pad) <= 0 or int(s_pad) % 32:
            raise ValueError(f"s_pad must be a positive multiple of 32, got {s_pad}")
        if mem not in INPUT_MEMS:
            raise ValueError(f"mem must be one of {INPUT_MEMS}, got {mem!r}")
        self.ttnn = ttnn
        self.device = device
        self.vocab, self.width = int(table.shape[0]), int(table.shape[1])
        self.s_pad = int(s_pad)
        self.name = str(name)
        self.mem = mem
        self.spec = InputSpec(self.name, (1, 1, 1, self.s_pad), "uint32", per_call=True, layout="ROW_MAJOR")
        t0 = time.perf_counter()
        self.table = ttnn.from_torch(
            table.reshape(1, 1, self.vocab, self.width).clone(),  # anon copy: pinning a file-backed mmap livelocks on kernel 7.0.0-38+
            dtype=ttnn.bfloat16,
            layout=ttnn.ROW_MAJOR_LAYOUT,
            device=device,
            memory_config=ttnn.DRAM_MEMORY_CONFIG,
        )
        ttnn.synchronize_device(device)
        self.upload_s = time.perf_counter() - t0
        self.table_bytes = self.vocab * self.width * 2
        slots = tuple((int(lo), int(hi)) for lo, hi in zero_slots)
        for lo, hi in slots:
            if not 0 <= lo < hi <= self.s_pad:
                raise ValueError(f"zero slot ({lo}, {hi}) outside [0, {self.s_pad})")
        self.zero_slots = slots
        self.row_mask: Any = None
        if slots:
            m = torch.ones(1, 1, self.s_pad, 1, dtype=torch.bfloat16)
            for lo, hi in slots:
                m[:, :, lo:hi] = 0
            self.row_mask = to_device(m, device, dtype="bf16", mem="DRAM", layout="TILE")

    def host_ids(self, input_ids_padded: Any) -> torch.Tensor:
        """``SlotLayout.input_ids_padded`` ``(1, S_pad)`` -> int32 ``[1, 1, 1, S_pad]`` (the uint32 upload; ``InputSpec``
        checks it)."""
        ids = torch.as_tensor(input_ids_padded)
        if ids.ndim != 2 or ids.shape[0] != 1 or int(ids.shape[1]) != self.s_pad:
            raise StaticShapeError(f"input_ids_padded must be (1, {self.s_pad}), got {tuple(ids.shape)}")
        if int(ids.min()) < 0 or int(ids.max()) >= self.vocab:
            raise StaticShapeError(f"token ids outside [0, {self.vocab})")
        return self.spec.check_host(ids.reshape(1, 1, 1, self.s_pad).to(torch.int32).contiguous())

    def gather(self, ids: Any) -> Any:
        """Device ids ``[1, 1, 1, S_pad]`` uint32 -> ``[1, 1, S_pad, E]`` bf16 TILE (image slots zeroed when configured)."""
        ttnn = self.ttnn
        from models.experimental.gr00t.tt.device import resolve_mem

        s = tuple(int(d) for d in ids.shape)
        if s != (1, 1, 1, self.s_pad):
            raise StaticShapeError(f"ids must be [1, 1, 1, {self.s_pad}], got {s}")
        mem = resolve_mem(self.mem)
        out = ttnn.embedding(ids, self.table, layout=ttnn.TILE_LAYOUT, memory_config=mem)
        os_ = tuple(int(d) for d in out.shape)
        if os_ == (1, self.s_pad, self.width):  # the op returns rank 3 [B, L, E] for [1, 1, 1, L] ids (this tree)
            out = ttnn.reshape(out, (1, 1, self.s_pad, self.width))  # free view (tile-aligned rows, same width)
            os_ = tuple(int(d) for d in out.shape)
        if os_ != (1, 1, self.s_pad, self.width):
            raise RuntimeError(f"embedding returned {os_}, expected (1, 1, {self.s_pad}, {self.width})")
        if self.row_mask is not None:
            masked = ttnn.mul(out, self.row_mask, memory_config=mem)
            ttnn.deallocate(out)
            out = masked
        return out

    def release(self) -> None:
        self.ttnn.deallocate(self.table)
        if self.row_mask is not None:
            self.ttnn.deallocate(self.row_mask)

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "vocab": self.vocab,
            "width": self.width,
            "s_pad": self.s_pad,
            "table_bytes": self.table_bytes,
            "table_upload_s": self.upload_s,
            "zero_slots": [list(s) for s in self.zero_slots],
            "mem": self.mem,
            "spec": self.spec.describe(),
        }


__all__ = [
    "ALLOC_TRACKING_ENV",
    "DeviceEmbeddingGather",
    "INPUT_DTYPES",
    "TRACE_TAGS",
    "CapturePlan",
    "InputSpec",
    "StageSpec",
    "TTNNTraceBackend",
    "TraceExecutor",
    "TracePlan",
    "TraceRecord",
    "TraceStateError",
    "alloc_tracking_requested",
    "as_input_spec",
    "build_capture_plan",
    "is_finite",
]
