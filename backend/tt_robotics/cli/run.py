# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The Run stage (v3 D3, CONTRACT 1): `list` (DEVSTACK-675), `serve` (676), `status`, `stop` and `logs` (677).

`list` reads tt's catalog (`robotics.catalog`); the table goes to stdout, notes about the catalog to stderr, and
with `--json` stdout holds only the listing. `serve` runs `tt serve` with the same flags in this terminal (tt's
checklist, confirmation and ready card), then names the next steps; with `--json` it prints one result built from
tt's. `status` is every model this machine serves, one row per model (co-host members too) with its health
(`robotics.running`); `stop` and `logs` take a name from it and hand over to `tt model stop|logs`. `logs JOB` prints a
job's log instead: every job, the reference app's and the ones the web UI runs for robotics commands.
"""
from __future__ import annotations

import contextlib
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import threading

import typer

from .common import emit_json, prog
from .ui import Failure, Ui, elapsed

PANEL = "Run"
JOB_ID = re.compile(r"^job_[0-9a-z]+$")


CONTRACT_STYLE = {"yes": "green", "adapter": "yellow", "no": "red", "unknown": "dim", "-": "dim"}


def table_width() -> int | None:
    """How wide a table may be: the terminal's width when stdout is one (`COLUMNS` when set otherwise); None when the
    table goes to a file or a pipe, which gets every cell whole."""
    if sys.stdout.isatty():
        import shutil
        return shutil.get_terminal_size().columns
    cols = os.environ.get("COLUMNS", "")
    return int(cols) if cols.isdigit() else None


def fit(head: list[str], cells: list[list[str]], shrink: list[tuple[int, int]], width: int | None) -> list[int]:
    """Column widths for a fixed-width table (two spaces between columns): each column as wide as its widest cell, and
    when that is wider than `width`, the columns in `shrink` ((column, narrowest)) give up width in that order, so a
    row never wraps on the terminal mid-word (Nate's QB2 test, finding 20: `status` needed 113 columns)."""
    widths = [max([len(h)] + [len(c[i]) for c in cells]) for i, h in enumerate(head)]
    over = (sum(widths) + 2 * (len(widths) - 1) - width) if width else 0
    for i, least in shrink:
        if over <= 0:
            break
        give = min(over, widths[i] - max(len(head[i]), least))
        if give > 0:
            widths[i] -= give
            over -= give
    return widths


def cut(text: str, w: int) -> str:
    """`text` in at most `w` characters: a bundle id first without its owner (`gpt-oss-20b-blackhole-fast`), then
    anything cut with …."""
    if len(text) > w and "/" in text and " " not in text:
        text = text.split("/", 1)[1]
    return text if len(text) <= w else text[:max(w - 1, 0)] + "…"


def print_listing(listing, show_runs_here: bool) -> None:
    """The rows as a fixed-width table on stdout; verified and unverified bundles look different, and one that never
    becomes ready on this box says so (tacit#6)."""
    from rich.console import Console
    from rich.text import Text
    con = Console(highlight=False, soft_wrap=True)
    head = ["MODEL", "NAME", "ROLE", "HARDWARE", "CACHED", "VERIFIED", "CONTRACT"] + (["RUNS HERE"] if show_runs_here else [])
    rows = []
    for m in listing.models:
        cells = [(m.id, ""), (m.name, ""), (m.role, "cyan" if m.role == "policy" else ""), (",".join(m.hardware) or "-", ""),
                 ("yes" if m.cached else "no", "" if m.cached else "dim"),
                 ("! never ready" if m.known_issue else "✓ verified" if m.verified else "unverified",
                  "yellow" if m.known_issue or not m.verified else "green"),
                 (m.contract or "-", CONTRACT_STYLE.get(m.contract or "-", ""))]
        if show_runs_here:
            cells.append(({True: "yes", False: "no", None: "?"}[m.runs_here], ""))
        rows.append(cells)
    widths = fit(head, [[c[0] for c in r] for r in rows], [(1, 8), (3, 8)], table_width())   # MODEL is what serve takes
    con.print(Text("  ".join(h.ljust(w) for h, w in zip(head, widths)).rstrip(), style="bold"))
    for r in rows:
        line = Text()
        for i, ((text, style), w) in enumerate(zip(r, widths)):
            text = cut(text, w)
            line.append(text.ljust(w) if i < len(r) - 1 else text, style=style)
            if i < len(r) - 1:
                line.append("  ")
        con.print(line)


def _known_issues(models) -> dict[str, list[str]]:
    """{what happens: the names of the rows it happens to}, in list order."""
    out: dict[str, list[str]] = {}
    for m in models:
        if m.known_issue:
            out.setdefault(m.known_issue, []).append(m.name)
    return out


def _and(names: list[str]) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def _plural(why: str, n: int) -> str:
    """`stalls while loading and never reports ready` said of several: `stall … never report ready`."""
    if n == 1:
        return why
    return " ".join(w[:-1] if w in ("stalls", "reports", "fails", "hangs", "loads") else w for w in why.split())


def _tt_failure(out: str, code: int, argv: list[str], said: list[str] | None = None) -> Failure:
    """tt's error as a failure card: its `--json` error (`{"error": {what, why, next_step}}`) on stdout, else the
    error panel it drew on stderr (`said`: what, why, `→ next step`)."""
    try:
        e = json.loads(out).get("error") or {}
    except (ValueError, AttributeError):
        e = {}
    if not e and said:
        e = _tt_panel(said)
    return Failure(e.get("what") or f"tt serve exited {code}", detail=e.get("why") or "",
                   actions=[e["next_step"]] if e.get("next_step") else [f"Run it yourself: {shlex.join(['tt', *argv[1:]])}"],
                   code=code)


def _tt_panel(lines: list[str]) -> dict:
    """tt's error panel (`╭─ error [CODE] ─╮ │ what │ │ why │ │ → next step │ ╰─╯`, stderr, no colour) as
    {what, why, next_step}; {} when there is none."""
    start = next((i for i in range(len(lines) - 1, -1, -1) if "error [" in lines[i]), None)
    if start is None:
        return {}
    inner = []
    for ln in lines[start + 1:]:
        if ln.lstrip().startswith("╰"):
            break
        inner.append(ln.strip().strip("│").strip())
    inner = [x for x in inner if x]
    nxt = next((x[1:].strip() for x in inner if x.startswith("→")), None)
    rest = [x for x in inner[1:] if not x.startswith("→") and not x.startswith("Full output:")]
    return {"what": inner[0] if inner else None, "why": " ".join(rest), "next_step": nxt}


def _endpoint(container: str | None, payload_endpoint: str | None) -> str | None:
    """Where the served model answers, as `status` says it (`/v1` only for a server that speaks the OpenAI API);
    tt's own endpoint when status cannot tell."""
    if container:
        from ..robotics import running
        try:
            row = next((r for r in running.running(probe=False) if r.container == container), None)
        except (OSError, RuntimeError, ValueError):
            row = None
        if row is not None and row.endpoint:
            return row.endpoint
    return payload_endpoint


def _run_streaming(argv: list[str]) -> tuple[int, str, list[str]]:
    """Run tt with its progress (stderr) passed on line by line as it comes: a serve job's log follows the boot.
    Returns (exit code, stdout, the stderr lines)."""
    env = {**os.environ, "NO_COLOR": "1", "COLUMNS": os.environ.get("COLUMNS", "160")}
    proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, text=True,
                            env=env)
    said: list[str] = []
    out: list[str] = []
    reader = threading.Thread(target=lambda: out.append(proc.stdout.read()), daemon=True)
    reader.start()
    assert proc.stderr is not None
    for line in proc.stderr:
        line = line.rstrip("\n")
        said.append(line)
        if line.strip():
            print(line, file=sys.stderr, flush=True)
    code = proc.wait()
    reader.join()
    return code, "".join(out), said


