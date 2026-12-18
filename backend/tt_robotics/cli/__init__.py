# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The `tt-robotics` command line; tt-cli's `tt robotics …` runs it unchanged (v3 D1, CONTRACT 1).

The top level is the robotics developer's group, in the order of the work (v3 D3): Run (`list`, `serve`,
`status`, `stop`, `logs`), Train, Integrate (`spec`, `check`, `bench`), Simulate, Adapt, then the reference app
(`demo …`) and the web UI (`ui`). Each module in MODULES adds its commands with `register(app)` and puts them in
its panel (`rich_help_panel`); this module owns the order of panels and verbs. Nothing heavy (FastAPI, OpenCV,
torch) is imported until a command runs, so `tt-robotics --version` stays fast. Progress goes to stderr; with
`--json`, stdout holds only the JSON result. Exit codes: 0 ok, 1 error, 2 usage, 7 unsupported.
"""
from __future__ import annotations

import importlib
import importlib.util
import inspect
import re

import typer
from typer.core import TyperGroup

from .common import doc_url

PANELS = ("Run", "Train", "Integrate", "Simulate", "Adapt", "Reference app")
ORDER = ("list", "serve", "status", "stop", "logs", "train", "spec", "check", "bench", "sim", "dataset", "finetune",
         "demo", "ui", "home")
#: One module per card (CONTRACT 1); a module that does not exist yet is skipped.
MODULES = ("run", "train", "policy", "simulate", "adapt", "demo")


class OrderedGroup(TyperGroup):
    """Lists commands by panel, then by ORDER (Typer lists commands before groups, whatever order they were added
    in, so the order cannot come from registration), and has an old top-level verb say its new name."""

    def list_commands(self, ctx) -> list[str]:
        def key(name: str) -> tuple[int, int]:
            panel = getattr(self.commands[name], "rich_help_panel", None)
            return (PANELS.index(panel) if panel in PANELS else len(PANELS),
                    ORDER.index(name) if name in ORDER else len(ORDER))
        return sorted(super().list_commands(ctx), key=key)

    def main(self, *args, prog_name=None, **kwargs):
        """Usage lines say `tt robotics` when tt's forwarder runs this (TT_ROBOTICS_FRONTEND=tt)."""
        if prog_name is None:
            from .common import frontend_tt
            prog_name = "tt robotics" if frontend_tt() else None
        return super().main(*args, prog_name=prog_name, **kwargs)

    def resolve_command(self, ctx, args):
        name, cmd, rest = super().resolve_command(ctx, args)
        if cmd is not None and cmd.hidden and ctx.parent is None:   # a hidden alias of the reference app's verb (v3 D3)
            from .. import _legacy
            from .common import prog
            _legacy.alias_notice(name, rest, prog())
        return name, cmd, rest


app = typer.Typer(
    name="tt-robotics",
    cls=OrderedGroup,
    help="Robot policies on Tenstorrent: serve them on this box's chips, check and benchmark them, train, simulate.",
    epilog=f"The guide, a walkthrough of every command: {doc_url('docs/robotics/GUIDE.md')}",
    no_args_is_help=False,   # no arguments: the first screen (v3 D40); --help is the full help
    add_completion=False,
    rich_markup_mode="rich",
    context_settings={"help_option_names": ["-h", "--help"]},
)


def _print_version(value: bool) -> None:
    if value:
        from .common import version_line
        typer.echo(version_line())
        raise typer.Exit()


@app.callback(invoke_without_command=True)
def _main(
    ctx: typer.Context,
    version: bool = typer.Option(False, "--version", "-V", callback=_print_version, is_eager=True,
                                 help="Print the version (and git commit) and exit."),
    json_out: bool = typer.Option(False, "--json", hidden=True, help="With no command: the first screen as JSON."),
) -> None:
    """Robot policies on Tenstorrent: serve them on this box's chips, check and benchmark them, train, simulate."""
    if ctx.invoked_subcommand is None:   # `tt robotics` alone: the first screen (cli/first_screen.py)
        from .first_screen import show
        show(json_out)
    elif json_out:
        from .common import prog
        raise typer.BadParameter(f"it goes after the command: {prog()} {ctx.invoked_subcommand} --json",
                                 param_hint="'--json'")


for _module in MODULES:
    if importlib.util.find_spec(f"{__name__}.{_module}") is not None:
        importlib.import_module(f"{__name__}.{_module}").register(app)


def _reflow(text: str | None) -> str | None:
    """A docstring with each paragraph on one line (blank lines between paragraphs stay). Typer keeps the hard line
    breaks after the first paragraph, so at 80 columns sentences broke in the middle (qa F6). A paragraph that is a
    list or has indented lines (an example) is kept as written, and so is anything after a \\f."""
    if not text:
        return text
    head, cut, tail = inspect.cleandoc(text).partition("\f")
    paragraphs = []
    for para in head.split("\n\n"):
        lines = para.split("\n")
        kept = para.startswith("\b") or any(re.match(r"\s|[-*•] |\d+[.)] |\$ ", ln) for ln in lines)
        paragraphs.append(para if kept else " ".join(ln.strip() for ln in lines))
    return "\n\n".join(paragraphs) + cut + tail


def _reflow_all(t: typer.Typer) -> None:
    from typer.models import DefaultPlaceholder

    def text(v):
        return v.value if isinstance(v, DefaultPlaceholder) else v
    for c in t.registered_commands:
        c.help = _reflow(c.help if c.help is not None else inspect.getdoc(c.callback) if c.callback else None)
    for g in t.registered_groups:
        sub = g.typer_instance
        cb = sub.registered_callback if sub else None
        doc = text(g.help) or (text(sub.info.help) if sub else None) or (inspect.getdoc(cb.callback) if cb and cb.callback else None)
        if doc:
            g.help = _reflow(doc)
        if sub:
            _reflow_all(sub)


_reflow_all(app)
