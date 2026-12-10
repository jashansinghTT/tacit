# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The Run stage (v3 D3, CONTRACT 1): `list` (DEVSTACK-675) and `logs`.

`list` reads tt's catalog (`robotics.catalog`); the table goes to stdout, notes about the catalog to stderr, and
with `--json` stdout holds only the listing. `logs JOB` prints a job's log: every job, the reference app's and the
ones the web UI runs for robotics commands.
"""
from __future__ import annotations

import re

import typer

from .common import emit_json, prog
from .ui import Failure, Ui, elapsed

PANEL = "Run"
JOB_ID = re.compile(r"^job_[0-9a-z]+$")


def print_listing(listing, show_runs_here: bool) -> None:
    """The rows as a fixed-width table on stdout; verified and unverified bundles look different."""
    from rich.console import Console
    from rich.text import Text
    con = Console(highlight=False, soft_wrap=True)
    head = ["MODEL", "NAME", "ROLE", "HARDWARE", "CACHED", "VERIFIED"] + (["RUNS HERE"] if show_runs_here else [])
    rows = []
    for m in listing.models:
        cells = [(m.id, ""), (m.name, ""), (m.role, "cyan" if m.role == "policy" else ""), (",".join(m.hardware) or "-", ""),
                 ("yes" if m.cached else "no", "" if m.cached else "dim"),
                 ("✓ verified" if m.verified else "unverified", "green" if m.verified else "yellow")]
        if show_runs_here:
            cells.append(({True: "yes", False: "no", None: "?"}[m.runs_here], ""))
        rows.append(cells)
    widths = [max([len(h)] + [len(r[i][0]) for r in rows]) for i, h in enumerate(head)]
    con.print(Text("  ".join(h.ljust(w) for h, w in zip(head, widths)).rstrip(), style="bold"))
    for r in rows:
        line = Text()
        for i, ((text, style), w) in enumerate(zip(r, widths)):
            line.append(text.ljust(w) if i < len(r) - 1 else text, style=style)
            if i < len(r) - 1:
                line.append("  ")
        con.print(line)


def register(app: typer.Typer) -> None:
    @app.command("list", rich_help_panel=PANEL)
    def list_(
        all_: bool = typer.Option(False, "--all", help="Every robotics model on every device, not just this box's."),
        cached: bool = typer.Option(False, "--cached", help="Only models whose weights are on this box."),
        refresh: bool = typer.Option(False, "--refresh", help="Read tt's catalog again now (a copy is kept for 10 minutes)."),
        json_out: bool = typer.Option(False, "--json", help="Print the list as JSON on stdout."),
    ) -> None:
        """Robotics models you can serve on this box, from tt's catalog.

        Robot policies are the catalog's bundles whose Hub pipeline_tag is robotics; the perception models the
        reference app uses (HaMeR, Gaze-LLE, RF-DETR, VGGT, Whisper) are listed with role perception. Verified
        bundles are marked; an unverified one asks for confirmation before it serves."""
        from ..robotics import catalog
        ui = Ui()
        try:
            with ui.step("tt's model catalog") as st:
                listing = catalog.list_models(all=all_, cached=cached, refresh=refresh)
                st.detail = f"{len(listing.models)} robotics models" + (f" for {listing.device}" if listing.device else "")
        except catalog.CatalogError as e:
            f = Failure("Cannot read tt's model catalog", detail=str(e), evidence=e.evidence,
                        consequence="Nothing was listed.",
                        actions=[f"Run it yourself: {' '.join(['tt', *e.argv[1:]])}", "Check tt runs: tt --version"])
            ui.card(f)
            if json_out:
                emit_json({"ok": False, "error": f.to_dict()})
            raise typer.Exit(1) from None
        catalog_info = listing.to_dict()["catalog"]
        read = "just now" if catalog_info["age_s"] < 1 else f"{elapsed(catalog_info['age_s'])} ago"
        if listing.stale:
            ui.say(f"tt's catalog could not be read now ({listing.error}); these rows are from {read}.", "warning")
        if json_out:
            emit_json(listing.to_dict())
            return
        if not listing.models:
            ui.say("No robotics models in tt's catalog" + (f" for {listing.device}" if listing.device else "")
                   + (" with cached weights." if cached else "."))
            if not all_:
                ui.say(f"→ Every device: {prog()} list --all")
            return
        print_listing(listing, show_runs_here=all_)
        if listing.by_id:
            ui.note("This tt reports no pipeline_tag: robot policies are matched by the ids TT-Robotics knows (update tt).")
        if any(not m.verified for m in listing.models):
            ui.note("An unverified bundle asks for confirmation before it serves (--yes skips it).")
        ui.note(f"From {catalog_info['command']}, read {read} (--refresh reads it again).")
        ui.say(f"→ Serve one: {prog()} serve MODEL")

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