def next_steps(ctx: typer.Context, model: str, name: str | None = None) -> list[str]:
    """What to do with a model that serves: look at it, read its log, stop it, and for a robot policy the Integrate
    verbs, naming only commands this install has. `name`: the name `status` gives it, if known (else the model)."""
    from ..robotics import serving
    have = set(ctx.find_root().command.commands)
    p = prog()
    model, bundle = name or model, model
    steps = [f"See what runs: {p} status" if "status" in have else "See what runs: tt model ps",
             f"Its log: {p} logs {model} --follow" if "status" in have else f"Its log: tt model logs {model} --follow"]
    if serving.role_of(bundle) == "policy":
        steps += [line for verb, line in (("spec", f"What it takes and returns: {p} spec {model}"),
                                          ("check", f"Send it its demo request: {p} check {model}"),
                                          ("bench", f"Measure it: {p} bench {model}")) if verb in have]
    steps.append(f"Stop it: {p} stop {model}" if "stop" in have else f"Stop it: tt model stop {model}")
    return steps


def report_already_serving(ctx: typer.Context, model: str, pf: dict, *, json_out: bool, dry_run: bool) -> int:
    """The bundle serves already (tt-cli#176): where, how it is now, what to do with it; nothing starts and the exit
    code is 0, as `tt serve` says of a model it already serves. The preflight said it before any chip was picked."""
    from ..robotics import running
    s = pf["serving"]
    try:
        rows = [r for r in running.running() if r.container == s["container"]]
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired):
        rows = []
    worst = next((r for r in rows if r.health != "ready"), rows[0] if rows else None)
    health = worst.health if worst else None
    if json_out:
        emit_json({"ok": True, "already_serving": True, "name": s["name"], "model": model, "chips": s["chips"],
                   "endpoint": s["endpoint"], "container": s["container"], "ready": health == "ready", "health": health,
                   "dry_run": dry_run, "command": None, "preflight": pf})
        return 0
    ui = Ui()
    ui.row("○", f"{pf['summary']}: {s['endpoint']}" + (f" ({health})" if health else ""), "muted")
    if worst is not None and health != "ready":
        ui.note(f"{worst.name}: {health}, {worst.why}")
    ui.note("Nothing was started" + (" (dry run)." if dry_run else ": it serves already."))
    for line in next_steps(ctx, model, s["name"]):
        ui.say(f"→ {line}")
    return 0


def _downloaded() -> None:
    """A serve may have downloaded the bundle and its weights: `list` reads CACHED from tt again (tacit#7)."""
    from ..robotics import catalog
    catalog.invalidate()


def preflight_failure(pf: dict) -> Failure:
    """The preflight's refusal as a failure card (the same words as its `error`)."""
    e = pf["error"]
    return Failure(e["cause"], detail=e["detail"], consequence=e["consequence"],
                   actions=[f"{a['label']}: {a['command']}" if a.get("command") else a["label"] for a in e["actions"]])


