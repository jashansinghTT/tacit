"""One CPU-heavy robot job at a time.

Dataset builds, training, evaluations and GR00T runs all compete for the same 8 cores as the live
models (and GR00T's latency triples when the host is busy), so they run one after another in
submission order. A waiting job shows `status: queued` and says what it waits for.
"""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

_locks: dict[int, asyncio.Lock] = {}
_holder: dict[int, str] = {}


def _lock() -> tuple[int, asyncio.Lock]:
    key = id(asyncio.get_running_loop())
    return key, _locks.setdefault(key, asyncio.Lock())


def holder() -> str | None:
    """The job id that holds the CPU slot on this loop, if any."""
    try:
        key = id(asyncio.get_running_loop())
    except RuntimeError:
        return None
    return _holder.get(key)


@asynccontextmanager
async def cpu_slot(job):
    """Wait for the CPU slot (FIFO), then hold it for the body."""
    key, lock = _lock()
    if lock.locked():
        job.status = "queued"
        s = job._stage(job.stage) if job.stage else None
        if s is not None:
            s["detail"] = f"waiting for {_holder.get(key) or 'another robot job'} to finish (one CPU job at a time)"
        job.emit()
    async with lock:
        _holder[key] = job.id
        if job.status == "queued":
            job.status = "running"
            job.emit()
        try:
            yield
        finally:
            _holder.pop(key, None)
