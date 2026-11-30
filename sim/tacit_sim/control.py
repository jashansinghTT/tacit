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
