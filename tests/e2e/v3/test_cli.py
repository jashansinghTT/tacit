# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The command line's rules (CONTRACT 1, v3 D3): panels in the proposal's stage order, help for every verb, exit codes,
one JSON document with --json, the old top-level names as quiet aliases."""
from __future__ import annotations

import re

import pytest

import qa3

PANELS = ("Run", "Train", "Integrate", "Simulate", "Adapt", "Reference app")
VERBS = {"Run": ["list", "serve", "status", "stop", "logs"], "Train": ["train"], "Integrate": ["spec", "check", "bench"],
         "Simulate": ["sim"], "Adapt": ["dataset", "finetune"], "Reference app": ["demo", "ui", "home"]}


def panels(help_text: str) -> dict[str, list[str]]:
    """Panel title -> the verbs listed in it, in order, from Rich's boxed help."""
    out: dict[str, list[str]] = {}
    cur = None
    for line in help_text.splitlines():
        m = re.match(r"^╭─ (.+?) ─", line)
        if m:
            cur = m.group(1)
            out[cur] = []
            continue
        m = re.match(r"^│ (\S+)\s{2,}", line)
        if cur and m and not m.group(1).startswith("-"):
            out[cur].append(m.group(1))
    return out


@pytest.mark.row("675.1")
def test_help_shows_the_stages_in_order(rec):
    r = qa3.run(["--help"], rec=rec)
    assert r.code == 0
    got = panels(r.out)
    shown = [p for p in got if p in PANELS]
    assert shown == [p for p in PANELS if p in got], f"panels out of order: {list(got)}"
    for p in shown:
        assert got[p] == [v for v in VERBS[p] if v in got[p]], f"{p}: {got[p]} not in the order {VERBS[p]}"
    assert got.get("Run") == VERBS["Run"], f"Run panel: {got.get('Run')}"
    assert got.get("Reference app", [])[:2] == ["demo", "ui"]   # `home` joins them in round 2 (v3 D44)
    missing = [p for p in ("Train", "Integrate", "Simulate") if p not in got]
    if missing:
        qa3.not_landed(f"panels {missing} in `{' '.join(qa3.CLI)} --help` (merged on main; the build under test is older?)")


def test_every_listed_verb_has_its_own_help(rec):
    top = panels(qa3.help_of().out)
    verbs = [v for p, vs in top.items() if p in PANELS for v in vs]
    assert verbs
    for v in verbs:
        r = qa3.help_of(v)
        rec.note(f"$ {' '.join(qa3.CLI)} {v} --help -> exit {r.code}")
        assert r.code == 0, f"{v} --help: exit {r.code}\n{r.text[-800:]}"
        assert "Usage:" in r.out


def test_a_usage_error_exits_2(rec):
    r = qa3.run(["list", "--no-such-flag"], rec=rec)
    assert r.code == 2, r.text
    r = qa3.run(["no-such-verb"], rec=rec)
    assert r.code == 2, r.text


def test_version_is_quick(rec):
    r = qa3.run(["--version"], rec=rec)
    assert r.code == 0 and "tt-robotics" in r.out
    assert r.seconds < 5, f"--version took {r.seconds} s"


def test_an_old_top_level_name_says_its_new_name_once(rec):
    """v3 D3: `recipes` is now `demo recipes`; one line on stderr, none with --json."""
    r = qa3.run(["recipes"], rec=rec)
    assert r.code == 0, r.text[-800:]
    notes = [ln for ln in r.err.splitlines() if "is now" in ln]
    assert len(notes) == 1 and "demo recipes" in notes[0], r.err
    r = qa3.run(["recipes", "--json"], rec=rec)
    assert r.code == 0
    assert not [ln for ln in r.err.splitlines() if "is now" in ln], r.err
    assert r.doc
