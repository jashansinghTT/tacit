# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Terminal output in tt-cli's style, always on stderr (stdout is for `--json` results only).

One operation is one line: a spinner while it runs on a terminal, then `✓ label  12.3s` (or `✗`, or
`○` when skipped). A failure is a card: the cause, one line of evidence, the consequence and what to
try next, never a log dump.
"""
from __future__ import annotations

import contextlib
import os
import textwrap
import time
from dataclasses import dataclass, field
from typing import Iterator

from rich.box import ROUNDED
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.theme import Theme

THEME = Theme({"info": "cyan", "success": "green", "warning": "yellow", "error": "bold red", "muted": "dim",
               "accent": "color(99)"})
GLYPH_DONE, GLYPH_FAIL, GLYPH_SKIP, GLYPH_ACTIVE = "✓", "✗", "○", "◉"
ELAPSED_THRESHOLD_S = 0.8


def tilde(path) -> str:
    """A path with the home directory as `~`, for display."""
    s, home = str(path), os.path.expanduser("~")
    return "~" + s[len(home):] if s == home or s.startswith(home + "/") else s


def fill(text: str, width: int, first: str = "", rest: str | None = None, keep: tuple[str, ...] = ()) -> str:
    """Prose as lines of at most `width` columns, broken between words, the way a card's text is: the first line
    starts with `first`, the others with `rest` (default: spaces as wide as `first`), so they hang under the text.
    Printed as one line, a note longer than the terminal is broken wherever its edge falls, mid-word. A word longer
    than a line (a path, a URL) stays whole, a bundle id is never split at its hyphens, and a phrase in `keep` (a
    command to copy) is never split at all: it moves to the next line whole."""
    for k in keep:
        text = text.replace(k, k.replace(" ", "\0"))
    return textwrap.fill(text, width=max(width, 1), initial_indent=first,
                         subsequent_indent=" " * len(first) if rest is None else rest,
                         break_long_words=False, break_on_hyphens=False).replace("\0", " ")


def elapsed(seconds: float) -> str:
    if seconds < 60:
        return f"{seconds:.1f}s"
    m, s = divmod(int(round(seconds)), 60)
    return f"{m}m {s:02d}s" if m < 60 else f"{m // 60}h {m % 60:02d}m"


@dataclass
class Failure(Exception):
    """A failure to show as a card and exit 1 (`cause` is the title)."""
    cause: str
    detail: str = ""
    evidence: str = ""
    consequence: str = ""
    actions: list[str] = field(default_factory=list)
    log_path: str | None = None
    code: int = 1          # the exit code (7: unsupported, with the next step)

    def __str__(self) -> str:
        return self.cause

    def to_dict(self) -> dict:
        return {"cause": self.cause, "detail": self.detail, "evidence": self.evidence, "consequence": self.consequence,
                "actions": [{"label": a, "kind": "command"} for a in self.actions], "log_path": self.log_path}


class Step:
    def __init__(self, label: str):
        self.label = label
        self.detail = ""
        self.skipped = False

    def skip(self, reason: str = "") -> None:
        self.skipped = True
        self.detail = reason


class Ui:
    def __init__(self, console: Console | None = None):
        self.console = console or Console(stderr=True, theme=THEME, highlight=False, soft_wrap=True)   # rows never hard-wrap

    def row(self, glyph: str, label: str, style: str, secs: float | None = None, detail: str = "") -> None:
        line = Text()
        line.append(f" {glyph} ", style=style)
        line.append(label)
        if detail:
            line.append(f"  {detail}", style="muted")
        if secs is not None and secs >= ELAPSED_THRESHOLD_S:
            line.append(f"  {elapsed(secs)}", style="muted")
        self.console.print(line)

    def note(self, text: str, wrap: bool = False, keep: tuple[str, ...] = ()) -> None:
        """A muted line under a row, as it is; with `wrap`, prose wrapped between words to the terminal's width (and
        the phrases in `keep` never split: see `fill`)."""
        self.console.print(Text(fill(text, self.console.width, "   ", keep=keep) if wrap else f"   {text}", style="muted"))

    def say(self, text: str, style: str | None = None, wrap: bool = False, keep: tuple[str, ...] = ()) -> None:
        """One line, as it is; with `wrap`, prose wrapped between words to the terminal's width, the later lines
        indented two spaces (under the text after a `! ` or `→ `), and the phrases in `keep` never split."""
        self.console.print(Text(fill(text, self.console.width, rest="  ", keep=keep) if wrap else text, style=style or ""))

    @contextlib.contextmanager
    def step(self, label: str) -> Iterator[Step]:
        st = Step(label)
        t0 = time.monotonic()
        spin = self.console.status(Text(f"{label}…"), spinner="dots") if self.console.is_terminal else contextlib.nullcontext()
        try:
            with spin:
                yield st
        except BaseException:
            self.row(GLYPH_FAIL, st.label, "error", time.monotonic() - t0, st.detail)
            raise
        if st.skipped:
            self.row(GLYPH_SKIP, st.label, "muted", None, st.detail)
        else:
            self.row(GLYPH_DONE, st.label, "success", time.monotonic() - t0, st.detail)

    def card(self, f: Failure) -> None:
        body = Text()
        lines: list[tuple[str, str]] = []
        if f.detail:
            lines.append((f.detail, ""))
        if f.evidence:
            lines.append((f.evidence, "muted"))
        if f.consequence:
            lines.append((f.consequence, "warning"))
        for a in f.actions:
            lines.append((f"→ {a}", "info"))
        if f.log_path:
            lines.append((f"Log: {f.log_path}", "muted"))
        for i, (text, style) in enumerate(lines):
            if i:
                body.append("\n")
            body.append(text, style=style)
        self.console.print(Panel(body, title=Text(f"{GLYPH_FAIL} {f.cause}", style="error"), title_align="left", box=ROUNDED,
                                 border_style="error", padding=(1, 2), expand=False), soft_wrap=False)   # wrap inside the card
