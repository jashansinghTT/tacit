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