def serve_model(ctx: typer.Context, argv: list[str], model: str, *, json_out: bool, dry_run: bool,
                preflight: dict | None = None) -> int:
    """Run `tt serve` (argv) and return its exit code. In this terminal tt shows everything and may ask; with
    `--json`, tt's result (or error) becomes this command's one JSON document, with the `preflight` it passed."""
    def emit_json(doc: dict) -> None:
        from .common import emit_json as emit
        emit({**doc, "preflight": preflight} if preflight is not None else doc)
    ui = Ui()
    shown = shlex.join(["tt", *argv[1:]])
    if not json_out:
        from ..robotics import serving
        before = serving.running_container(model)
        ui.note(f"Running: {shown}")
        starts = not dry_run and "--print" not in argv
        old = signal.signal(signal.SIGINT, signal.SIG_IGN)   # Ctrl-C is tt's to handle (it stops watching, not the model)
        try:
            with serving.noting_serve(model, before) if starts else contextlib.nullcontext():   # ours while it boots
                code = subprocess.run(argv, check=False).returncode
        finally:
            signal.signal(signal.SIGINT, old)
            if not dry_run and "--print" not in argv:
                _downloaded()
        after = serving.running_container(model) if not dry_run and "--print" not in argv else None
        # tt exits 0 also when the user declines; next steps only for a model this run started
        if after is not None and (before is None or after.started_at != before.started_at):
            # TT-Robotics started it, whatever tt exited with: on Ctrl-C while it boots (5) or when it is not ready in
            # time, tt exits non-zero and the container keeps running; `stop` must still stop it without asking
            serving.note_served(after, model)
            if code == 0:
                for line in next_steps(ctx, model):
                    ui.say(f"→ {line}")
        return code
    if dry_run or "--print" in argv:   # the plan: tt's own JSON
        proc = subprocess.run(argv, stdout=subprocess.PIPE, text=True, check=False)
        if proc.returncode != 0:
            emit_json({"ok": False, "error": _tt_failure(proc.stdout, proc.returncode, argv).to_dict()})
            return proc.returncode
        try:
            payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
        except ValueError:
            payload = {"output": proc.stdout}
        emit_json({"ok": True, "model": model, "dry_run": True, "command": shown, "plan": payload})
        return 0
    # A real serve runs tt without --json: with --json tt prints no progress, and a serve job's log stayed empty
    # until the end (policy's browser serve, 21Z). Its progress goes to stderr as it comes; the result is read back.
    human = [a for a in argv if a != "--json"]
    shown = shlex.join(["tt", *human[1:]])
    from ..robotics import serving
    before = serving.running_container(model)
    try:
        with serving.noting_serve(model, before):   # ours while it boots, for status and stop in another shell
            code, out, said = _run_streaming(human)
    finally:
        _downloaded()
    try:
        payload = json.loads(out) if code == 0 and out.strip().startswith("{") else {}
    except ValueError:
        payload = {}
    c = serving.running_container(model, payload.get("container"))
    if c is not None and (before is None or c.started_at != before.started_at):
        serving.note_served(c, model)   # also when tt failed and left it running (a cancelled wait, a timeout)
    if code != 0:
        emit_json({"ok": False, "error": _tt_failure(out, code, human, said).to_dict()})
        return code
    if c is None:   # tt exits 0 when there is nothing to serve (a declined prompt): no endpoint to give
        emit_json({"ok": True, "name": model, "model": model, "chips": None, "endpoint": None, "container": None,
                   "ready": False, "command": shown, "tt": payload})
        return 0
    name = c.labels.get("org.tenstorrent.tt-model") or model
    endpoint = _endpoint(c.name, payload.get("endpoint"))
    emit_json({"ok": True, "name": name, "model": model, "chips": c.chips, "endpoint": endpoint, "container": c.name,
               "ready": bool(endpoint) and "--detach" not in human, "command": shown, "tt": payload})
    return 0


HEALTH_STYLE = {"ready": "green", "busy": "yellow", "starting": "cyan", "down": "bold red"}


def status_dict(rows) -> dict:
    """`status --json` and GET /api/robotics/status: the rows, this home's reference app, the free chips."""
    from .. import board, stack
    from ..robotics import running
    app = stack.app_status(board.Box())
    a = stack.answering(app)       # this home's app, else another home's that answers on the app's ports (v3 D38)
    others = running.other_holders(rows)   # a training run, another container: not a model row, still not free
    return {"models": [r.to_dict() for r in rows],
            "app": {"running": a is not None, "url": a["url"] if a else app["url"], "version": a["version"] if a else None,
                    "home": a["home"] if a else None, "this_home": bool(a and a["this_home"]),
                    "command": f"{prog()} ui" if not a or a["this_home"] else stack.replace_hint()},
            "free_chips": running.free_chips(rows, others),
            "held": [{"chip": c, "kind": h.kind, "by": h.describe()} for c, h in others.items()],
            "command": f"{prog()} status"}


def print_status(out: dict) -> None:
    """The rows as a fixed-width table on stdout; the app, the free chips and why a row is not ready on stderr."""
    ui = Ui()
    if not out["models"]:
        ui.say("Nothing is serving on this box.")
        ui.say(f"→ Serve a model: {prog()} serve MODEL ({prog()} list shows them)")
    else:
        print_rows(out["models"])
    # the notes wrap between words at the terminal's width, a command in them never split (as one line wider than the
    # terminal, it broke them mid-word, e2e-new-6)
    a = out["app"]
    if a["running"] and not a.get("this_home", True):
        from .. import stack
        ui.note(f"Reference app: running at {a['url']}: {stack.not_this_home(a)}", wrap=True,
                keep=(f"`{stack.replace_hint()}`",))
    else:
        ui.note(f"Reference app: running at {a['url']}" if a["running"] else f"Reference app: not running ({a['command']} starts it)",
                wrap=True, keep=(a["command"],))
    ui.note(f"Free chips: {', '.join(map(str, out['free_chips']))}" if out["free_chips"] else "Free chips: none", wrap=True)
    for h in out.get("held", []):
        ui.note(f"Chip {h['chip']}: held by {h['by']}", wrap=True)


def print_rows(rows: list[dict]) -> None:
    """Status rows as a fixed-width table on stdout, and why each one that is not ready is not, on stderr."""
    from rich.console import Console
    from rich.text import Text
    con, ui = Console(highlight=False, soft_wrap=True), Ui()
    if rows:
        head = ["NAME", "MODEL", "ROLE", "CHIPS", "HEALTH", "ENDPOINT", "UPTIME", "GROUP"]
        cells = [[r["name"], r["model"], r["role"] or "-", ",".join(map(str, r["chips"])) or "-", r["health"], r["endpoint"],
                  elapsed(r["uptime_s"]) if r["uptime_s"] is not None else "-", r["group"] or "-"] for r in rows]
        widths = fit(head, cells, [(1, 10), (7, 6)], table_width())   # MODEL, then GROUP; never NAME, which logs/stop take
        con.print(Text("  ".join(h.ljust(w) for h, w in zip(head, widths)).rstrip(), style="bold"))
        for c in cells:
            line = Text()
            for i, (text, w) in enumerate(zip(c, widths)):
                shown = cut(text, w)
                line.append(shown.ljust(w) if i < len(c) - 1 else shown, style=HEALTH_STYLE.get(text, "") if i == 4 else "")
                if i < len(c) - 1:
                    line.append("  ")
            con.print(line)
        for r in rows:
            if r["health"] != "ready":
                ui.note(f"{r['name']}: {r['health']}, {r['why']}", wrap=True)
        stacks: dict[str, list[str]] = {}   # under the table, not in a column: the table stays narrow
        for r in rows:
            if r["stack"] and (r["group"] or r["name"]) not in stacks.setdefault(r["stack"], []):
                stacks[r["stack"]].append(r["group"] or r["name"])
        for name, started in stacks.items():
            ui.note(f"Started by the {name} stack: {', '.join(started)}", wrap=True)


