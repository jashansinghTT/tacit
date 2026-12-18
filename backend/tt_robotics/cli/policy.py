# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The Integrate stage: `spec`, `check`, `bench` (DEVSTACK-682, 683, 684).

Each reads only the policy-server contract (`docs/POLICY-SERVER.md`), so every policy on it works the same way and
no model has code of its own here. MODEL is a URL, or a name `tt robotics status` shows; with none, the one robotics
policy that runs. Results go to stdout (`--json`: one JSON document); progress and failure cards to stderr.
"""
from __future__ import annotations

import json
import re
import shlex
import sys
from pathlib import Path
from typing import NoReturn

import click
import typer

from .common import doc_url, emit_json
from .ui import Failure, Ui, fill, tilde

PANEL = "Integrate"
MODEL_HELP = "A policy: its URL (http://127.0.0.1:21030) or a name from `tt robotics status`. Default: the one that runs."


def serve_hint() -> str:
    """The serve a "no policy" card suggests: a policy that becomes ready on this box (tacit#6: it named GR00T N1.6,
    which never finishes loading on a QuietBox 2)."""
    from ..robotics import catalog
    return f"tt robotics serve {catalog.example_policy()}"


def command_for(verb: str, url: str) -> str:
    """The `tt robotics VERB …` that reaches the same policy again: `--recorded DIR` for a recording (whose url
    is `recorded:DIR`), the URL otherwise."""
    if url.startswith("recorded:"):
        return f"tt robotics {verb} --recorded {shlex.quote(url.removeprefix('recorded:'))}"
    return f"tt robotics {verb} {shlex.quote(url)}"


def _fail(f: Failure, json_out: bool) -> NoReturn:
    Ui().card(f)
    if json_out:
        emit_json({"ok": False, "error": f.to_dict()})
    raise typer.Exit(f.code)


def resolve_url(model: str | None) -> str:
    """MODEL -> the policy's base URL, or a Failure card (exit 1 none running, 2 ambiguous or not resolvable). With
    several running and a terminal, asks which one."""
    from ..robotics.policy.client import Ambiguous, NoPolicy, NoTarget, target

    try:
        return target(model)
    except NoTarget:
        if model is None:
            raise Failure("No policy given", detail="Name the policy server to talk to by its URL.",
                          actions=["tt robotics spec http://127.0.0.1:PORT", f"Or serve one: {serve_hint()}"]) from None
        raise Failure(f"Cannot look up {model!r} here", detail="This build resolves policies by URL only.",
                      actions=["Pass its URL: http://127.0.0.1:PORT"], code=2) from None
    except NoPolicy as e:
        raise Failure("No robotics policy is running" if model is None else f"No policy {model!r} is running",
                      detail=str(e).capitalize() + ".", actions=[serve_hint(), "tt robotics status"]) from None
    except Ambiguous as e:
        if sys.stdin.isatty() and sys.stderr.isatty():
            choice = typer.prompt("Several policies run (" + ", ".join(e.names) + "); which one",
                                  type=click.Choice(e.names), err=True)
            return target(choice)
        raise Failure("Several policies run: name one", detail=", ".join(e.names),
                      actions=[f"tt robotics spec {e.names[0]}", "tt robotics status"], code=2) from None


def still_starting(name: str | None, called: str, detail: str, evidence: str | None = None) -> Failure:
    """The card for a policy that is not ready yet (Nate's QB2 test, finding 6): "NAME is still starting", and when to
    try again. `name` is what `tt robotics status` calls it (then its log is named too), else `called`."""
    actions = ["Try again when tt robotics status shows it ready: tt robotics status"]
    if name:
        actions.append(f"Follow its boot: tt robotics logs {name} --follow")
    return Failure(f"{name or called} is still starting", detail=detail, evidence=evidence, actions=actions)


def unreachable(url: str, e: Exception) -> Failure:
    """No answer at `url`: "NAME is still starting" when status says so, else "No policy answers"."""
    from ..robotics.policy.client import starting

    name = starting(url)
    if name:
        return still_starting(name, name, f"Its server does not answer at {url} yet.", str(e))
    return Failure(f"No policy answers at {url}", evidence=str(e), actions=["tt robotics status", serve_hint()])


def not_ready(model: str | None, client, url: str, e: Exception | str) -> Failure:
    """`still_starting` for a server that answers but says it is not ready (status `starting`, or HTTP 503)."""
    from ..robotics.policy.client import name_at

    return still_starting(name_at(url), who(model, client, url),
                          f"It answers at {url} but has not loaded its model yet.", str(e))


CONTRACT_DOC = "docs/POLICY-SERVER.md"
_WHERE = {"info": "/info", "demo": "/demo", "predict-request": "/predict", "predict-response": "/predict answer"}


def _problem(e) -> str:
    """One contract problem as a line: a FieldError, or its dict (CheckResult.errors)."""
    d = e if isinstance(e, dict) else e.to_dict()
    return f"{d['field']}: {d['problem']}" + "".join(f"; {k} {d[k]}" for k in ("expected", "got") if d.get(k) is not None)


def off_contract(who: str, url: str, problems: list, where: list[str]) -> Failure:
    """One card for a server that does not follow the policy-server contract (Nate's QB2 test, finding 4: RLDX-1-PT
    passed `spec`, then `check` listed fields and `bench` crashed): which of its answers break it, what that means
    for spec, check and bench, and where to go next."""
    from ..robotics.policy.client import bundle_at

    if "/info" in where:
        consequence = "spec, check and bench read a policy only through the contract, so they cannot read this one."
    elif "/demo" in where or "/predict" in where:
        consequence = ("Its /info does, so spec reads it; check and bench send the contract's requests, which this "
                       "server does not take, so they cannot test it.")
    else:   # only its answer: it took the contract's request
        consequence = ("Its /info does and it takes the contract's request, so spec reads it and bench times it; its "
                       "answer is not in the contract's shape, so check cannot judge its actions and a client written "
                       "for the contract cannot read them.")
    actions = [f"What a policy server must answer: {doc_url(CONTRACT_DOC)}"]
    bundle = None if url.startswith("recorded:") else bundle_at(url)
    if bundle and re.fullmatch(r"[\w.-]+/[\w.-]+", bundle):
        actions.append(f"Its own request format, on its model card: https://huggingface.co/{bundle}")
    actions.append("Which bundles follow it: tt robotics list (column CONTRACT)")
    lines = list(dict.fromkeys(_problem(e) for e in problems))
    return Failure(f"{who} does not follow the policy-server contract",
                   detail="\n".join(lines[:4] + ([f"… and {len(lines) - 4} more"] if len(lines) > 4 else [])),
                   consequence=consequence, actions=actions)


def who(model: str | None, client, url: str) -> str:
    """What to call a policy in a message: the name it was asked for by, else the name its /info gives (`client`: a
    connected client, a name, or None), else its URL."""
    if model and not model.startswith(("http://", "https://")):
        return model
    name = client
    if client is not None and not isinstance(client, str):
        raw = getattr(client, "_raw_info", None)
        name = raw.get("name") if isinstance(raw, dict) else None
    return name if isinstance(name, str) and name else url


def contract_failure(who: str, url: str, e) -> Failure:
    """`off_contract` for a ContractError, its fields named by the document they are in (`demo.request.images`)."""
    where = _WHERE.get(e.kind, f"/{e.kind}")
    prefix = "" if e.kind.startswith("predict") else f"{e.kind}."
    return off_contract(who, url, [{**x.to_dict(), "field": prefix + x.field} for x in e.errors], [where])


def _connect(model: str | None, recorded: Path | None = None, record: Path | None = None):
    from ..robotics.policy import client as pc
    from ..robotics.policy.contract import ContractError

    target = str(recorded) if recorded else resolve_url(model)
    try:
        return pc.connect(recorded=recorded) if recorded else pc.connect(target, record=record)
    except pc.Unreachable as e:
        raise unreachable(target, e) from None
    except pc.Starting as e:
        raise not_ready(model, None, target, e) from None
    except pc.HttpError as e:    # a failing server, not one of another shape
        name = pc.name_at(target)
        raise Failure(f"{who(model, None, target)} answered {e.path} with HTTP {e.status}", evidence=str(e),
                      actions=[f"Read its log: tt robotics logs {name}" if name else "tt robotics status"]) from None
    except FileNotFoundError as e:
        raise Failure(f"Not a recording: {target}", evidence=str(e), code=2) from None
    except ContractError as e:
        raise contract_failure(who(model, None, target), target, e) from None


# ------------------------------------------------------------------------------------------------ spec

def _print_spec(s) -> None:
    from rich.console import Console
    from rich.text import Text

    con = Console(highlight=False, soft_wrap=True)
    head = Text(s.name or s.model, style="bold")
    head.append(f"  {s.url}", style="dim")
    if s.contract != "full":
        head.append(f"  (contract: {s.contract})", style="yellow")
    con.print(head)
    if s.name and s.name != s.model:
        con.print(Text(fill(s.model, con.width, "  "), style="dim"))
    if s.embodiment:
        con.print(Text(f"  embodiment {s.embodiment}", style="dim"))

    def section(title: str) -> None:
        con.print(Text(f"\n{title}", style="bold"))

    section(f"Cameras ({len(s.cameras)})" if s.cameras else "Cameras: none (state only)")
    w = max((len(c.name) for c in s.cameras), default=0)
    for c in s.cameras:
        if c.frames == 1:
            frames = "1 frame"
        else:
            offs = ", ".join(f"t{d:+d}" if d else "t" for d in (c.offsets_steps or []))
            frames = f"{c.frames} frames" + (f" [{offs}] steps" if offs else "") + (
                f", {c.spacing_s:g} s apart" if c.spacing_s else "")
        size = c.size + (f"; validated at {c.canonical_wh[0]}x{c.canonical_wh[1]}" if c.canonical_wh else "")
        con.print(Text(f"  {c.name:<{w}}  {frames} · {size}"))

    def groups(gs, extra=None) -> None:
        gw = max((len(g.name) for g in gs), default=0)
        for g in gs:
            head = f"  {g.name:<{gw}}  {g.width:>3}"
            line = Text(head)
            tail = "  ".join(x for x in (extra(g) if extra else "", g.units) if x)
            if tail:     # its later lines hang under the first word of the units
                line.append(fill(tail, con.width, " " * (len(head) + 2))[len(head):], style="dim")
            con.print(line)

    section(f"State ({sum(g.width for g in s.state)} values)")
    groups(s.state, lambda g: f"x {g.steps} steps" if g.steps and g.steps > 1 else "")
    ins = s.instruction
    limit = [f"{ins['max_chars']} characters" if ins.get("max_chars") is not None else None,
             f"{ins['token_budget']} tokens" if ins.get("token_budget") is not None else None]
    section("Instruction")
    con.print(Text("  " + ("up to " + " and ".join(x for x in limit if x) if any(limit) else "free text")))
    chunk = f"{s.horizon} per chunk" + (f", {s.chunk_s:.2f} s at {s.fps:g} Hz" if s.chunk_s else "")
    section(f"Actions ({chunk})")
    groups(s.actions)
    if s.notes:
        section("Notes")
        for n in s.notes:
            con.print(Text(fill(n, con.width, "  · "), style="dim"))
    con.print(Text(f"\n→ {command_for('check', s.url)}", style="cyan"))


# ------------------------------------------------------------------------------------------------ check

def _print_check(r) -> None:
    from rich.console import Console
    from rich.text import Text

    con = Console(highlight=False, soft_wrap=True)
    mark = Text("✓ " if r.ok else "✗ ", style="green" if r.ok else "bold red")
    mark.append(f"{r.model or r.url}", style="bold")
    mark.append(f"  {r.url}", style="dim")
    if r.contract != "full":
        mark.append(f"  (contract: {r.contract})", style="yellow")
    con.print(mark)
    req = "the server's demo request" if r.request == "demo" else "your observation"
    con.print(Text(f"  request   {req}" + ("" if r.sent else " (not sent)")))
    if r.actions:
        shapes = ", ".join(f"{g} {h}x{w}" for g, (h, w) in r.actions.items())
        con.print(Text(f"  actions   {shapes}" + ("" if r.shape_ok else "  (wrong shape)")))
    if r.finite is not None:
        con.print(Text(f"  finite    {'yes' if r.finite else 'no'}"))
    if r.matches_expected is not None:
        con.print(Text(f"  expected  {'matches' if r.matches_expected else 'differs'}: PCC {r.pcc} (gate {r.pcc_min}), "
                       f"largest difference {r.max_abs_err:g}"))
    elif r.request == "demo" and r.sent:
        con.print(Text("  expected  none shipped by the server", style="dim"))
    t = r.timing_ms
    if any(v is not None for v in t.values()):
        parts = [f"{k} {v:g} ms" for k, v in (("client", t["client"]), ("server", t["server"]),
                                               ("device", t["device"])) if v is not None]
        con.print(Text("  timing    " + " · ".join(parts)))
    for e in r.errors:
        line = Text("  ✗ ", style="bold red")
        line.append(e["field"], style="bold")
        line.append(f"  {e['problem']}")
        tail = "".join(f"; {k} {e[k]}" for k in ("expected", "got") if e.get(k) is not None)
        if tail:
            line.append(tail, style="dim")
        con.print(line)
    for n in r.notes:
        con.print(Text(fill(n, con.width, "  · "), style="dim"))
    if r.curl:
        con.print(Text(f"  payload   {tilde(r.payload)}", style="dim"))


def _check_card(r) -> Failure:
    """A failed check as a failure card (what a job shows): each problem by field."""
    lines = [f"{e['field']}: {e['problem']}" + "".join(f"; {k} {e[k]}" for k in ("expected", "got")
                                                       if e.get(k) is not None) for e in r.errors]
    return Failure(f"Check failed: {len(r.errors)} problem(s) with {r.model or r.url}", detail="\n".join(lines[:12]),
                   consequence="The observation was not sent." if not r.sent else "",
                   actions=[command_for("spec", r.url)])


def _read_observation(path: Path | None) -> dict | None:
    if path is None:
        return None
    try:
        return json.loads(path.read_text())
    except ValueError as e:
        raise Failure(f"{path} is not JSON", evidence=str(e), code=2) from None


# ------------------------------------------------------------------------------------------------ bench

def _rate(x: float) -> str:
    return f"{x:.0f}" if x >= 100 else f"{x:.3g}"


def _print_bench(b) -> None:
    from rich.console import Console
    from rich.text import Text

    con = Console(highlight=False, soft_wrap=True)
    head = Text("✓ " if not b.errors else "! ", style="green" if not b.errors else "yellow")
    head.append(f"{b.model or b.url}", style="bold")
    head.append(f"  {b.url}", style="dim")
    if b.contract != "full":
        head.append(f"  (contract: {b.contract})", style="yellow")
    con.print(head)

    def block(r: dict, title: str) -> None:
        pace = f"at {r['rate_hz']:g} Hz" if r.get("rate_hz") else "back to back"
        rate = f" ({r['achieved_hz']:g}/s)" if r.get("achieved_hz") else ""
        cut = " (time limit reached)" if r.get("stopped_early") else ""
        con.print(Text(f"  {title}{r['n']} queries {pace}{rate}{cut}, {r['errors']} error(s)"))
        con.print(Text(f"  {'latency ms':<12}{'p50':>9}{'p95':>9}{'max':>9}", style="dim"))
        for k in ("client", "server", "device"):
            v = r["latency_ms"].get(k)
            if v:
                con.print(Text(f"  {k:<12}{v['p50']:>9.1f}{v['p95']:>9.1f}{v['max']:>9.1f}"))
            else:
                con.print(Text(f"  {k:<12}{'not reported':>27}", style="dim"))

    block(b.to_dict(), "quiet: " if b.loaded else "")
    if b.loaded:
        block(b.loaded, "under load: ")
        ld = b.loaded["load"]
        per = ", ".join(f"{k} {v}" for k, v in ld["perception"]["requests"].items()) or "none answered"
        con.print(Text(fill(f"{ld['cpu_processes']} busy processes on {ld['cores']} cores (1-min load average "
                            f"{ld['loadavg_1m_before']} before, {ld['loadavg_1m']} at the end); perception requests: "
                            f"{per}", con.width, f"  {'load':<12}"), style="dim"))
        for name, why in ld["perception"]["not_answering"].items():
            con.print(Text(fill(f"{name} left out, not answering before the run: {why}", con.width, " " * 14), style="dim"))
        if ld["perception"]["stopped_because"]:
            con.print(Text(fill(f"stopped early: {ld['perception']['stopped_because']}", con.width, " " * 14),
                           style="yellow"))
    for label, c in [("control", b.control)] + ([("under load", b.loaded["control"])] if b.loaded else []):
        if not c:
            continue
        con.print(Text(fill(f"{_rate(c['requery_hz'])} fresh chunks/s of {c['horizon']} actions; executing "
                            f"{c['execute']} per chunk keeps up with {_rate(c['supported_control_hz'])} actions/s "
                            "(pipelined)", con.width, f"  {label:<12}")))
        if c.get("at_hz"):
            a = c["at_hz"]
            con.print(Text(fill(f"at {a['control_hz']:g} Hz: {a['stale_actions']} stale action(s) per chunk pipelined; "
                                f"{a['blocking_hz']:g} Hz average if blocking", con.width, " " * 14)))
    for n in b.notes:
        con.print(Text(fill(n, con.width, "  · "), style="dim"))


def register(app: typer.Typer) -> None:
    @app.command(rich_help_panel=PANEL, epilog=f"The policy-server contract: {doc_url(CONTRACT_DOC)}")
    def spec(
        model: str = typer.Argument(None, help=MODEL_HELP, show_default=False),
        recorded: Path = typer.Option(None, "--recorded", exists=True, file_okay=False,
                                      help="Read a recording's info.json (check --record) instead of a server."),
        json_out: bool = typer.Option(False, "--json", help="Print the spec as JSON on stdout."),
    ) -> None:
        """What a served policy expects and returns: cameras, frames, sizes, state, instruction, actions, horizon.

        Read from the policy's own /info (the policy-server contract), never from per-model code."""
        from ..robotics.policy.contract import ContractError
        from ..robotics.policy.spec import describe

        if recorded and model:
            _fail(Failure("--recorded reads files, not a server", detail="Drop MODEL.", code=2), json_out)
        try:
            c = _connect(model, recorded)
            try:
                info = c.info()
            except ContractError as e:
                raise contract_failure(who(model, c, c.url), c.url, e) from None
            if info.status == "starting":
                raise not_ready(model, c, c.url, "its /info says status starting")
            s = describe(info, url=c.url, contract=c.contract)
        except Failure as f:
            _fail(f, json_out)
        if json_out:
            emit_json(s.to_dict())
        else:
            _print_spec(s)

    @app.command(rich_help_panel=PANEL)
    def check(
        model: str = typer.Argument(None, help=MODEL_HELP, show_default=False),
        observation: Path = typer.Option(None, "--observation", "-o", exists=True, dir_okay=False,
                                         help="Send this /predict body (JSON) instead of the server's demo request."),
        print_curl: bool = typer.Option(False, "--print", help="Print a curl command that sends the same request."),
        recorded: Path = typer.Option(None, "--recorded", exists=True, file_okay=False,
                                      help="Check recorded responses (health/info/demo/predict.json) instead of a server."),
        record: Path = typer.Option(None, "--record", file_okay=False,
                                    help="Save the server's responses to this directory (for --recorded)."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Send one observation and check the answer: action groups, widths, horizon, finite values, timing.

        Default: the server's /demo request, compared with its expected output when it ships one. A wrong
        observation fails naming the field (missing camera, wrong frame size, wrong state width). Exit 1 on failure."""
        from ..robotics.policy import check as chk

        if recorded and (model or record or print_curl):
            _fail(Failure("--recorded checks files, not a server", detail="Drop MODEL, --record and --print.",
                          code=2), json_out)
        try:
            c = _connect(model, recorded, record)
            r = chk.run(c, observation=_read_observation(observation))
        except Failure as f:
            _fail(f, json_out)
        if r.starting or r.off_contract:   # one card, not a list of fields
            f = (not_ready(model, c, r.url, "; ".join(_problem(e) for e in r.errors)) if r.starting else
                 off_contract(who(model, r.model, r.url), r.url, r.errors, r.off_contract))
            Ui().card(f)
            if json_out:
                emit_json({**r.to_dict(), "error": f.to_dict()})
            if print_curl and r.curl and r.sent:     # the request it took, to see its answer
                typer.echo(r.curl, err=json_out)
            raise typer.Exit(1)
        if json_out:
            emit_json(r.to_dict() if r.ok else {**r.to_dict(), "error": _check_card(r).to_dict()})
        else:
            _print_check(r)
        if print_curl and r.curl:
            typer.echo(r.curl, err=json_out)
            if r.payload_format == "server":
                typer.echo("(The payload is this server's own request format, through the adapter: --observation takes "
                           "the contract's format.)", err=True)
        if record:
            Ui().note(f"responses saved to {tilde(record)}")
        raise typer.Exit(0 if r.ok else 1)

    @app.command(rich_help_panel=PANEL)
    def bench(
        model: str = typer.Argument(None, help=MODEL_HELP, show_default=False),
        n: int = typer.Option(50, "-n", "--requests", min=1, help="Queries to time (after the warm-up)."),
        rate: float = typer.Option(None, "--rate", min=0.1, help="Queries per second (default: back to back)."),
        warmup: int = typer.Option(3, "--warmup", min=0, help="Untimed queries first."),
        execute: int = typer.Option(None, "--execute", min=1,
                                    help="Actions the robot executes per chunk (default: the whole horizon)."),
        control_hz: float = typer.Option(None, "--control-hz", min=0.1,
                                         help="The robot's control rate (default: the policy's fps from /info)."),
        observation: Path = typer.Option(None, "--observation", "-o", exists=True, dir_okay=False,
                                         help="Send this /predict body (JSON) instead of the server's demo request."),
        load: bool = typer.Option(False, "--load", help="Measure again while the perception models answer requests "
                                                        "and the host CPU is busy; show both side by side."),
        load_cpu: int = typer.Option(None, "--load-cpu", min=0,
                                     help="Busy processes under --load (default: half the cores)."),
        load_seconds: float = typer.Option(60.0, "--load-seconds", min=5,
                                           help="Longest the loaded measurement runs; it reports what completed."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Latency of a served policy (client round trip, server total, device time: p50, p95, max) and the
        control rate it sustains, from its horizon and the measured latency."""
        from ..robotics.policy import bench as bn
        from ..robotics.policy.contract import ContractError
        from ..robotics.policy.load import Load

        ui = Ui()
        try:
            c = _connect(model)
            pace = f"at {rate:g} Hz" if rate else "back to back"
            with ui.step(f"{n} queries {pace} to {c.url}" + (", then again under load" if load else "")):
                b = bn.run(c, n=n, rate_hz=rate, warmup=warmup, observation=_read_observation(observation),
                           execute=execute, control_hz=control_hz, load=Load(cpu=load_cpu, seconds=load_seconds) if load else None)
        except bn.BenchError as e:
            _fail(Failure("The bench could not run", detail=str(e), actions=[f"tt robotics check {model or ''}".strip()]),
                  json_out)
        except ContractError as e:
            _fail(contract_failure(who(model, c, c.url), c.url, e), json_out)
        except bn.Starting as e:
            _fail(not_ready(model, c, c.url, e), json_out)
        except bn.Unreachable as e:
            _fail(Failure("The policy stopped answering", evidence=str(e), actions=["tt robotics status"]), json_out)
        except Failure as f:
            _fail(f, json_out)
        if json_out:
            emit_json(b.to_dict())
        else:
            _print_bench(b)
