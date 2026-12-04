# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Shared HTTP plumbing for the model clients: one pooled client, timing, health and stats."""
from __future__ import annotations

import asyncio
import base64
import io
import os
import statistics
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any

import httpx
import numpy as np
from PIL import Image

from ..config import Endpoint, endpoints

_client: httpx.AsyncClient | None = None


def client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=3.0),
                                    limits=httpx.Limits(max_connections=64, max_keepalive_connections=32))
    return _client


class ModelUnavailable(RuntimeError):
    def __init__(self, ep: Endpoint, why: str):
        super().__init__(f"{ep.name} (chip {ep.chip}) is unavailable: {why}")
        self.endpoint = ep
        self.why = why


@dataclass
class Stats:
    latencies: deque = field(default_factory=lambda: deque(maxlen=200))
    calls: int = 0
    errors: int = 0
    last_error: str | None = None
    healthy: bool | None = None
    checked_at: float = 0.0
    busy: bool = False            # answering a long request, so its health check timed out
    ok_at: float = 0.0            # last time its health check answered
    down_until: float = 0.0       # monotonic time until which calls are skipped (it refused a connection)
    down_why: str = ""

    def mark_down(self, why: str) -> None:
        self.down_until, self.down_why = time.monotonic() + DOWN_FOR_S, why

    def mark_up(self) -> None:
        self.down_until, self.down_why = 0.0, ""

    def p50(self) -> float | None:
        return round(statistics.median(self.latencies), 1) if self.latencies else None


STATS: dict[str, Stats] = {}

# A model that refused a connection is skipped for this long instead of being retried on every frame,
# so processing without the models (degraded mode) runs at CPU speed (tt-robotics-map 11.3).
DOWN_FOR_S = float(os.environ.get("TT_ROBOTICS_MODEL_DOWN_S", "15"))


class PriorityGate:
    """At most `capacity` requests in flight to a chip; lower priority numbers go first.

    The chip runs one request at a time anyway (a co-host takes turns), so this only decides the
    order: a live overlay frame must not queue behind a backlog of offline work.
    """

    def __init__(self, capacity: int):
        import heapq as _heapq
        self._heapq = _heapq
        self.capacity, self.inflight = capacity, 0
        self._waiting: list = []
        self._seq = 0

    async def acquire(self, priority: int) -> None:
        if self.inflight < self.capacity and not self._waiting:
            self.inflight += 1
            return
        fut = asyncio.get_running_loop().create_future()
        self._seq += 1
        self._heapq.heappush(self._waiting, (priority, self._seq, fut))
        try:
            await fut
        except asyncio.CancelledError:
            if fut.done() and not fut.cancelled():
                self.release()
            else:
                self._waiting = [w for w in self._waiting if w[2] is not fut]
                self._heapq.heapify(self._waiting)
            raise

    def release(self) -> None:
        while self._waiting:
            _, _, fut = self._heapq.heappop(self._waiting)
            if not fut.done():
                fut.set_result(None)   # hand the slot over directly
                return
        self.inflight -= 1

    def snapshot(self) -> dict:
        return {"inflight": self.inflight, "waiting": len(self._waiting)}


def stats(key: str) -> Stats:
    return STATS.setdefault(key, Stats())


def served(ep: Endpoint, ms: float, backend: str = "tt") -> dict:
    return {"model": ep.name, "chip": ep.chip if backend == "tt" else None, "backend": backend, "ms": round(ms, 1)}


async def post_json(key: str, path: str, payload: dict, timeout: float = 30.0, retries: int = 1,
                    gate: "PriorityGate | None" = None, priority: int = 1) -> tuple[Any, float]:
    """POST JSON to a model; returns (response json, wall ms). Raises ModelUnavailable."""
    if gate is not None:
        await gate.acquire(priority)
        try:
            return await post_json(key, path, payload, timeout, retries)
        finally:
            gate.release()
    ep = endpoints()[key]
    st = stats(key)
    if time.monotonic() < st.down_until:   # refused a connection moments ago: do not wait on it again
        st.errors += 1
        raise ModelUnavailable(ep, f"skipped for {st.down_until - time.monotonic():.0f} s more ({st.down_why})")
    last: Exception | None = None
    for attempt in range(retries + 1):
        t0 = time.perf_counter()
        try:
            r = await client().post(ep.url + path, json=payload, timeout=timeout)
            ms = (time.perf_counter() - t0) * 1000
            if r.status_code >= 500 and attempt < retries:
                last = RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
                await asyncio.sleep(0.2)
                continue
            if r.status_code >= 400:
                raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
            st.calls += 1
            st.latencies.append(ms)
            st.mark_up()
            return r.json(), ms
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:   # nothing listens there: no point retrying now
            last = e
            st.mark_down(f"{type(e).__name__}: {e}"[:200])
            break
        except (httpx.HTTPError, RuntimeError) as e:  # noqa: PERF203
            last = e
            if attempt < retries and not isinstance(e, RuntimeError):
                await asyncio.sleep(0.3)
                continue
            break
    st.errors += 1
    st.last_error = str(last)
    raise ModelUnavailable(ep, str(last))


BUSY_GRACE_S = 120.0   # a model that answered this recently and now only times out is busy, not down


async def health(key: str, timeout: float = 2.0) -> bool:
    """Up when its health check answers, or when it only timed out (a co-host serves one request at a time)
    and answered within BUSY_GRACE_S. Refused connections and errors are down at once."""
    ep = endpoints()[key]
    st = stats(key)
    try:
        r = await client().get(ep.url + ep.health, timeout=timeout)
        ok, st.busy = r.status_code < 400, False
    except (httpx.ConnectError, httpx.ConnectTimeout) as e:
        ok = st.busy = False
        st.mark_down(f"{type(e).__name__}: {e}"[:200])
    except httpx.TimeoutException:
        ok = st.busy = time.time() - st.ok_at < BUSY_GRACE_S
    except httpx.HTTPError:
        ok = st.busy = False
    if ok:
        st.mark_up()
    if ok and not st.busy:
        st.ok_at = time.time()
    st.healthy, st.checked_at = ok, time.time()
    return ok


def encode_jpeg(img: np.ndarray, max_width: int = 960, quality: int = 88) -> tuple[str, float]:
    """RGB uint8 array -> (base64 JPEG, scale applied). Downscales wide frames to save transfer time."""
    h, w = img.shape[:2]
    scale = 1.0
    pil = Image.fromarray(img)
    if w > max_width:
        scale = max_width / w
        pil = pil.resize((max_width, round(h * scale)), Image.BILINEAR)
    buf = io.BytesIO()
    pil.save(buf, format="JPEG", quality=quality)
    return base64.b64encode(buf.getvalue()).decode(), scale


def decode_image(b64: str) -> np.ndarray:
    return np.asarray(Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB"))
