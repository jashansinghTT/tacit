# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt-robotics setup`: the MediaPipe models and the sample videos, fetched, checked and cut (assets.lock.json)."""
from __future__ import annotations

import typer

from .client import run_verb
from .common import emit_json
from .ui import Ui


def register(app: typer.Typer) -> None:
    @app.command(rich_help_panel="The app and its models")
    def setup(
        no_samples: bool = typer.Option(False, "--no-samples", help="Only the MediaPipe models."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Fetch the MediaPipe models and the sample videos, checked against their sha256 (resumes)."""
        from .. import assets
        ui = Ui()

        def go():
            out = assets.run(ui, samples=not no_samples)
            if out["credits"]:
                ui.say("Credits")
                for c in out["credits"]:
                    ui.note(f"{c['id']}: {c['credit']} · {c['license']}" + (f" · {c['source']}" if c.get("source") else ""))
            if json_out:
                emit_json({"ok": True, **out})
        run_verb(go, json_out)
