# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt-robotics serve`: the app (API and web UI) in the foreground.

`tt-robotics up` starts this detached; developers and systemd run it directly. While it runs,
`$TT_ROBOTICS_HOME/run/app.json` says where it listens, so the pipeline verbs and `tt-robotics status` find it.
"""
from __future__ import annotations

import errno
import json
import os
import socket
import time
from pathlib import Path

import typer

from .common import EXIT_ERROR, fail, frontend_tt


def port_free(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET6 if ":" in host else socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)   # as uvicorn does: TIME_WAIT is free
        try:
            s.bind((host, port))
        except OSError as e:
            if e.errno in (errno.EADDRINUSE, errno.EACCES):
                return False
            raise
    return True


def app_file() -> Path:
    from ..config import RUN_DIR
    return RUN_DIR / "app.json"


def write_app_file(host: str, port: int) -> dict:
    from .. import __version__
    from ..config import HOME, LOGS_DIR
    info = {"pid": os.getpid(), "host": host, "port": port, "url": f"http://{'127.0.0.1' if host in ('0.0.0.0', '') else host}:{port}",
            "home": str(HOME), "version": __version__, "started_at": time.time(), "log": str(LOGS_DIR / "app.log")}
    p = app_file()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.part")
    tmp.write_text(json.dumps(info, indent=2))
    tmp.replace(p)
    return info


def remove_app_file() -> None:
    """Remove app.json only if it is this process's (a newer app may have replaced it)."""
    p = app_file()
    try:
        if json.loads(p.read_text()).get("pid") == os.getpid():
            p.unlink()
    except (OSError, ValueError):
        pass


def register(app: typer.Typer) -> None:
    @app.command(rich_help_panel="The app and its models")
    def serve(
        port: int = typer.Option(None, "--port", "-p", help="Port to listen on (default: TT_ROBOTICS_PORT or 8710)."),
    ) -> None:
        """Run the app (API and web UI) in the foreground on 127.0.0.1. `tt-robotics up` runs this detached."""
        from ..config import backend_bind
        host, default_port = backend_bind()
        port = port or default_port
        if not port_free(host, port):
            fail(f"Port {port} on {host} is in use.",
                 f"Pick another: tt-robotics serve --port {port + 1}",
                 f"Or see what already runs there: {'tt tacit status' if frontend_tt() else 'tt-robotics status'}",
                 code=EXIT_ERROR)
        os.environ.setdefault("MUJOCO_GL", "egl")   # before anything imports mujoco
        import uvicorn

        from ..app import app as api
        write_app_file(host, port)
        # uvicorn re-raises SIGTERM once it has shut down, so `finally` would not run then: clean up on shutdown.
        api.router.on_shutdown.append(remove_app_file)
        try:
            uvicorn.run(api, host=host, port=port, ws_max_size=16 * 1024 * 1024, timeout_graceful_shutdown=5,
                        timeout_keep_alive=30, log_level=os.environ.get("TT_ROBOTICS_LOG", "info").lower())
        finally:
            remove_app_file()