def _stack_failure(e, name: str, *, keep_going: bool = False, verb: str = "serve") -> Failure:
    from .ui import tilde
    if e.code in (2, 7):
        return Failure(str(e), detail=e.detail, consequence="Nothing was started or stopped.", code=e.code)
    if verb == "serve" and e.log is None:     # refused before tt-model ran
        consequence = "Nothing was started."
    elif verb == "serve":
        consequence = ("The instances that came up keep running; the ones that failed were stopped." if keep_going
                       else "tt-model stopped what this run started; what ran before keeps running.")
    else:
        consequence = ""
    return Failure(str(e), detail=e.detail, consequence=consequence,
                   actions=[f"Read tt-model's output: less {tilde(e.log)}" if e.log else f"See what runs: {prog()} status",
                            f"Try again: {prog()} {verb} --stack {name}"], log_path=e.log, code=e.code)


def _stack_rows(states: list) -> list:
    """The status rows of the stack's running instances (co-host members too)."""
    from ..robotics import running
    mine = {s["container"] for s in states if s["state"] == "running"}
    return [r for r in running.running() if r.container in mine]


def _plan_rows(ui: Ui, states, unverified: set[str] = frozenset()) -> None:
    for s in states:
        chips = ",".join(map(str, s.chips or [])) or "auto"
        if s.state == "running":
            said = "reused" if s.why == "already running" else s.why
            ui.row("○", f"{s.name:<10} chip {chips}  already running ({s.container}), {said}", "muted")
        elif s.state == "blocked":
            ui.row("✗", f"{s.name:<10} chip {chips}  {s.why}", "error")
        else:
            ui.row("◉", f"{s.name:<10} chip {chips}  to start: {s.model}" + (" (unverified)" if s.name in unverified else ""),
                   "accent")


#: What tt says before it serves an unverified bundle; a stack says the same once for all of them (Nate #11).
UNVERIFIED_RISKS = ("Untested: Tenstorrent has not run it on hardware, so it may not work.",
                    "Unreviewed: Tenstorrent has not checked its code for security issues.")


def _can_ask() -> bool:
    """A person can answer a question here: stdin and stderr are a terminal."""
    return sys.stdin.isatty() and sys.stderr.isatty()


def confirm_unverified(ui: Ui, members: list[tuple[str, str]], *, yes: bool, json_out: bool, again: str) -> bool:
    """Ask once before a stack serves bundles tt's catalog does not verify (`members`: instance, bundle), as `tt serve`
    asks for one: a stack serves through `tt-model deploy up`, which never asks (Nate #11). True: go on (none, --yes,
    or answered yes); False: declined, nothing served. With no terminal or with --json there is no way to ask: a
    Failure (exit 2, as tt's) that names --yes."""
    if not members:
        return True
    listed = ", ".join(f"{n} ({m})" for n, m in members)
    if yes:
        ui.note(f"Not verified by Tenstorrent, served as asked (--yes): {listed}")
        return True
    one = len(members) == 1
    if json_out or not _can_ask():
        raise Failure(f"Refusing to serve {'an unverified bundle' if one else f'{len(members)} unverified bundles'} without "
                      f"confirmation: {listed}",
                      detail=("--json is in effect" if json_out else "stdin is not a terminal") + ", so there is no way to "
                      "ask. " + " ".join(UNVERIFIED_RISKS), consequence="Nothing was started.",
                      actions=[f"Serve {'it' if one else 'them'} anyway: {again}"], code=2)
    ui.say(f"! Not verified by Tenstorrent: {listed}", "warning")
    for risk in UNVERIFIED_RISKS:
        ui.note(risk)
    if typer.confirm(f"Serve {'this unverified bundle' if one else f'these {len(members)} unverified bundles'}?",
                     default=False, err=True):
        return True
    ui.say("Nothing was served.")
    return False


def preview_stack(name: str, *, json_out: bool) -> int:
    """`serve --stack --dry-run`: the plan and tt-model's placement (`deploy up --print`); starts nothing. The bundles
    it would start that are not verified are marked (a real run asks for them)."""
    from ..robotics import stacks
    ui = Ui()
    try:
        st = stacks.load(name)
        states = stacks.plan(st)
        ask = stacks.unverified(st, [s.name for s in states if s.state == "absent"])
        _plan_rows(ui, states, {i.name for i in ask})
        out = stacks.preview(st, on_line=ui.note)
        out["unverified"] = [i.name for i in ask]
    except stacks.StackError as e:
        f = _stack_failure(e, name)
        f.consequence = "Nothing was started (dry run)."
        ui.card(f)
        if json_out:
            emit_json({"ok": False, "dry_run": True, "error": f.to_dict(), "instance": e.instance})
        return f.code
    cmd = f"{prog()} serve --stack {name}"
    if json_out:
        emit_json({"ok": True, **out, "command": cmd})
        return 0
    ui.say(f"Dry run, nothing started. {cmd} would start: {', '.join(out['to_start']) or 'nothing'}; "
           f"reuse: {', '.join(out['reused']) or 'nothing'}.", "success")
    if out["unverified"]:
        ui.note(f"Not verified by Tenstorrent: {', '.join(out['unverified'])}. The real run asks first (--yes skips it).")
    return 0


