# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt-robotics demo recipes|status|up|down`: the reference app's stack (v3 D3; the v2 tt contract, CONTRACT 5).

`recipes --json` and `status --json` are fast with no side effects (status probes with 2 s timeouts and exits 0
even when nothing runs; its JSON keeps the v2 shape, docs/LIFECYCLE.md), `up --recipe <path> [--port N]` (progress
on stderr, exit 0 only when every member and the app answer) and `down [--keep-models]` (idempotent; stops only
what `up` started).
"""
from __future__ import annotations

import sys

import typer

from .. import _legacy
from .common import emit_json, version_line
from .ui import Failure, Ui, tilde


def _can_ask() -> bool:
    """A person can answer a question here: stdin is a terminal."""
    return sys.stdin.isatty()


def _again(recipe: str, port: int | None, wait: float, with_optional: bool, json_out: bool) -> str:
    """This `demo up` as typed (the options that change what it does), for a hint that runs it again."""
    from .common import start_hint
    return (start_hint() + (f" --recipe {recipe}" if recipe != "default" else "") + (f" --port {port}" if port else "")
            + (f" --wait {wait:g}" if wait != 1800.0 else "") + (" --with-optional" if with_optional else "")
            + (" --json" if json_out else ""))


def _recipe(name: str | None) -> dict:
    from .. import recipes, stack
    try:
        return recipes.load(name or stack.read_state().get("recipe_path") or "default")
    except (OSError, KeyError, ValueError) as e:
        raise Failure(f"Cannot read recipe {name or 'default'}", detail=str(e)) from e


def _fail(ui: Ui, f: Failure, json_out: bool) -> None:
    ui.card(f)
    if json_out:
        emit_json({"ok": False, "error": f.to_dict()})
    raise typer.Exit(f.code)


def _optional_note(s: dict) -> str:
    """The recipe line's note when an optional group is not up: which, said as a fact, not "degraded" (qa F6: it read
    as a fault while chip 3 served X-VLA on purpose). `degraded` stays in --json."""
    if not s.get("degraded"):
        return ""
    off = [g["name"] for g in s["groups"] if g.get("optional") and g["state"] != "ready"]
    return f" · optional not served: {', '.join(off)}" if off else " · degraded: an optional group is not ready"


def _app_line(app: dict) -> str:
    """This home's app, else the app of another home that answers on the app's ports, named (v3 D38)."""
    from ..stack import not_this_home
    if app["healthy"]:
        line = f"running at {app['url']} (pid {app['pid']})"
    elif app.get("elsewhere"):
        a = app["elsewhere"][0]
        return f"running at {a['url']}: {not_this_home(a)}"
    else:
        line = f"not answering at {app['url']}" if app["running"] else "not running"
    others = [a["url"] for a in app.get("elsewhere") or []]
    return line + (f"; another home's app also answers at {', '.join(others)}" if others else "")


def _print_status(s: dict, recipe: dict) -> None:
    """The status as fixed-width lines (tt's style); lines never hard-wrap."""
    from rich.console import Console
    from rich.text import Text
    con = Console(highlight=False, soft_wrap=True)
    app = s["app"]
    n = sum(len(g["members"]) for g in s["groups"])
    ok = sum(1 for g in s["groups"] for m in g["members"] if m["ready"])
    rows: list[tuple[str, Text]] = [
        ("tt-robotics", Text(version_line().removeprefix("tt-robotics "))),
        ("home", Text(tilde(s["home"]))),
        ("app", Text(_app_line(app))),
        ("recipe", Text(f"{s['recipe']} · {ok} of {n} models answering" + ("" if s["docker"] else " (docker not readable)")
                        + _optional_note(s))),
    ]
    style = {"ready": "green", "booting": "yellow", "absent": "dim", "blocked": "bold red"}
    width = max(len(", ".join(m["model"] for m in g["members"])) for g in s["groups"]) if s["groups"] else 0
    for g in s["groups"]:
        line = Text(f"{g['name']:<8} {', '.join(m['model'] for m in g['members']):<{width}}  ")
        # an optional group that is not served (GR00T is only with --with-optional, chip 3 may serve something else)
        # is not a fault: not in red (qa F6)
        line.append(g["state"], style="yellow" if g.get("optional") and g["state"] == "blocked" else style.get(g["state"], ""))
        if g.get("blocked_by"):
            line.append(f": {g['blocked_by']}")
        if g.get("optional"):
            line.append("  (optional)", style="dim")
        if not g["started_by_tt_robotics"] and g["state"] != "absent":
            line.append("  (not started by tt-robotics)", style="dim")
        rows.append((f"chip {','.join(map(str, g['chips']))}", line))
    rows.append(("about", Text("the reference app: an example of what the chips do together (teach a robot by showing "
                               "it), not a product")))
    if recipe.get("licences"):
        rows.append(("licences", Text(recipe["licences"])))
    for label, text in rows:
        con.print(Text(f" {label:<10} ", style="dim") + text)


def _unverified_to_start(recipe: dict, with_optional: bool) -> list[tuple[str, str]]:
    """(group, bundle) of what `demo up` would serve that tt's catalog does not verify: the recipe stack's instances
    that do not run, and with --with-optional its optional groups. Nothing when the stack cannot be read or planned,
    or a chip it needs is held: demo up then says what is wrong itself."""
    from ..robotics import stacks
    try:
        st = stacks.load(recipe["stack_path"])
        states = stacks.plan(st)
    except (stacks.StackError, KeyError):
        return []
    if any(s.state == "blocked" for s in states):
        return []     # demo up refuses a held chip before anything starts: nothing to ask about
    absent = [s.name for s in states if s.state == "absent"]
    out = [(i.name, i.model) for i in stacks.unverified(st, absent)]
    optional = [stacks.Instance(g["name"], g["bundle"]) for g in recipe.get("groups", [])
                if with_optional and g.get("optional") and g.get("bundle")]
    if optional:
        out += [(i.name, i.model) for i in stacks.unverified(stacks.Stack(st.name, st.path, optional))]
    return out


def register(app: typer.Typer) -> None:
    @app.command(rich_help_panel="The app and its models")
    def recipes(json_out: bool = typer.Option(False, "--json", help="Print the recipes as JSON on stdout.")) -> None:
        """The model recipes this TT-Robotics can run (which group on which chip). No network, no probes."""
        from .. import stack
        items = stack.all_recipes()
        if json_out:
            emit_json(items)
            return
        for r in items:
            typer.echo(f"{r['name']}{' (default)' if r['default'] else ''}: {r['description']}")
            for g in r["groups"]:
                typer.echo(f"  chip {g['chips']}  {g['name']:<7} {g['bundle']}")

    @app.command(rich_help_panel="The app and its models")
    def status(
        json_out: bool = typer.Option(False, "--json", help="Print the status as JSON on stdout."),
        recipe: str = typer.Option(None, "--recipe", help="Recipe name or path (default: the one demo up runs, else default)."),
    ) -> None:
        """Is TT-Robotics running, and what each chip is serving. Exits 0 even when nothing runs."""
        from .. import stack
        ui = Ui()
        try:
            r = _recipe(recipe)
        except Failure as f:
            _fail(ui, f, json_out)
        s = stack.status(r)
        if json_out:
            emit_json(_legacy.with_status_aliases(s))      # tt-cli still reads started_by_tacit
        else:
            _print_status(s, r)

    @app.command(rich_help_panel="The app and its models")
    def up(
        recipe: str = typer.Option("default", "--recipe", help="Recipe name or path."),
        port: int = typer.Option(None, "--port", help="Pin the app's port (default: 8710, or the next free one)."),
        wait: float = typer.Option(1800.0, "--wait", help="Seconds to wait for the models to be ready."),
        with_optional: bool = typer.Option(False, "--with-optional", help="Also serve the recipe's optional groups "
                                                                         "(GR00T N1.7 on chip 3, which stalls while loading "
                                                                         "on a QuietBox 2 today), not waited for."),
        yes: bool = typer.Option(False, "--yes", "-y", help="Serve without asking first: the stack's unverified bundles, "
                                                            "and what it downloads (the sizes are still printed, and a "
                                                            "disk too small still refuses)."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Serve the reference stack (stacks/reference.yaml; reusing what runs) and start the app.

        Before it pulls, builds or serves anything it asks once about the bundles it would start that tt's catalog does
        not verify, says what it still has to download and what the models write on their first start, refuses when
        the disk cannot hold it, and asks (--yes skips both questions; without a terminal, --yes is needed). Ctrl-C
        stops what this run started."""
        from .. import stack
        from .run import confirm_unverified
        ui = Ui()
        again = _again(recipe, port, wait, with_optional, json_out)

        def confirm(plan) -> bool:
            if yes:
                return True
            if json_out or not _can_ask():
                raise stack.no_terminal(plan, again)
            try:
                return typer.confirm(plan.question([n.group for n in plan.needs]), default=False, err=True)
            except typer.Abort:     # Ctrl-C (or Ctrl-D) at the question: a Ctrl-C like any other, not a red "Aborted."
                typer.echo("", err=True)
                raise KeyboardInterrupt from None

        try:
            r = _recipe(recipe)
        except Failure as f:
            _fail(ui, f, json_out)
        try:     # asked once, before anything is pulled, built or served (Nate #11)
            go = confirm_unverified(ui, _unverified_to_start(r, with_optional), yes=yes, json_out=json_out,
                                    again=f"{again} --yes")
        except Failure as f:
            ui.card(f)
            if json_out:
                emit_json({"ok": False, "error": f.to_dict()})
            raise typer.Exit(f.code) from None
        except typer.Abort:     # Ctrl-C (or Ctrl-D) at the question: a Ctrl-C, as at the size question
            typer.echo("", err=True)
            ui.say("Stopped. Nothing was pulled, built or served.")
            raise typer.Exit(130) from None
        if not go:
            return
        try:
            out = stack.up(r, ui, port=port, wait=wait, with_optional=with_optional, confirm=confirm)
        except Failure as f:
            _fail(ui, f, json_out)
        except stack.Declined as d:
            ui.say("Nothing was downloaded or served.")
            for c in d.plan.pull_commands():
                ui.say(f"→ Download it yourself: {c}")
            if d.plan.pull_commands():
                ui.say(f"→ Then: {again}")
            raise typer.Exit(0) from None      # declining is not a failure (tt's rule)
        except KeyboardInterrupt:
            raise typer.Exit(130) from None
        from .first_screen import ingest_next, tunnel_note
        if note := tunnel_note(out.get("url")):   # the first screen's lines (v3 D40, D41)
            ui.note(note)
        ui.say(f"Next: {ingest_next()}")
        if json_out:
            emit_json({"ok": True, **out})

    @app.command(rich_help_panel="The app and its models")
    def down(
        keep_models: bool = typer.Option(False, "--keep-models", help="Stop only the app; leave the models serving."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Stop what demo up started (the app, and the model groups it served). Reused groups keep running."""
        from .. import recipes as rec, stack
        ui = Ui()
        st = stack.read_state()
        try:
            r = rec.load(st["recipe_path"]) if st.get("recipe_path") else None
        except (OSError, ValueError):
            r = None
        try:
            out = stack.down(r, ui, keep_models=keep_models)
        except Failure as f:
            _fail(ui, f, json_out)
        if json_out:
            emit_json({"ok": True, **out})
