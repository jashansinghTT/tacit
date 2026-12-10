# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The `tt-robotics` command line. tt-cli forwards `tt tacit <verb> ...` here (CONTRACT 4).

Each module adds its commands with `register(app)`. Nothing heavy (FastAPI, OpenCV, torch) is
imported until a command runs, so `tt-robotics --version` and `tt-robotics recipes --json` stay fast. The
pipeline verbs are HTTP clients of the running app; progress goes to stderr, and with `--json`
stdout holds only the JSON result. Exit codes: 0 ok, 1 error, 2 usage, 7 unsupported.
"""
from __future__ import annotations

import importlib.util

import typer

app = typer.Typer(
    name="tt-robotics",
    help="Teach a robot by showing it: TT-Robotics' pipeline on this box.",
    no_args_is_help=True,
    add_completion=False,
    rich_markup_mode="rich",
    context_settings={"help_option_names": ["-h", "--help"]},
)


def _print_version(value: bool) -> None:
    if value:
        from .common import version_line
        typer.echo(version_line())
        raise typer.Exit()


@app.callback()
def _main(
    version: bool = typer.Option(False, "--version", "-V", callback=_print_version, is_eager=True,
                                 help="Print the version (and git commit) and exit."),
) -> None:
    """Teach a robot by showing it: TT-Robotics' pipeline on this box."""


from . import serve, setup, stack, verbs, vision  # noqa: E402

serve.register(app)
setup.register(app)
stack.register(app)
vision.register(app)
verbs.register(app)

# The robot card's verbs (task, dataset, train, eval, export, deploy, sim) live in cli/robot.py.
if importlib.util.find_spec(f"{__name__}.robot") is not None:
    from . import robot  # noqa: E402

    robot.register(app)

# The Integrate stage (spec, check, bench) lives in cli/policy.py.
from . import policy  # noqa: E402

policy.register(app)
