# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Shared pieces of the command line: version, hints, output streams and exit codes."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from typing import NoReturn

import typer

from .. import __version__

EXIT_OK, EXIT_ERROR, EXIT_USAGE, EXIT_UNSUPPORTED = 0, 1, 2, 7


def git_sha() -> str | None:
    """The commit this install came from: PEP 610 `direct_url.json` for a git install, else the checkout."""
    from importlib.metadata import PackageNotFoundError, distribution
    try:
        raw = distribution("tt-robotics").read_text("direct_url.json")
        commit = ((json.loads(raw) if raw else {}).get("vcs_info") or {}).get("commit_id")
        if commit:
            return commit[:7]
    except (PackageNotFoundError, ValueError):
        pass
    from ..config import ROOT
    if ROOT is None:
        return None
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=2)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    return out.stdout.strip() or None


def version_line() -> str:
    sha = git_sha()
    return f"tt-robotics {__version__}" + (f" ({sha})" if sha else "")


def frontend_tt() -> bool:
    """tt-cli's forwarder runs TT-Robotics with TT_ROBOTICS_FRONTEND=tt: hints then name `tt robotics` commands."""
    return os.environ.get("TT_ROBOTICS_FRONTEND") == "tt"


def prog() -> str:
    """The command as the user types it: `tt robotics` under tt, else `tt-robotics`."""
    return "tt robotics" if frontend_tt() else "tt-robotics"


REPO_URL = "https://github.com/jashansinghTT/tacit"


def doc_url(path: str) -> str:
    """A page of TT-Robotics' documentation as a link at this release's tag (`docs/POLICY-SERVER.md` -> its URL on
    GitHub): an installed TT-Robotics has no docs/ directory to point at."""
    return f"{REPO_URL}/blob/v{__version__}/{path}"


def start_hint() -> str:
    return f"{prog()} demo up"


def stop_hint() -> str:
    return f"{prog()} demo down"


def err(message: str, *hints: str) -> None:
    """A failure on stderr: what went wrong, then what to do (`→ ...`)."""
    typer.secho(message, err=True, fg=typer.colors.RED)
    for h in hints:
        typer.echo(f"→ {h}", err=True)


def fail(message: str, *hints: str, code: int = EXIT_ERROR) -> NoReturn:
    err(message, *hints)
    raise typer.Exit(code)


def emit_json(obj) -> None:
    """The only thing a `--json` command writes on stdout."""
    sys.stdout.write(json.dumps(obj, indent=2) + "\n")
    sys.stdout.flush()
