# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Cancellation for long sim work (datasets, training, evaluation).

Long functions take `stop`, a callable that returns True when the caller wants them to end (the
backend passes one that reads its job's cancel flag). They check it between episodes or steps and
raise `Cancelled`, after shutting down their worker processes.
"""

from __future__ import annotations


class Cancelled(RuntimeError):
    """The caller asked the work to stop."""


def check(stop) -> None:
    if stop is not None and stop():
        raise Cancelled("cancelled")


class Unsupported(RuntimeError):
    """Asked for something this box cannot do (yet). `next_step` says what to do instead.

    The CLI maps it to exit code 7 (tt-cli's UNSUPPORTED) and prints the next step.
    """

    def __init__(self, message: str, next_step: str):
        super().__init__(message)
        self.next_step = next_step


def run_pool(fn, jobs: list, workers: int, stop=None, on_result=None, initializer=None, initargs=()) -> list:
    """Run `fn(job)` for every job in `workers` spawned processes; results in job order.

    `on_result(done, total, result)` is called as results arrive (completion order). `stop()` is
    polled twice a second; when it returns True, queued jobs are cancelled and `Cancelled` is raised.
    Spawn, not fork: the caller may be a threaded server.
    """
    import multiprocessing as mp
    from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait

    total = len(jobs)
    out: list = [None] * total
    if total == 0:
        return out
    pool = ProcessPoolExecutor(max_workers=max(1, min(workers, total)), mp_context=mp.get_context("spawn"),
                               initializer=initializer, initargs=initargs)
    done_n = 0
    try:
        pending = {pool.submit(fn, j): i for i, j in enumerate(jobs)}
        while pending:
            done, _ = wait(pending, timeout=0.5, return_when=FIRST_COMPLETED)
            for fut in done:
                i = pending.pop(fut)
                out[i] = fut.result()
                done_n += 1
                if on_result:
                    on_result(done_n, total, out[i])
            if stop is not None and stop():
                for f in pending:
                    f.cancel()
                raise Cancelled("cancelled")
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
    return out