def serve_stack(name: str, *, keep_going: bool, json_out: bool, yes: bool = False) -> int:
    """`serve --stack`: reuse what runs, refuse a held chip by name, ask once for the bundles to start that are not
    verified (--yes skips it), start the rest with `tt-model deploy up`, then check every endpoint answers. Exit 0
    only then (or when the question was declined: nothing started)."""
    from ..robotics import stacks
    from .ui import tilde
    ui = Ui()
    try:
        st = stacks.load(name)
        with stacks.bring_up_lock(f"serve --stack {st.name}"):   # refused before the plan is shown, not after
            states = stacks.plan(st)
            # a held chip refuses the bring-up before anything starts: nothing to ask about then
            blocked = any(s.state == "blocked" for s in states)
            ask = [] if blocked else stacks.unverified(st, [s.name for s in states if s.state == "absent"])
            _plan_rows(ui, states, {i.name for i in ask})
            try:
                go = confirm_unverified(ui, [(i.name, i.model) for i in ask], yes=yes, json_out=json_out,
                                        again=f"{prog()} serve --stack {name} --yes")
            except Failure as f:
                ui.card(f)
                if json_out:
                    emit_json({"ok": False, "error": f.to_dict(), "unverified": [i.name for i in ask]})
                return f.code
            if not go:
                return 0
            try:
                out = stacks.up(st, keep_going=keep_going, on_line=ui.note)
            finally:
                _downloaded()
        rows = _stack_rows(out["instances"])
        bad = [r for r in rows if r.health not in ("ready", "busy")]
        if bad:
            raise stacks.StackError(f"{bad[0].group or bad[0].name} does not answer", instance=bad[0].group or bad[0].name,
                                    detail=f"{bad[0].name}: {bad[0].health}, {bad[0].why}", log=out["log"])
    except stacks.StackError as e:
        f = _stack_failure(e, name, keep_going=keep_going)
        ui.card(f)
        if json_out:
            emit_json({"ok": False, "error": f.to_dict(), "instance": e.instance})
        return f.code
    if json_out:
        emit_json({"ok": True, **out, "models": [r.to_dict() for r in rows], "command": f"{prog()} serve --stack {name}"})
        return 0
    print_rows([r.to_dict() for r in rows])
    ui.say(f"Stack {st.name}: every instance answers ({len(rows)} models; started: {', '.join(out['started']) or 'none'}; "
           f"reused: {', '.join(out['reused']) or 'none'})", "success")
    if out["started"]:
        ui.note(f"tt-model's output: {tilde(out['log'])}")
    ui.say(f"→ Stop what this stack started: {prog()} stop --stack {name}")
    return 0


def stop_stack(name: str, *, json_out: bool) -> int:
    """`stop --stack`: stop what this stack started (`tt-model deploy down` on those instances), nothing else."""
    from ..robotics import stacks
    ui = Ui()
    try:
        st = stacks.load(name)
        out = stacks.down(st, on_line=ui.note)
    except stacks.StackError as e:
        f = _stack_failure(e, name, verb="stop")
        ui.card(f)
        if json_out:
            emit_json({"ok": False, "error": f.to_dict()})
        return f.code
    for n in out["stopped"]:
        ui.row("✓", f"{n:<10} stopped", "success")
    for n in out["left_running"]:
        ui.row("○", f"{n:<10} left running (this stack did not start it)", "muted")
    if not out["stopped"]:
        ui.say(f"Nothing to stop: stack {st.name} started nothing that runs now.")
    if json_out:
        emit_json({"ok": True, **out})
    return 0


def stack_status(name: str, *, json_out: bool) -> int:
    """`status --stack`: the stack's instances (running, absent, blocked) and their models' rows."""
    from ..robotics import stacks
    ui = Ui()
    try:
        st = stacks.load(name)
        states = [s.to_dict() for s in stacks.plan(st)]
    except stacks.StackError as e:
        f = _stack_failure(e, name, verb="status")
        ui.card(f)
        if json_out:
            emit_json({"ok": False, "error": f.to_dict()})
        return f.code
    rows = _stack_rows(states)
    if json_out:
        emit_json({"stack": st.name, "path": st.path, "instances": states, "models": [r.to_dict() for r in rows],
                   "command": f"{prog()} status --stack {name}"})
        return 0
    print_rows([r.to_dict() for r in rows])
    for s in states:
        if s["state"] != "running":
            ui.note(f"{s['name']}: {s['state']}" + (f", {s['why']}" if s["why"] else f" ({prog()} serve --stack {name} starts it)"),
                    wrap=True, keep=(f"{prog()} serve --stack {name}",))
    return 0


def not_ours(name: str, plan) -> Failure | None:
    """The refusal for a stop that takes down a model this TT-Robotics home did not start (Nate's QB2 test, finding
    19: `stop` stopped whatever matched the name, anyone's), or more models than the one named (tt-model stops the
    unnamed instance of a bundle only with its other instances), naming each and whose it is; None when the stop
    takes down only the model named, and TT-Robotics started it."""
    from ..robotics import running
    first, others = plan.stops[0], plan.stops[1:]
    theirs = [r for r in plan.stops if r.started_by != "tt-robotics"]
    if not theirs and not others:
        return None
    what = first.group or first.name
    owners = list(dict.fromkeys(r.owner for r in theirs if r.owner is not None and r.owner != running.me()))
    asks = [f"Ask {o} before you stop {'it' if not others else 'them'}" for o in owners]

    def since(r) -> str:
        return f", {elapsed(r.uptime_s)} ago" if r.uptime_s is not None else ""

    def where(r) -> str:
        return f"; it runs on chip {','.join(map(str, r.chips))}." if r.chips else "."
    if not others:
        return Failure(f"TT-Robotics did not start {what}", detail=f"It was started by {running.whose(first)}{since(first)}{where(first)}",
                       consequence="Nothing was stopped.", actions=asks + [f"Stop it anyway: {prog()} stop {name} --yes"])
    bundle = first.bundle or first.target
    why = (f"tt's tt-model was not found and tt model stop takes no --name, so {plan.shown} stops every instance of {bundle}."
           if first.instance else
           f"{what} is the unnamed instance of {bundle}: {plan.shown} stops every instance of it, and tt-model cannot "
           "stop that one alone.")
    lines = [why] + [f"{r.group or r.name}: started by " + (f"TT-Robotics{since(r)}" if r.started_by == "tt-robotics" else
                                                             f"{running.whose(r)}{since(r)}, not by TT-Robotics") + where(r)
                     for r in plan.stops if r is not first or r.started_by != "tt-robotics"]
    return Failure(f"Stopping {what} also stops {', '.join(plan.also)}", detail="\n".join(lines),
                   consequence="Nothing was stopped.", actions=asks + [f"{stop_question(plan)[:-1]}: {prog()} stop {name} --yes"])


def stop_question(plan) -> str:
    """What `stop` asks before it goes on: "Stop it anyway?", "Stop both?", "Stop all 3?"."""
    n = len(plan.stops)
    return "Stop it anyway?" if n == 1 else "Stop both?" if n == 2 else f"Stop all {n}?"


def interactive() -> bool:
    """A person at a terminal can answer a question."""
    return sys.stdin.isatty() and sys.stderr.isatty()


