# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt-robotics demo …`, the reference app, and `tt-robotics ui`, the web UI (v3 D3).

The reference app (teach a robot by showing it) shows what the chips can do together; it is an example, not the
product. Its verbs live under `demo`: `up`, `down`, `status`, `open`, `setup`, `serve` (the app in the
foreground), `recipes`, `vision`, the pipeline verbs (cli/verbs.py) and the robot verbs (cli/robot.py). Their old
top-level names stay for one release as hidden aliases (`_legacy.add_aliases`). `ui` starts the app in this home
if it is not running and prints its address: the robotics pages and the reference app are the same web app.
"""
from __future__ import annotations

import importlib.util

import typer

from .. import _legacy
from . import serve, setup, stack, verbs, vision
from .common import emit_json, prog
from .ui import Failure, Ui, tilde

PANEL = "Reference app"


def register(app: typer.Typer) -> None:
    demo_app = typer.Typer(help="The reference app: teach a robot by showing it. An example of what the chips do "
                                "together, not the product.", no_args_is_help=True)

    @demo_app.callback()
    def _demo() -> None:
        _legacy.home_notice()   # every demo verb reads or writes the state directory
    for module in (stack, serve, setup, vision, verbs):
        module.register(demo_app)
    if importlib.util.find_spec(f"{__package__}.robot") is not None:
        from . import robot
        robot.register(demo_app)
    app.add_typer(demo_app, name="demo", rich_help_panel=PANEL)
    _legacy.add_aliases(app, demo_app)

    from . import home
    home.register(app)

    @app.command("ui", rich_help_panel=PANEL)
    def ui_(
        port: int = typer.Option(None, "--port", help="Pin the app's port if it has to start (default: 8710, or the next free one)."),
        replace: bool = typer.Option(False, "--replace", help="Stop the app of another home that answers on the app's "
                                     "ports (the app process only, never a model), then start this home's."),
        browser: bool = typer.Option(False, "--browser", help="Also try to open a browser on this machine."),
        stop: bool = typer.Option(False, "--stop", help="Stop this home's app (never a model), then exit."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """The web UI: start the app (in this home) if no app answers, then print its address.

        If the app of another home answers (an older TT-Robotics, another TT_ROBOTICS_HOME), its address is printed with
        its version and home, and no second app is started: --replace stops it and starts this home's. An app `ui`
        started keeps running through `demo down`, which stops only what `demo up` started; `ui --stop` stops it."""
        _legacy.home_notice()
        ui = Ui()
        if stop:
            raise typer.Exit(stop_ui(ui, json_out=json_out))
        try:
            out = start_ui(ui, port, replace=replace)
        except Failure as f:
            ui.card(f)
            if json_out:
                emit_json({"ok": False, "error": f.to_dict()})
            raise typer.Exit(f.code) from None
        if json_out:
            emit_json({"ok": True, **out})
        else:
            typer.echo(out["url"])
        from .first_screen import tunnel_note
        if note := tunnel_note(out["url"]):   # the first screen's line (v3 D40)
            ui.note(note)
        if browser:
            import webbrowser
            webbrowser.open(out["url"])


def stop_ui(ui: Ui, *, json_out: bool = False) -> int:
    """`ui --stop`: stop this home's app (never a model), whichever command started it; exit 0, also when none runs."""
    from .. import board
    from .. import stack as lifecycle
    with ui.step("app") as s:
        said = lifecycle.stop_app(board.Box())
        s.detail = said
    st = lifecycle.read_state()
    if st.get("app"):
        st["app"] = {}
        lifecycle.write_state(st)
    if json_out:
        emit_json({"ok": True, "app": said})
    return 0


def start_ui(ui: Ui, port: int | None = None, replace: bool = False) -> dict:
    """The app's address, starting it detached first if no TT-Robotics app answers. The app of another home that
    answers is named and used, never doubled (v3 D38); `replace` stops it first (`stack.stop_other_apps`). A started
    app is recorded in `run/state.json` as `ui`'s: `demo down` leaves it running (Nate's QB2 test, finding 20), and
    `ui --stop` stops it."""
    from .. import board, config
    from .. import stack as lifecycle
    box = board.Box()
    host, default_port = config.backend_bind()
    now = lifecycle.app_status(box, host, default_port)
    if replace and now["elsewhere"]:
        for a in lifecycle.stop_other_apps(box):
            if a["stopped"]:
                ui.row("✓", f"stopped the app at {a['url']}", "success",
                       detail=f"{a.get('version') or 'TT-Robotics'} from {tilde(a['home'])}, pid {a['pid']} (models untouched)")
            else:
                raise Failure(f"Cannot stop the app at {a['url']}", detail=f"{a['why']} ({a['home']})",
                              consequence="Nothing was stopped or started.",
                              actions=[f"Stop it from its home: TT_ROBOTICS_HOME={a['home']} {prog()} demo down --keep-models"])
        now = lifecycle.app_status(box, host, default_port)
    if now["healthy"]:
        ui.row("○", f"app     {now['url']}  already running", "muted")
        return {"url": now["url"], "started": False, "pid": now["pid"], "home": str(config.HOME), "this_home": True}
    if now["elsewhere"]:
        a = now["elsewhere"][0]
        ui.row("!", f"app     {a['url']}  answers: {lifecycle.not_this_home(a)}", "warning")
        return {"url": a["url"], "started": False, "pid": a.get("pid"), "version": a.get("version"), "home": a["home"],
                "this_home": False}
    with ui.step("app") as s:
        try:
            info = lifecycle.start_app(box, host, port, default_port)
        except Failure as f:
            f.consequence = "The web UI was not started."
            f.actions = [a.replace(f"{prog()} demo up", f"{prog()} ui") for a in f.actions]
            raise
        s.detail = f"{info['url']} · log {tilde(config.LOGS_DIR / 'app.log')}"
    st = lifecycle.read_state()
    st["app"] = {"started_by_tt_robotics": True, "by": "ui", "pid": info["pid"], "port": info["port"], "url": info["url"]}
    lifecycle.write_state(st)
    if lifecycle.web_note():
        ui.say(lifecycle.web_note(), "warning")
    return {"url": info["url"], "started": True, "pid": info["pid"], "home": str(config.HOME), "this_home": True}
