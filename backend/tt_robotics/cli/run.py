# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The Run stage (v3 D3, CONTRACT 1): `logs`.

`logs JOB` prints a job's log: every job, the reference app's and the ones the web UI runs for robotics commands.
"""
from __future__ import annotations

import re

import typer

from .common import prog
from .ui import Failure, Ui

PANEL = "Run"
JOB_ID = re.compile(r"^job_[0-9a-z]+$")


def register(app: typer.Typer) -> None:
    @app.command("logs", rich_help_panel=PANEL)
    def logs_(
        job: str = typer.Argument(..., metavar="JOB", help="A job id (job_…), as `demo jobs` and the web UI show it."),
        follow_: bool = typer.Option(False, "--follow", "-f", help="Keep printing until the job ends."),
        after: int = typer.Option(0, "--after", help="Only lines after this line number."),
        json_out: bool = typer.Option(False, "--json", help="Print the lines as JSON on stdout."),
    ) -> None:
        """A job's log on stdout (`> job.log` keeps it): its stages, progress and what the models said."""
        from . import verbs
        if not JOB_ID.match(job):
            Ui().card(Failure(f"{job} is not a job id", detail="Job ids look like job_1a2b3c4d.",
                              actions=[f"List the jobs: {prog()} demo jobs", f"A served model's log: tt model logs {job}"], code=2))
            raise typer.Exit(2)
        verbs.job_log(job, follow_=follow_, after=after, json_out=json_out)
