# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""What `tt robotics bench --load` runs next to the policy: the perception models answering requests and the host
CPU busy, as on a robot that perceives while it acts (DEVSTACK-684).

    with Load(cpu=16) as load:          # cpu: busy processes (default: one per core)
        ...measure...
    load.summary()                      # what ran: processes, perception requests and errors, load average

The perception requests are the reference app's own (RF-DETR objects, Gaze-LLE gaze, VGGT geometry on the vision
co-host), sent back to back from two streams on a synthetic 640x480 frame. Models that do not answer are left out
and named in the summary, so a box without the perception stack still gets the CPU load and says what it lacked.
"""
from __future__ import annotations

import asyncio
import base64
import io
import multiprocessing as mp
import os
import threading
import time


def _spin(stop) -> None:                          # a busy core until `stop` is set (spawned process)
    n = 0
    while not stop.is_set():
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


def perception_calls(frame: str) -> dict:
    """name -> async callable making one request of the reference app's perception pipeline."""
    from ...models import vision

    return {
        "rfdetr": lambda: vision.rfdetr(frame, 1.0),
        "gaze": lambda: vision.gaze(frame, 1.0, [[260.0, 100.0, 380.0, 240.0]]),
        "vggt": lambda: vision.vggt([frame, frame], outputs=("depth",)),
    }


class Load:
    def __init__(self, cpu: int | None = None, perception: bool = True, streams: int = 2):
        self.cpu = (os.cpu_count() or 1) if cpu is None else cpu
        self.perception = perception
        self.streams = streams
        self.requests: dict[str, int] = {}
        self.errors: dict[str, str] = {}
        self._stop = threading.Event()
        self._procs: list = []
        self._threads: list[threading.Thread] = []
        self._loadavg: list[float] = []
        self._t0 = 0.0

    def __enter__(self) -> "Load":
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
            ready.wait(timeout=120)
        time.sleep(1.0)                           # let the load settle before the first timed query
        return self

    def __exit__(self, *exc) -> None:
        self._loadavg = list(os.getloadavg())
        self._stop.set()
        self._mp_stop.set()
        for t in self._threads:
            t.join(timeout=30)
        for p in self._procs:
            p.join(timeout=5)
            if p.is_alive():
                p.terminate()
        self._elapsed = time.monotonic() - self._t0

    async def _perceive(self, ready: threading.Event) -> None:
        """Probe each perception call once (those that fail are named and left out), then run `streams` loops
        over the answering ones until stopped."""
        calls = {}
        try:
            for name, call in perception_calls(_frame()).items():
                try:
                    await call()
                    calls[name] = call
                except Exception as e:  # noqa: BLE001 - any failure means: not part of this load
                    self.errors[name] = f"{type(e).__name__}: {e}"[:200]
        finally:
            ready.set()

        async def stream():
            while calls and not self._stop.is_set():
                for name, call in calls.items():
                    if self._stop.is_set():
                        break
                    try:
                        await call()
                        self.requests[name] = self.requests.get(name, 0) + 1
                    except Exception as e:  # noqa: BLE001
                        self.errors[name] = f"{type(e).__name__}: {e}"[:200]

        await asyncio.gather(*(stream() for _ in range(self.streams)))

    def summary(self) -> dict:
        secs = getattr(self, "_elapsed", time.monotonic() - self._t0)
        return {"cpu_processes": self.cpu, "cores": os.cpu_count(),
                "perception": {"requests": dict(self.requests),
                               "per_s": round(sum(self.requests.values()) / secs, 2) if secs else 0.0,
                               "not_answering": dict(self.errors)},
                "loadavg_1m": round(self._loadavg[0], 2) if self._loadavg else None, "seconds": round(secs, 1)}
