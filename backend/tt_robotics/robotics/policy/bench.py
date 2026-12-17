# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt robotics bench` (DEVSTACK-684): latency of a served policy, and the control rate it can sustain.

    result = run(connect(url), n=100, rate_hz=10)

Sends a stream of valid observations (the server's `/demo` request, or yours) one at a time, at `rate_hz` or back to
back, and splits each query's latency three ways: the client's round trip, the server's own `timing_ms.total`, and
`timing_ms.device`. From the horizon and the measured latency it works out the control rate (`control()`, written
down in docs/POLICY-SERVER.md):

- L: the p95 client round trip, what a robot loop waits for a chunk;
- requery rate = 1000 / L: fresh chunks per second, one request at a time;
- K actions executed per chunk (`--execute`, default the whole horizon H);
- pipelined (ask for the next chunk while executing this one): the loop never runs dry up to
  K x requery rate actions per second; at a control rate f, ceil(L x f / 1000) actions of each new chunk are
  already in the past when it arrives;
- blocking (ask, wait, execute K, ask again): K / (K / f + L / 1000) actions per second on average, the robot
  pausing L every K / f seconds.
"""
from __future__ import annotations

import math
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field

from . import contract
from .client import HttpError, Starting, Unreachable


class BenchError(Exception):
    """The bench could not run (no demo, a request the server refuses, nothing answers)."""


@dataclass
class BenchResult:
    model: str | None
    url: str
    contract: str
    n: int
    rate_hz: float | None                        # None: back to back
    achieved_hz: float | None                    # queries started per second (None for one query)
    errors: int                                  # answers other than 200
    latency_ms: dict                             # {"client": {...}, "server": {...}, "device": {...} | None}
    horizon: int
    control: dict
    load: bool = False
    loaded: dict | None = None                   # the same measurement under load, when --load
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def percentiles(xs: list[float]) -> dict | None:
    """p50, p95, max and mean in ms (linear interpolation between ranks, as numpy's default)."""
    if not xs:
        return None
    s = sorted(xs)

    def pct(p: float) -> float:
        k = (len(s) - 1) * p / 100.0
        lo, hi = math.floor(k), math.ceil(k)
        return s[lo] + (s[hi] - s[lo]) * (k - lo)

    return {"p50": round(pct(50), 2), "p95": round(pct(95), 2), "max": round(s[-1], 2),
            "mean": round(sum(s) / len(s), 2), "n": len(s)}


def control(latency_p95_ms: float, horizon: int, execute: int | None = None, control_hz: float | None = None) -> dict:
    """The control rate a policy with this latency and horizon sustains (see the module docstring)."""
    k = min(execute or horizon, horizon)
    requery = 1000.0 / latency_p95_ms if latency_p95_ms > 0 else math.inf
    out = {"latency_ms": round(latency_p95_ms, 2), "horizon": horizon, "execute": k,
           "requery_hz": round(requery, 2), "supported_control_hz": round(k * requery, 1), "at_hz": None}
    explain = (f"One chunk per {latency_p95_ms:.0f} ms (p95 round trip) is {requery:.1f} fresh chunks per second. "
               f"Executing {k} of every {horizon} actions while the next chunk is computed, the loop keeps up with "
               f"a robot running at up to {k * requery:.0f} actions per second.")
    if control_hz:
        stale = math.ceil(latency_p95_ms * control_hz / 1000.0)
        chunk_s = k / control_hz
        blocking = k / (chunk_s + latency_p95_ms / 1000.0)
        out["at_hz"] = {"control_hz": control_hz, "chunk_s": round(chunk_s, 3), "stale_actions": stale,
                        "fresh_actions": max(horizon - stale, 0), "keeps_up": k * requery >= control_hz,
                        "blocking_hz": round(blocking, 2)}
        explain += (f" At {control_hz:g} Hz: pipelined, {stale} action(s) of each new chunk are already past when it "
                    f"arrives; blocking, the robot averages {blocking:.1f} Hz, pausing {latency_p95_ms:.0f} ms every "
                    f"{chunk_s:.2f} s.")
    out["explain"] = explain
    return out


def measure(client, body: dict, n: int, rate_hz: float | None = None, warmup: int = 3,
            on_progress: Callable[[int, int], None] | None = None, max_s: float | None = None,
            stop=None) -> dict:
    """`n` queries of `body` (after `warmup` unrecorded ones): latencies, errors and the achieved rate. With `max_s`,
    it stops at that many seconds, and with `stop` (an Event) as soon as it is set; `n` in the result is what
    completed."""
    for _ in range(warmup):
        r = client.predict(body)
        if not r.ok:
            _refused(r)
    client_ms: list[float] = []
    server_ms: list[float] = []
    device_ms: list[float] = []
    errors = 0
    period = 1.0 / rate_hz if rate_hz else 0.0
    starts: list[float] = []
    t0 = time.perf_counter()
    for i in range(n):
        if (max_s is not None and i and time.perf_counter() - t0 >= max_s) or (stop is not None and stop.is_set()):
            break
        if period:
            delay = t0 + i * period - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
        starts.append(time.perf_counter())
        r = client.predict(body)
        if not r.ok and i == 0 and r.status == 503:
            raise Starting(f"{client.url}/predict: HTTP 503; got {str(r.doc)[:300]}")
        if not r.ok and i == 0 and (off := _off_contract(r)):   # it takes no request of this shape: nothing to time
            raise off
        if not r.ok:
            errors += 1
        else:
            if r.ms is not None:
                client_ms.append(r.ms)
            t = r.doc.get("timing_ms") if isinstance(r.doc, dict) else None
            if isinstance(t, dict):
                if isinstance(t.get("total"), (int, float)):
                    server_ms.append(float(t["total"]))
                if isinstance(t.get("device"), (int, float)):
                    device_ms.append(float(t["device"]))
        if on_progress:
            on_progress(i + 1, n)
    done = len(starts)
    if not done:
        return {"latency_ms": {"client": None, "server": None, "device": None}, "errors": 0, "n": 0,
                "stopped_early": True, "achieved_hz": None}
    if errors == done:
        raise BenchError(f"none of the {done} requests answered 200")
    span = starts[-1] - starts[0]                   # n starts span n - 1 intervals
    return {"latency_ms": {"client": percentiles(client_ms), "server": percentiles(server_ms),
                           "device": percentiles(device_ms)},
            "errors": errors, "n": done, "stopped_early": done < n,
            "achieved_hz": round((done - 1) / span, 2) if done > 1 and span > 0 else None}


def _off_contract(r) -> contract.ContractError | None:
    """A refusal that says the server's own request schema is not the contract's (`check.request_schema_refusal`)."""
    from .check import request_schema_refusal

    detail = r.doc.get("detail", r.doc) if isinstance(r.doc, dict) else r.doc
    wants = request_schema_refusal(r.status, detail)
    return contract.ContractError("predict-request", [contract.FieldError(
        "/predict", f"takes its own request format, not the contract's (HTTP {r.status}): {wants}")]) if wants else None


def _refused(r) -> None:
    if r.status == 503:
        raise Starting(f"/predict: HTTP 503; got {str(r.doc)[:300]}")
    raise _off_contract(r) or BenchError(f"the server refuses the request (HTTP {r.status}): {str(r.doc)[:300]}")


def run(client, n: int = 50, rate_hz: float | None = None, warmup: int = 3, observation: dict | None = None,
        execute: int | None = None, control_hz: float | None = None,
        on_progress: Callable[[int, int], None] | None = None, load=None) -> BenchResult:
    """Bench the policy behind `client` quietly, then, with `load` (a `load.Load`), the same again under it.
    Raises BenchError or Unreachable when it cannot run, Starting when the server says it is not ready yet (status
    `starting`, or HTTP 503), and contract.ContractError when the server's /info, /demo or request schema does not
    follow the policy-server contract."""
    info = client.info()
    inputs = info.inputs
    if info.status == "starting":
        raise Starting(f"{client.url}/info: status starting")
    if observation is None:
        try:
            demo = client.demo()
        except HttpError as e:     # a failing server, not a document of another shape
            raise BenchError(f"its /demo answered HTTP {e.status}: {str(e.doc)[:300]}") from None
        if demo is None:
            raise BenchError("the server ships no /demo request; pass one with --observation FILE")
        observation = demo.request.model_dump()
    problems = contract.validate_observation(observation, inputs)
    if problems:
        raise BenchError("the request does not fit /info: " + "; ".join(map(str, problems[:5])))
    m = measure(client, observation, n, rate_hz, warmup, on_progress)
    lat = m["latency_ms"]
    l95 = (lat["client"] or lat["server"] or {}).get("p95")
    hz = control_hz or inputs.fps
    loaded = None
    if load is not None:
        with load:
            m2 = measure(client, observation, n, rate_hz, 0, on_progress, max_s=load.seconds, stop=load.aborted)
        l95b = (m2["latency_ms"]["client"] or m2["latency_ms"]["server"] or {}).get("p95")
        loaded = {**m2, "rate_hz": rate_hz, "load": load.summary(),
                  "control": control(l95b, inputs.action_horizon, execute, hz) if l95b else {}}
    notes = list(client.notes)
    if lat["device"] is None:
        notes.append("the server reports no timing_ms.device")
    if client.url.startswith("recorded:"):
        notes.append("a recording: the latencies are the recorded server's, the same for every query")
    return BenchResult(model=info.name or info.model, url=client.url, contract=client.contract, n=n, rate_hz=rate_hz,
                       achieved_hz=m["achieved_hz"], errors=m["errors"], latency_ms=lat,
                       horizon=inputs.action_horizon,
                       control=control(l95, inputs.action_horizon, execute, hz) if l95 else {},
                       load=load is not None, loaded=loaded, notes=notes)


__all__ = ["BenchError", "BenchResult", "Starting", "Unreachable", "control", "measure", "percentiles", "run"]
