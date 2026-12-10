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

    @app.command("ui", rich_help_panel=PANEL)
    def ui_(
        port: int = typer.Option(None, "--port", help="Pin the app's port if it has to start (default: 8710, or the next free one)."),
        browser: bool = typer.Option(False, "--browser", help="Also try to open a browser on this machine."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """The web UI: start the app (in this home) if it is not running, then print its address."""
        ui = Ui()
        try:
            out = start_ui(ui, port)
        except Failure as f:
            ui.card(f)
            if json_out:
                emit_json({"ok": False, "error": f.to_dict()})
            raise typer.Exit(f.code) from None
        if json_out:
            emit_json({"ok": True, **out})
        else:
            typer.echo(out["url"])
        if out["url"].startswith(("http://127.0.0.1", "http://localhost")):
            p = out["url"].rsplit(":", 1)[1]
            ui.note(f"From another machine: ssh -L {p}:127.0.0.1:{p} <this box>, then open {out['url']}")
        if browser:
            import webbrowser
            webbrowser.open(out["url"])


def start_ui(ui: Ui, port: int | None = None) -> dict:
    """The app's address, starting it detached first if this home's app is not answering. A started app is
    recorded in `run/state.json` like `demo up` records it, so `demo down` stops it."""
    from .. import board, config
    from .. import stack as lifecycle
    box = board.Box()
    now = lifecycle.app_status(box)
    if now["healthy"]:
        ui.row("○", f"app     {now['url']}  already running", "muted")
        return {"url": now["url"], "started": False, "pid": now["pid"]}
    host, default_port = config.backend_bind()
    with ui.step("app") as s:
        try:
            info = lifecycle.start_app(box, host, port, default_port)
        except Failure as f:
            f.consequence = "The web UI was not started."
            f.actions = [a.replace(f"{prog()} demo up", f"{prog()} ui") for a in f.actions]
            raise
        s.detail = f"{info['url']} · log {tilde(config.LOGS_DIR / 'app.log')}"
    st = lifecycle.read_state()
    st["app"] = {"started_by_tt_robotics": True, "pid": info["pid"], "port": info["port"], "url": info["url"]}
    lifecycle.write_state(st)
    if lifecycle.web_note():
        ui.say(lifecycle.web_note(), "warning")
    return {"url": info["url"], "started": True, "pid": info["pid"]}
