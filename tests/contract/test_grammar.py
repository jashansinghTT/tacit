"""commands.GRAMMAR (the CONTRACT 4 grammar the pipeline preview renders) must match the real `tacit` CLI:
every verb exists, takes that many positionals, and has every flag (the robot verbs come from the robot
card's cli/robot.py)."""
from __future__ import annotations

import pytest
import typer.main

from tacit import commands
from tacit.cli import app

def _leaves(cmd, path=()):
    """Every leaf command as (verb path, its click params). Typer vendors click, so this goes by duck type."""
    if hasattr(cmd, "commands"):
        for name, sub in cmd.commands.items():
            yield from _leaves(sub, path + (name,))
    else:
        yield " ".join(path), cmd.params


LEAVES = dict(_leaves(typer.main.get_command(app)))


# Flags of robot M2's verbs, rendered already; strict, so the test fails the moment they exist and this goes.
PENDING = {("train", "dagger"), ("train", "dagger_episodes"), ("train", "dagger_steps")}


@pytest.mark.parametrize("verb", sorted(commands.GRAMMAR))
def test_every_grammar_verb_exists_with_its_positionals(verb):
    assert verb in LEAVES, f"tacit {verb} does not exist"
    positionals = [p for p in LEAVES[verb] if getattr(p, "param_type_name", "") == "argument"]
    n = len(commands.GRAMMAR[verb]["args"])
    assert len(positionals) >= n, f"tacit {verb} takes {len(positionals)} positionals, the grammar {n}"


@pytest.mark.parametrize("verb,flag", sorted((v, f) for v, g in commands.GRAMMAR.items() for f in g["flags"].values()))
def test_every_grammar_flag_exists_in_the_cli(verb, flag, request):
    if (verb, flag) in PENDING:
        request.applymarker(pytest.mark.xfail(reason="robot M2's verbs are not on main yet", strict=True))
    flags = {o for p in LEAVES.get(verb, []) for o in getattr(p, "opts", []) if o.startswith("--")}
    assert "--" + flag.replace("_", "-") in flags, f"tacit {verb} has no --{flag.replace('_', '-')}"


def test_the_grammar_renders_only_verbs_a_step_runs():
    from tacit import steps
    assert set(steps.STEP_VERBS.values()) == set(commands.GRAMMAR)