def confirm_stop(name: str, plan, *, json_out: bool) -> bool:
    """True when `stop` may go on: it takes down only the model named and TT-Robotics started it, or the person at the
    terminal says yes after reading what it takes down and whose each one is. A no ends the command with exit 0, as a
    no does at every question TT-Robotics and tt ask (`demo up`, `serve`): declining is not a failure. Without a
    terminal (a script, the web UI's job) the refusal card and False, unless --yes was given."""
    f = not_ours(name, plan)
    if f is None:
        return True
    if not json_out and interactive():
        ui = Ui()
        # one paragraph per line of the card's detail, each wrapped between words at the terminal's width, the stop
        # command never split (printed as one line, the terminal broke it mid-word: "tt m|odel stop", e2e-new-6)
        for para in f"{f.cause}. {f.detail}".splitlines():
            ui.say(para, "warning", wrap=True, keep=(plan.shown,))
        if typer.confirm(stop_question(plan), default=False, err=True):
            return True
        Ui().say("Nothing was stopped.")
        raise typer.Exit(0)    # it exited 1 here, while a no at demo up's questions exits 0 (e2e-new-5 d)
    Ui().card(f)
    if json_out:
        emit_json({"ok": False, "error": f.to_dict()})
    return False


def ambiguous(name: str, found, verb: str) -> Failure | None:
    """The card for a name (a bundle id, a model) that several running containers answer to: each one by the name
    `status` gives it (one per container), its chips and endpoint, and the command that names it."""
    firsts = [r for i, r in enumerate(found) if all(x.container != r.container for x in found[:i])]   # one per container
    if len(firsts) < 2:
        return None
    where = [f"{r.group or r.name}: chip {','.join(map(str, r.chips)) or '-'}"
             + (f", co-host ({', '.join(x.name for x in found if x.container == r.container)})" if r.group else f", {r.endpoint}")
             for r in firsts]
    return Failure(f"{name} matches {len(firsts)} running models", detail="\n".join(where),
                   consequence="Nothing was stopped." if verb == "stop" else "",
                   actions=[f"Name one: {prog()} {verb} {r.group or r.name}" for r in firsts], code=2)


