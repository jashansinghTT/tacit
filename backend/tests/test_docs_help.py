# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Every command's `--help` and its walkthrough in docs/robotics/ agree (DEVSTACK-687.2, v3 CONTRACT 1).

Each command has one reference section in one walkthrough, a heading `### \\`tt robotics PATH\\``, that quotes the
first paragraph of its help and lists every option it takes, no more and no fewer. Every `tt robotics …` command
line written anywhere in the user docs uses a command and options that exist. The reference app's own work verbs
(`demo skill …`, `demo run`, …) are named in demo.md with their help line; their options stay in `--help`. The guide
lists every top-level verb in the row of its help panel. The commands are read from the Typer app itself, so a new
option, a renamed one or a new command fails here until the docs say it.
"""
from __future__ import annotations

import importlib
import re
from pathlib import Path

import pytest
import typer.main

from tt_robotics.cli import PANELS, app

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs" / "robotics"
#: Docs whose command lines must be real: the walkthroughs, the README's table, the contribution guide, and the
#: reference app's overview and demo script.
USER_DOCS = sorted(DOCS.glob("*.md")) + [ROOT / p for p in ("README.md", "CONTRIBUTING.md", "docs/OVERVIEW.md",
                                                             "docs/DEMO.md")]
#: The reference app's verbs that get a full reference section in demo.md (start, stop, look); the rest of `demo` is
#: the app's own work, named in demo.md with its help line.
DEMO_LIFECYCLE = {"demo up", "demo down", "demo status", "demo open", "demo setup", "demo serve", "demo recipes",
                  "demo vision build"}
HELP_OPTS = {"--help", "-h"}

ROOT_CMD = typer.main.get_command(app)
_CLICK = importlib.import_module(type(ROOT_CMD).__mro__[2].__module__)   # typer's own click (typer._click.core)


def _ctx(cmd):
    return _CLICK.Context(cmd)


def _children(group) -> dict:
    return {n: group.get_command(_ctx(group), n) for n in group.list_commands(_ctx(group))}


def _commands(group=ROOT_CMD, path=()) -> dict[str, object]:
    """Every visible command, leaves and groups, by path (`dataset validate`)."""
    out = {}
    for name, cmd in _children(group).items():
        if cmd.hidden:
            continue
        out[" ".join((*path, name))] = cmd
        if hasattr(cmd, "commands"):
            out.update(_commands(cmd, (*path, name)))
    return out


COMMANDS = _commands()
LEAVES = {p: c for p, c in COMMANDS.items() if not hasattr(c, "commands")}
FULL = sorted(p for p in LEAVES if not p.startswith("demo ") or p in DEMO_LIFECYCLE)
APP_VERBS = sorted(p for p in LEAVES if p.startswith("demo ") and p not in DEMO_LIFECYCLE)


def _options(cmd) -> set[str]:
    return {o for p in cmd.params if p.param_type_name == "option"
            for o in (*p.opts, *p.secondary_opts)} - HELP_OPTS


def _first_paragraph(cmd) -> str:
    return " ".join((cmd.help or "").strip().split("\n\n")[0].split())


def _flat(text: str) -> str:
    return " ".join(text.split())


def _sections() -> dict[str, list[tuple[Path, str]]]:
    """`### \\`tt robotics PATH\\`` headings in docs/robotics/, each with the text up to the next heading."""
    found: dict[str, list[tuple[Path, str]]] = {}
    for doc in sorted(DOCS.glob("*.md")):
        lines = doc.read_text().splitlines()
        for i, line in enumerate(lines):
            m = re.fullmatch(r"### `tt robotics ([a-z][a-z -]*)`", line.strip())
            if not m:
                continue
            end = next((j for j in range(i + 1, len(lines)) if lines[j].startswith("#")), len(lines))
            found.setdefault(m.group(1), []).append((doc, "\n".join(lines[i + 1:end])))
    return found


SECTIONS = _sections()


def test_every_command_has_exactly_one_reference_section():
    missing = [p for p in FULL if p not in SECTIONS]
    twice = {p: [d.name for d, _ in s] for p, s in SECTIONS.items() if len(s) > 1}
    unknown = [p for p in SECTIONS if p not in FULL]
    assert not missing, f"no `### \\`tt robotics PATH\\`` section in docs/robotics/ for: {missing}"
    assert not twice, f"reference sections written twice: {twice}"
    assert not unknown, f"reference sections for commands that do not exist (or are not leaves): {unknown}"


@pytest.mark.parametrize("path", FULL)
def test_the_reference_section_agrees_with_help(path):
    if path not in SECTIONS:
        pytest.skip("no section (the test above fails)")
    doc, text = SECTIONS[path][0]
    cmd = LEAVES[path]
    assert _first_paragraph(cmd) in _flat(text), (
        f"{doc.name}, `tt robotics {path}`: quote its help's first paragraph:\n  {_first_paragraph(cmd)}")
    rows = [line for line in text.splitlines() if line.startswith("|")]
    documented = {o for row in rows for o in re.findall(r"`(-{1,2}[a-z0-9][a-z0-9-]*)", row.split("|")[1])}
    documented -= HELP_OPTS
    assert documented == _options(cmd), (
        f"{doc.name}, `tt robotics {path}`: options in --help but not in the table: "
        f"{sorted(_options(cmd) - documented)}; in the table but not in --help: {sorted(documented - _options(cmd))}")


def _code_spans(text: str):
    """Inline code and fenced code lines: where command lines are written."""
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            yield line
        else:
            yield from re.findall(r"`([^`]+)`", line)


_STOP = re.compile(r"^(#|\||;|&&|\|\||>|2>|\)|<<|·)")


def _invocations():
    """(doc, line, tokens after `tt robotics` / `tt-robotics`) for every command line in the user docs."""
    for doc in USER_DOCS:
        for span in _code_spans(doc.read_text()):
            for m in re.finditer(r"(?<![\w/-])(?:tt robotics|tt-robotics)((?:[ \t]+\S+)*)", span):
                tokens = []
                for tok in m.group(1).split():
                    if _STOP.match(tok):
                        break
                    tokens.append(tok)
                yield doc, span.strip(), tokens


def _resolve(tokens):
    """The command the tokens name (walking groups), and the flags given to it; None for prose or output."""
    cmd, flags = ROOT_CMD, []
    for i, tok in enumerate(tokens):
        if tok.startswith("-"):
            flags.append(tok.split("=")[0].rstrip(").,;:`"))   # "(… --restore)" or "`… --replace`" in output
        elif hasattr(cmd, "commands"):
            sub = cmd.get_command(_ctx(cmd), tok)
            if sub is None:
                return ("unknown", tok) if i == 0 and re.fullmatch(r"[a-z][a-z-]*", tok) else None
            if sub.hidden:
                return ("hidden", tok)
            cmd = sub
    return cmd, flags


def test_every_command_line_in_the_docs_is_real():
    wrong = []
    for doc, line, tokens in _invocations():
        if not tokens:
            continue
        got = _resolve(tokens)
        if got is None:
            continue
        if got[0] in ("unknown", "hidden"):
            why = "is not a command" if got[0] == "unknown" else "is an old name (a hidden alias)"
            wrong.append(f"{doc.name}: `{line}`: `{got[1]}` {why}")
            continue
        cmd, flags = got
        allowed = {o for p in cmd.params if p.param_type_name == "option" for o in (*p.opts, *p.secondary_opts)}
        allowed |= HELP_OPTS
        wrong += [f"{doc.name}: `{line}`: no option {f}" for f in flags if f not in allowed and f != "--"]
    assert not wrong, "\n".join(wrong)


def test_the_reference_app_verbs_are_named_with_their_help():
    text = (DOCS / "demo.md").read_text()
    rows = {m.group(1): _flat(line) for line in text.splitlines()
            for m in [re.match(r"\| `tt robotics ([a-z][a-z -]*?)`", line)] if m}
    missing = [p for p in APP_VERBS if p not in rows]
    differ = [p for p in APP_VERBS if p in rows and _first_paragraph(LEAVES[p]) not in rows[p]]
    assert not missing, f"demo.md does not name: {missing}"
    assert not differ, f"demo.md's line differs from --help for: {differ}"


def test_the_guide_lists_every_verb_in_its_panel():
    rows = {}
    for line in (DOCS / "GUIDE.md").read_text().splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) > 2 and cells[1] in PANELS:
            rows[cells[1]] = cells[2]
    assert set(rows) == set(PANELS), f"GUIDE.md's stage table rows: {sorted(rows)}; panels: {PANELS}"
    wrong = [f"{name} ({cmd.rich_help_panel})" for name, cmd in _children(ROOT_CMD).items()
             if not cmd.hidden and f"`{name}`" not in rows.get(cmd.rich_help_panel, "")]
    assert not wrong, f"GUIDE.md's stage table misses or misplaces: {wrong}"


def test_the_help_links_the_guide_at_this_release_not_a_checkout_path():
    """Nate's QB2 test, finding 20: messages cited docs/POLICY-SERVER.md, a path only a checkout has, and no help text
    linked the guide. The help ends with the guide's address at this release's tag."""
    from typer.testing import CliRunner

    from tt_robotics import __version__
    from tt_robotics.cli.common import doc_url

    out = CliRunner().invoke(app, ["--help"], env={"COLUMNS": "200"}).stdout
    assert f"https://github.com/jashansinghTT/tacit/blob/v{__version__}/docs/robotics/GUIDE.md" in out
    assert doc_url("docs/POLICY-SERVER.md").endswith(f"/v{__version__}/docs/POLICY-SERVER.md")
    for path in (ROOT / "backend" / "tt_robotics").rglob("*.py"):     # no card or hint names a checkout path
        for line in path.read_text().splitlines():
            if "actions=" in line or "next_step" in line:
                assert "docs/POLICY-SERVER.md" not in line.replace("doc_url('docs/POLICY-SERVER.md')", ""), (path, line)


def test_no_command_s_help_names_a_checkout_path():
    """Nate's QB2 test, finding 20: `spec --help` said "(docs/POLICY-SERVER.md)", a path only a checkout has (the
    test above reads only the cards' source lines). Every command's rendered help, epilog included, links a page at
    this release's tag instead."""
    from typer.testing import CliRunner

    runner, found = CliRunner(), []
    for path in ["", *sorted(COMMANDS)]:
        out = runner.invoke(app, [*path.split(), "--help"], env={"COLUMNS": "200"}).stdout
        found += [f"{path or 'tt-robotics'}: {m.group(0)}" for m in re.finditer(r"(?<![/\w.-])docs/[\w./-]+", out)]
    assert not found, found
    spec = runner.invoke(app, ["spec", "--help"], env={"COLUMNS": "200"}).stdout
    from tt_robotics.cli.common import doc_url
    assert f"The policy-server contract: {doc_url('docs/POLICY-SERVER.md')}" in spec
