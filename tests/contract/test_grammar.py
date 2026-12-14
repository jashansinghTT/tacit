# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""commands.GRAMMAR (the grammar the pipeline preview renders) must match the real `tt-robotics demo` verbs: every
verb exists under `demo`, takes that many positionals, and has every flag (the robot verbs come from cli/robot.py)."""
from __future__ import annotations

import pytest
import typer.main

from tt_robotics import commands
from tt_robotics.cli import app

def _leaves(cmd, path=()):
    """Every leaf command as (verb path, its click params). Typer vendors click, so this goes by duck type."""
    if hasattr(cmd, "commands"):
        for name, sub in cmd.commands.items():
            yield from _leaves(sub, path + (name,))
    else:
        yield " ".join(path), cmd.params


LEAVES = dict(_leaves(typer.main.get_command(app)))


@pytest.mark.parametrize("verb", sorted(commands.GRAMMAR))
def test_every_grammar_verb_exists_with_its_positionals(verb):
    assert f"demo {verb}" in LEAVES, f"tt-robotics demo {verb} does not exist"
    positionals = [p for p in LEAVES[f"demo {verb}"] if getattr(p, "param_type_name", "") == "argument"]
    n = len(commands.GRAMMAR[verb]["args"])
    assert len(positionals) >= n, f"tt-robotics demo {verb} takes {len(positionals)} positionals, the grammar {n}"


@pytest.mark.parametrize("verb,flag", sorted((v, f) for v, g in commands.GRAMMAR.items() for f in g["flags"].values()))
def test_every_grammar_flag_exists_in_the_cli(verb, flag):
    flags = {o for p in LEAVES.get(f"demo {verb}", []) for o in getattr(p, "opts", []) if o.startswith("--")}
    assert "--" + flag.replace("_", "-") in flags, f"tt-robotics demo {verb} has no --{flag.replace('_', '-')}"


def test_the_grammar_renders_only_verbs_a_step_runs():
    from tt_robotics import steps
    assert set(steps.STEP_VERBS.values()) == set(commands.GRAMMAR)


def test_rendered_commands_name_the_verbs_where_they_live():
    """`render` is the reference app's (`tt robotics demo …`); `render_robotics` the group's own (`tt robotics …`)."""
    assert commands.render("skill process", "sk_1")["argv"][:4] == ["tt", "robotics", "demo", "skill"]
    assert " ".join(commands.logs("job_1")["argv"][2:3]) in LEAVES   # `tt robotics logs JOB`, top level
    assert " ".join(commands.cancel("job_1")["argv"][2:4]) in LEAVES


def test_a_short_form_is_the_same_command_as_its_long_form():
    """v3 D41: `render` writes `skill ingest` as `demo ingest`; both must exist and take the same parameters."""
    for long, short in commands.SHORT.items():
        assert f"demo {short}" in LEAVES, f"tt-robotics demo {short} does not exist"
        assert [p.name for p in LEAVES[f"demo {short}"]] == [p.name for p in LEAVES[f"demo {long}"]]
        assert commands.render(long, "x")["argv"] == ["tt", "robotics", "demo", *short.split(), "x"]