def _one_container(name: str, rows, verb: str = "stop") -> tuple[str, list]:
    """The container `name` means, as (tt's name for it, its rows). A co-host member alone is a usage error: it
    stops and logs with its co-host."""
    from ..robotics import running
    found = running.resolve(name, rows)
    f = ambiguous(name, found, verb)
    if f is not None:
        raise f
    whole = found[0].group or found[0].name
    every = [r for r in rows if r.container == found[0].container]
    return found[0].target, every if name == whole or not found[0].group else found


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
        for why, names in _known_issues(listing.models).items():
            instead = f"{prog()} serve {catalog.example_policy()}"
            ui.say(f"! never ready: {_and(names)} {'is' if len(names) == 1 else 'are'} verified, but on this box "
                   f"({catalog.device_config()}) {'it' if len(names) == 1 else 'they'} {_plural(why, len(names))}. "
                   f"A policy that does: {instead}", "warning", wrap=True, keep=(instead,))
        if listing.by_id:
            ui.note("This tt reports no pipeline_tag: robot policies are matched by the ids TT-Robotics knows (update tt).",
                    wrap=True)
        if any(not m.verified for m in listing.models):
            ui.note("An unverified bundle asks for confirmation before it serves (--yes skips it).", wrap=True)
        if any(m.contract and m.contract != "yes" for m in listing.models):
            ui.note("CONTRACT: can spec, check and bench test it (adapter: through an adapter; unknown: not checked yet).",
                    wrap=True)
        ui.note(f"From {catalog_info['command']}, read {read} (--refresh reads it again).", wrap=True,
                keep=(catalog_info["command"],))
        ui.say(f"→ Serve one: {prog()} serve MODEL")

    @app.command("serve", rich_help_panel=PANEL,
                 context_settings={"allow_extra_args": True, "ignore_unknown_options": True})
    def serve_(
        ctx: typer.Context,
        model: str = typer.Argument(None, metavar="[MODEL]",
                                    help="A model from `list` (a bundle id such as changh95/xvla-base-p150), a tt catalog "
                                         "name, or a local package's tt_kernel_manifest.json."),
        stack: str = typer.Option(None, "--stack", help="Serve a stack instead: a built-in one by name (reference, "
                                                       "policy-perception), or a tt-model deployment file."),
        keep_going: bool = typer.Option(False, "--keep-going", help="--stack: keep the instances that came up when another "
                                                                   "fails (default: tt-model stops what it started)."),
        # --chips too: train and finetune call it that, and passed on to tt as typed it reached the policy server while
        # the preflight and tt-model picked chip 0 (robotics e2e run, e2e-new-5 b)
        device_id: str = typer.Option(None, "--device-id", "--chips", help="The chip(s) to serve it on: 3, or 0,1 for a "
                                                                           "two-chip bundle (default: the first free ones). "
                                                                           "--chips is the same, as train names it."),
        port: int = typer.Option(None, "--port", help="Host port for its API (default: the first free one from 20000)."),
        profile: str = typer.Option(None, "--profile", help="A bundle profile other than its default."),
        yes: bool = typer.Option(False, "--yes", "-y", help="Serve an unverified bundle without asking (tt asks otherwise); "
                                                            "with --stack, the stack's unverified bundles."),
        dry_run: bool = typer.Option(False, "--dry-run", help="Show tt's plan and the command, run nothing."),
        detach: bool = typer.Option(False, "--detach", help="Return once the container is up, without following the boot."),
        offline: bool = typer.Option(False, "--offline", help="Use only what is cached here; never download."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Serve a model on this box's chips: `tt serve MODEL` with the same flags.

        First a preflight: the chip(s) and port it will use, checked against what holds them; a taken one is refused
        before anything starts, naming the holder and the command that frees it, and with neither asked for the first
        free chip and port are picked (--dry-run and --json say the same). Then tt shows the boot checklist, asks
        before an unverified bundle (--yes skips it) and draws the ready card; then come the next steps (for a robot
        policy: spec, check, bench). Any other `tt serve` or tt-model flag after MODEL is passed on as typed.

        --stack NAME serves several models from one tt-model deployment file (a built-in stack by name, or your own
        file): what already runs on its chips is reused, a chip something else holds is refused by name, the rest
        starts with `tt-model deploy up`; it exits 0 only when every endpoint answers."""
        if (model is None) == (stack is None):
            from ..robotics import stacks
            # the built-in stacks as they are typed: their files are in the installed package, so `stacks/…` paths
            # exist only in a checkout (tacit#8)
            Ui().card(Failure("Give MODEL or --stack NAME", detail="serve takes one model, or one stack: a built-in one "
                              "by name, or a tt-model deployment file.",
                              actions=[f"Models: {prog()} list", f"Stacks: {stacks.typed()}, or --stack FILE"], code=2))
            raise typer.Exit(2)
        if stack is not None:
            # a flag that means something only for one model is refused, never dropped: --dry-run once was, and a
            # "dry" run started a deployment (planner, 21:19Z)
            only_model = [f for f, v in (("--device-id", device_id is not None), ("--port", port is not None),
                                         ("--profile", profile is not None), ("--detach", detach),
                                         ("--offline", offline)) if v] + list(ctx.args)
            if only_model:
                Ui().card(Failure(f"{', '.join(only_model)} cannot be used with --stack",
                                  detail="Chips, ports and profiles come from the stack file.",
                                  consequence="Nothing was started.",
                                  actions=[f"See what it would do: {prog()} serve --stack {stack} --dry-run"], code=2))
                raise typer.Exit(2)
            if dry_run:
                raise typer.Exit(preview_stack(stack, json_out=json_out))
            raise typer.Exit(serve_stack(stack, keep_going=keep_going, json_out=json_out, yes=yes))
        from ..robotics import serving
        ui = Ui()
        try:
            pf = serving.preflight(model, device_id=device_id, port=port, profile=profile, offline=offline, extra=tuple(ctx.args))
        except ValueError as e:     # --device-id that is not chip numbers
            ui.card(Failure(str(e), consequence="Nothing was started.", code=2))
            raise typer.Exit(2) from None
        if pf["reason"] == "already_serving":   # not a failure: it is up (tt-cli#176)
            raise typer.Exit(report_already_serving(ctx, model, pf, json_out=json_out, dry_run=dry_run))
        if not pf["ok"]:
            f = preflight_failure(pf)
            ui.card(f)
            if json_out:     # the actions as the preflight has them: label, kind, command (a job's card reads them)
                emit_json({"ok": False, "error": {**f.to_dict(), "actions": pf["error"]["actions"]}, "preflight": pf})
            raise typer.Exit(1)
        if not json_out:
            ui.row("✓", f"preflight  {pf['summary']}", "success")
            if pf.get("known_issue"):   # not refused (it may be fixed since), but never handed out blind (tacit#6)
                from ..robotics import catalog
                instead = f"{prog()} serve {catalog.example_policy()}"
                ui.say(f"! {model} {pf['known_issue']} on this box ({catalog.device_config()}) so far. "
                       f"A policy that does: {instead}", "warning", wrap=True, keep=(instead,))
        # tt serve gets what was typed (676.5); the preflight adds --device-id only when tt-model's own pick is held
        # by something it cannot see (a process outside docker)
        argv = serving.serve_argv(model, device_id=device_id if device_id is not None else (pf["adds"][1] if pf["adds"] else None),
                                  port=port, profile=profile, yes=yes, dry_run=dry_run, detach=detach, offline=offline,
                                  json=json_out, extra=ctx.args)
        raise typer.Exit(serve_model(ctx, argv, model, json_out=json_out, dry_run=dry_run, preflight=pf))

    @app.command("status", rich_help_panel=PANEL)
    def status_(
        stack: str = typer.Option(None, "--stack", help="Only this stack's instances (a built-in stack's name, or a deployment file)."),
        json_out: bool = typer.Option(False, "--json", help="Print the status as JSON on stdout."),
    ) -> None:
        """Every model this box serves: one row per model (each co-host member too), its chips, endpoint and health.

        Health is probed now: ready, busy (running a request), starting, or down; why is said for each row that is not
        ready. Then the reference app and the free chips. Starts and stops nothing; exits 0 even when nothing runs."""
        from .. import _legacy
        _legacy.home_notice()
        if stack is not None:
            raise typer.Exit(stack_status(stack, json_out=json_out))
        from ..robotics import running
        ui = Ui()
        try:
            out = status_dict(running.running())
        except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as e:
            f = Failure("Cannot read what runs on this box", detail=str(e), consequence="No status was read.",
                        actions=["Check tt: tt model ps"])
            ui.card(f)
            if json_out:
                emit_json({"ok": False, "error": f.to_dict()})
            raise typer.Exit(1) from None
        if json_out:
            emit_json(out)
        else:
            print_status(out)

    @app.command("stop", rich_help_panel=PANEL)
    def stop_(
        name: str = typer.Argument(None, metavar="[NAME]",
                                   help="A name from `status` (a model, or a co-host to stop all its members), a bundle id or an endpoint."),
        stack: str = typer.Option(None, "--stack", help="Stop what this stack started (a built-in stack's name, or a deployment file)."),
        yes: bool = typer.Option(False, "--yes", "-y", help="Stop it without asking, also when TT-Robotics did not start it or when "
                                 "its stop takes other instances of its bundle along."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Stop a served model: `tt model stop` for its container. A co-host stops with all its members.

        A `serve --name` instance stops alone (`tt-model stop BUNDLE --name NAME`); the unnamed instance of a bundle
        stops only with its other instances, and stop names them first. A model this TT-Robotics home did not start
        (served with tt serve, by another user, or outside tt), or a stop that takes other models along, goes ahead
        only after a yes: stop says what it stops and whose each one is, and asks, or without a terminal refuses
        unless --yes.
        --stack FILE stops what `serve --stack FILE` started (`tt-model deploy down`), and nothing that was running
        before it."""
        from .. import _legacy
        _legacy.home_notice()
        if (name is None) == (stack is None):
            Ui().card(Failure("Give NAME or --stack FILE", detail="stop takes one name from status, or one stack file.",
                              actions=[f"See what runs: {prog()} status"], code=2))
            raise typer.Exit(2)
        if stack is not None:
            raise typer.Exit(stop_stack(stack, json_out=json_out))
        from ..robotics import running
        ui = Ui()
        try:
            rows = running.running(probe=False)
            _, rows_ = _one_container(name, rows)
            if rows_[0].group and len(rows_) == 1 and len([r for r in rows if r.container == rows_[0].container]) > 1:
                others = [r.name for r in rows if r.container == rows_[0].container and r.name != rows_[0].name]
                raise Failure(f"{name} runs in the co-host {rows_[0].group} with {', '.join(others)}",
                              detail="A co-host's members share one container: they stop together.",
                              consequence="Nothing was stopped.", actions=[f"Stop all of them: {prog()} stop {rows_[0].group}"], code=2)
        except running.NotRunning:
            f = Failure(f"Nothing called {name} is running", consequence="Nothing was stopped.",
                        actions=[f"See what runs: {prog()} status"])
            ui.card(f)
            if json_out:
                emit_json({"ok": False, "error": f.to_dict()})
            raise typer.Exit(1) from None
        except Failure as f:
            ui.card(f)
            if json_out:
                emit_json({"ok": False, "error": f.to_dict()})
            raise typer.Exit(f.code) from None
        plan = running.stop_plan(rows_[0], rows)   # an instance alone (`--name`); the unnamed one takes the others along
        if not yes and not confirm_stop(name, plan, json_out=json_out):
            raise typer.Exit(1)
        argv = plan.argv + (["--json"] if json_out and plan.by_tt else [])
        names = [r.name for r in rows_] + [r.name for r in rows if r.container in {x.container for x in plan.stops[1:]}]
        if not json_out:
            ui.note(f"Running: {plan.shown}" + (f"  ({', '.join(names)})" if len(names) > 1 else ""))
            raise typer.Exit(subprocess.run(argv, check=False).returncode)
        proc = subprocess.run(argv, stdout=subprocess.PIPE, text=True, check=False)
        if proc.returncode != 0:
            f = _tt_failure(proc.stdout, proc.returncode, argv) if plan.by_tt else Failure(
                f"tt-model did not stop {rows_[0].group or rows_[0].name}", detail=f"{plan.shown} exited {proc.returncode}",
                actions=[f"Run it yourself: {plan.shown}"], code=proc.returncode)
            emit_json({"ok": False, "error": f.to_dict()})
            raise typer.Exit(proc.returncode)
        try:
            payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
        except ValueError:
            payload = {"output": proc.stdout}
        emit_json({"ok": True, "name": rows_[0].group or rows_[0].name, "stopped": names, "container": rows_[0].container,
                   "chips": rows_[0].chips, "command": plan.shown, "tt": payload})

    @app.command("logs", rich_help_panel=PANEL)
    def logs_(
        name: str = typer.Argument(..., metavar="NAME|JOB",
                                   help="A name from `status` (its container's log), or a job id (job_…) as `demo jobs` and the web UI show it."),
        follow_: bool = typer.Option(False, "--follow", "-f", help="Keep printing until Ctrl-C (a job: until it ends)."),
        tail: int = typer.Option(None, "--tail", help="A model: only the last N lines (read with docker logs)."),
        after: int = typer.Option(0, "--after", help="A job: only lines after this line number."),
        json_out: bool = typer.Option(False, "--json", help="Print the lines as JSON on stdout."),
    ) -> None:
        """A served model's log (`tt model logs` for its container), or a job's log, on stdout (`> file` keeps it)."""
        from .. import _legacy
        _legacy.home_notice()
        from . import verbs
        if JOB_ID.match(name):
            verbs.job_log(name, follow_=follow_, after=after, json_out=json_out)
            return
        from ..robotics import running
        ui = Ui()
        try:
            target, rows = _one_container(name, running.running(probe=False), "logs")
        except running.NotRunning:
            ui.card(Failure(f"Nothing called {name} is running", detail="Logs are read from a running model or a job.",
                            actions=[f"See what runs: {prog()} status", f"List the jobs: {prog()} demo jobs"]))
            raise typer.Exit(1) from None
        except Failure as f:
            ui.card(f)
            raise typer.Exit(f.code) from None
        if json_out and follow_:
            ui.card(Failure("--follow and --json do not go together", detail="--json prints the lines once.",
                            actions=[f"{prog()} logs {name} --json --tail 200"], code=2))
            raise typer.Exit(2)
        if rows[0].group and name != rows[0].group:
            ui.note(f"{name} runs in the co-host {rows[0].group}: this is the co-host's log, every member's lines")
        res = model_log(target, container=rows[0].container, follow=follow_, tail=tail, capture=json_out,
                        instance=rows[0].instance)
        if json_out:
            emit_json({"name": name, "lines": res["lines"], "command": res["command"]})
            raise typer.Exit(res["code"])
        raise typer.Exit(res["code"])


def model_log(target: str, *, container: str = "", follow: bool = False, tail: int | None = None, capture: bool = False,
              instance: str | None = None) -> dict:
    """A served model's log: `tt model logs TARGET [--follow]` in this terminal; with `tail` or `capture`, the last
    lines read with `docker logs --tail N CONTAINER`, as tt says to (its bundle logs take no --tail). A `serve --name`
    instance's log is always docker's for its container: `tt model logs` takes no --name and shows the unnamed
    instance's. `{code, lines, command}`."""
    from ..robotics import tools
    if tail is None and not capture and not instance:
        argv = [tools.tt(), "model", "logs", target] + (["--follow"] if follow else [])
    else:
        last = ["--tail", str(tail or 200)] if tail is not None or capture else []
        argv = ["docker", "logs", *last] + (["--follow"] if follow else []) + [container]
    shown = shlex.join(["tt", *argv[1:]] if argv[0] != "docker" else argv)
    if not capture:
        Ui().note(f"Running: {shown}")
        old = signal.signal(signal.SIGINT, signal.SIG_IGN) if follow else None
        try:
            code = subprocess.run(argv, check=False, stderr=subprocess.STDOUT if argv[0] == "docker" else None).returncode
        finally:
            if old is not None:
                signal.signal(signal.SIGINT, old)
        return {"code": code, "lines": [], "command": shown}
    proc = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False, timeout=60)
    return {"code": proc.returncode, "lines": proc.stdout.splitlines(), "command": shown}
