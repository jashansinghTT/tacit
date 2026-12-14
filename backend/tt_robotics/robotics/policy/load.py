# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""What `tt robotics bench --load` runs next to the policy: the perception models answering requests and the host
CPU busy, as on a robot that perceives while it acts (DEVSTACK-684).

    with Load(cpu=8, seconds=60) as load:   # cpu: busy processes (default: half the cores)
        ...measure for at most load.seconds...
    load.summary()                          # what ran: processes, perception requests and errors, load average

The whole run is bounded: the perception probe waits at most PROBE_S, the measurement stops at `seconds`, and
stopping waits at most STOP_S for a request in flight, so a loaded box (where every query slows down) cannot
stretch it.

The perception requests are the reference app's own (RF-DETR objects, Gaze-LLE gaze, VGGT geometry on the vision
co-host) on a synthetic 640x480 frame, with at most one request in flight per model. Before the run each model must
answer its /health and one request; those that do not are left out and named. During the run, the first request
that fails or takes longer than REQUEST_TIMEOUT_S stops the whole loaded measurement (`aborted`), and the summary
says which model stopped answering: a model under test is never pushed past the point where it stops answering.
"""
from __future__ import annotations

import asyncio
import base64
import io
import multiprocessing as mp
import os
import threading
import time

PROBE_S = 20.0
STOP_S = 10.0
REQUEST_TIMEOUT_S = 15.0          # a perception request that takes longer counts as "stopped answering"


def _spin(stop) -> None:
    """A busy core until `stop` is set or the process that started it is gone (a killed bench leaves none)."""
    parent = os.getppid()
    n = 0
    while not stop.is_set() and os.getppid() == parent:
        for _ in range(100_000):
            n += 1


def _frame() -> str:
    import numpy as np
    from PIL import Image

    rng = np.random.default_rng(0)
    arr = (rng.random((480, 640, 3)) * 255).astype("uint8")
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _why(e: BaseException) -> str:
    return "no answer in %.0f s" % REQUEST_TIMEOUT_S if isinstance(e, TimeoutError) else f"{type(e).__name__}: {e}"[:200]


def healthy(name: str) -> str | None:
    """None when the perception model `name` answers its /health with 200 now, else why not."""
    import httpx

    from ...config import endpoints

    ep = endpoints().get(name)
    if ep is None:
        return "not in this recipe"
    try:
        r = httpx.get(ep.url.rstrip("/") + ep.health, timeout=3.0)
    except httpx.HTTPError as e:
        return f"/health: {type(e).__name__}"
    return None if r.status_code == 200 else f"/health answered {r.status_code}"


def perception_calls(frame: str) -> dict:
    """name -> async callable making one request of the reference app's perception pipeline."""
    from ...models import vision

    return {
        "rfdetr": lambda: vision.rfdetr(frame, 1.0),
        "gaze": lambda: vision.gaze(frame, 1.0, [[260.0, 100.0, 380.0, 240.0]]),
        "vggt": lambda: vision.vggt([frame, frame], outputs=("depth",)),
    }


class Load:
    def __init__(self, cpu: int | None = None, perception: bool = True, seconds: float = 60.0):
        self.cpu = max(1, (os.cpu_count() or 2) // 2) if cpu is None else cpu
        self.seconds = seconds
        self.perception = perception
        self.requests: dict[str, int] = {}
        self.not_answering: dict[str, str] = {}   # left out before the run, and why
        self.stopped_because: str | None = None   # a model that stopped answering during the run
        self.aborted = threading.Event()          # set with stopped_because: the measurement stops at once
        self._stop = threading.Event()
        self._procs: list = []
        self._threads: list[threading.Thread] = []
        self._loadavg_before: float | None = None
        self._loadavg: list[float] = []
        self._t0 = 0.0

    def __enter__(self) -> Load:
        self._loadavg_before = os.getloadavg()[0]
        self._t0 = time.monotonic()
        ctx = mp.get_context("spawn")
        self._mp_stop = ctx.Event()
        self._procs = [ctx.Process(target=_spin, args=(self._mp_stop,), daemon=True) for _ in range(self.cpu)]
        for p in self._procs:
            p.start()
        if self.perception:                       # one thread, one event loop: the vision clients share both
            ready = threading.Event()
            t = threading.Thread(target=lambda: asyncio.run(self._perceive(ready)), daemon=True)
            t.start()
            self._threads.append(t)
            ready.wait(timeout=PROBE_S)
        time.sleep(1.0)                           # let the load settle before the first timed query
        return self

    def __exit__(self, *exc) -> None:
        self._loadavg = list(os.getloadavg())
        self._stop.set()
        self._mp_stop.set()
        for t in self._threads:
            t.join(timeout=STOP_S)
        for p in self._procs:
            p.join(timeout=5)
            if p.is_alive():
                p.terminate()
        self._elapsed = time.monotonic() - self._t0

    async def _perceive(self, ready: threading.Event) -> None:
        """Admit each model that answers /health and one request, then keep one request in flight per admitted
        model until stopped; the first failure stops everything."""
        calls = {}
        try:
            for name, call in perception_calls(_frame()).items():
                why = await asyncio.to_thread(healthy, name)
                if why is None:
                    try:
                        await asyncio.wait_for(call(), REQUEST_TIMEOUT_S)
                        calls[name] = call
                        continue
                    except Exception as e:  # noqa: BLE001 - any failure means: not part of this load
                        why = _why(e)
                self.not_answering[name] = why
        finally:
            ready.set()

        async def member(name: str, call) -> None:
            while not self._stop.is_set():
                try:
                    await asyncio.wait_for(call(), REQUEST_TIMEOUT_S)
                except Exception as e:  # noqa: BLE001
                    if not self._stop.is_set():
                        self.stopped_because = f"{name} stopped answering ({_why(e)})"
                        self.aborted.set()
                        self._stop.set()
                    return
                self.requests[name] = self.requests.get(name, 0) + 1

        await asyncio.gather(*(member(n, c) for n, c in calls.items()))

    def summary(self) -> dict:
        secs = getattr(self, "_elapsed", time.monotonic() - self._t0)
        return {"cpu_processes": self.cpu, "cores": os.cpu_count(),
                "perception": {"requests": dict(self.requests),
                               "per_s": round(sum(self.requests.values()) / secs, 2) if secs else 0.0,
                               "in_flight_per_model": 1, "not_answering": dict(self.not_answering),
                               "stopped_because": self.stopped_because},
                "loadavg_1m_before": round(self._loadavg_before, 2) if self._loadavg_before is not None else None,
                "loadavg_1m": round(self._loadavg[0], 2) if self._loadavg else None, "seconds": round(secs, 1)}
