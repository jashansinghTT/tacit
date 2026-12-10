# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The Run stage (v3 D3, CONTRACT 1): `list` (DEVSTACK-675), `serve` (676) and `logs`.

`list` reads tt's catalog (`robotics.catalog`); the table goes to stdout, notes about the catalog to stderr, and
with `--json` stdout holds only the listing. `serve` runs `tt serve` with the same flags in this terminal (tt's
checklist, confirmation and ready card), then names the next steps; with `--json` it prints one result built from
tt's. `logs JOB` prints a job's log: every job, the reference app's and the ones the web UI runs for robotics
commands.
"""
from __future__ import annotations

import json
import re
import shlex
import signal
import subprocess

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


def _tt_failure(out: str, code: int, argv: list[str]) -> Failure:
    """tt's `--json` error (`{"error": {what, why, next_step}}`) as a failure card."""
    try:
        e = json.loads(out).get("error") or {}
    except (ValueError, AttributeError):
        e = {}
    return Failure(e.get("what") or f"tt serve exited {code}", detail=e.get("why") or "",
                   actions=[e["next_step"]] if e.get("next_step") else [f"Run it yourself: {shlex.join(['tt', *argv[1:]])}"],
                   code=code)


def next_steps(ctx: typer.Context, model: str) -> list[str]:
    """What to do with a model that serves: look at it, read its log, stop it, and for a robot policy the Integrate
    verbs, naming only commands this install has."""
    from ..robotics import serving
    have = set(ctx.find_root().command.commands)
    p = prog()
    steps = [f"See what runs: {p} status" if "status" in have else "See what runs: tt model ps",
             f"Its log: {p} logs {model} --follow" if "status" in have else f"Its log: tt model logs {model} --follow"]
    if serving.role_of(model) == "policy":
        steps += [line for verb, line in (("spec", f"What it takes and returns: {p} spec {model}"),
                                          ("check", f"Send it its demo request: {p} check {model}"),
                                          ("bench", f"Measure it: {p} bench {model}")) if verb in have]
    steps.append(f"Stop it: {p} stop {model}" if "stop" in have else f"Stop it: tt model stop {model}")
    return steps


def serve_model(ctx: typer.Context, argv: list[str], model: str, *, json_out: bool, dry_run: bool) -> int:
    """Run `tt serve` (argv) and return its exit code. In this terminal tt shows everything and may ask; with
    `--json`, tt's result (or error) becomes this command's one JSON document."""
    ui = Ui()
    shown = shlex.join(["tt", *argv[1:]])
    if not json_out:
        from ..robotics import serving
        before = serving.running_container(model)
        ui.note(f"Running: {shown}")
        old = signal.signal(signal.SIGINT, signal.SIG_IGN)   # Ctrl-C is tt's to handle (it stops watching, not the model)
        try:
            code = subprocess.run(argv, check=False).returncode
        finally:
            signal.signal(signal.SIGINT, old)
        after = serving.running_container(model) if code == 0 and not dry_run and "--print" not in argv else None
        # tt exits 0 also when the user declines; next steps only for a model this run started
        if after is not None and (before is None or after.started_at != before.started_at):
            for line in next_steps(ctx, model):
                ui.say(f"→ {line}")
        return code
    proc = subprocess.run(argv, stdout=subprocess.PIPE, text=True, check=False)
    if proc.returncode != 0:
        f = _tt_failure(proc.stdout, proc.returncode, argv)
        emit_json({"ok": False, "error": f.to_dict()})
        return proc.returncode
    try:
        payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
    except ValueError:
        payload = {"output": proc.stdout}
    if dry_run or "--print" in argv:
        emit_json({"ok": True, "model": model, "dry_run": True, "command": shown, "plan": payload})
        return 0
    from ..robotics import serving
    c = serving.running_container(model, payload.get("container"))
    name = (c.labels.get("org.tenstorrent.tt-model") if c else None) or model
    emit_json({"ok": True, "name": name, "model": model, "chips": c.chips if c else None,
               "endpoint": payload.get("endpoint"), "container": c.name if c else payload.get("container"),
               "ready": bool(payload.get("endpoint")), "command": shown, "tt": payload})
    return 0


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

    @app.command("serve", rich_help_panel=PANEL,
                 context_settings={"allow_extra_args": True, "ignore_unknown_options": True})
    def serve_(
        ctx: typer.Context,
        model: str = typer.Argument(..., metavar="MODEL",
                                    help="A model from `list` (a bundle id such as changh95/GR00T-N1.6-3B-p150), a tt catalog "
                                         "name, or a local package's tt_kernel_manifest.json."),
        device_id: int = typer.Option(None, "--device-id", help="The chip to serve it on (tt-model's --device-id)."),
        port: int = typer.Option(None, "--port", help="Host port for its API (default: the server's own)."),
        profile: str = typer.Option(None, "--profile", help="A bundle profile other than its default."),
        yes: bool = typer.Option(False, "--yes", "-y", help="Serve an unverified bundle without asking (tt asks otherwise)."),
        dry_run: bool = typer.Option(False, "--dry-run", help="Show tt's plan and the command, run nothing."),
        detach: bool = typer.Option(False, "--detach", help="Return once the container is up, without following the boot."),
        offline: bool = typer.Option(False, "--offline", help="Use only what is cached here; never download."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Serve a model on this box's chips: `tt serve MODEL` with the same flags.

        tt shows the boot checklist, asks before an unverified bundle (--yes skips it) and draws the ready card; then
        come the next steps (for a robot policy: spec, check, bench). Any other `tt serve` or tt-model flag after
        MODEL is passed on as typed."""
        from ..robotics import serving
        argv = serving.serve_argv(model, device_id=device_id, port=port, profile=profile, yes=yes, dry_run=dry_run,
                                  detach=detach, offline=offline, json=json_out, extra=ctx.args)
        raise typer.Exit(serve_model(ctx, argv, model, json_out=json_out, dry_run=dry_run))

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
