"""commands.GRAMMAR (the CONTRACT 4 grammar the pipeline preview renders) must match the real `tacit` CLI:
every verb exists, takes that many positionals, and has every flag. The robot verbs come from the robot
card's cli/robot.py; until that module is on main they are expected to fail (strict, so they must pass
the moment it lands)."""
from __future__ import annotations

import importlib.util

import pytest
import typer.main

from tacit import commands
from tacit.cli import app

ROBOT = {"task check", "dataset build", "train", "eval", "export", "deploy"}
NO_ROBOT_CLI = importlib.util.find_spec("tacit.cli.robot") is None


def _leaves(cmd, path=()):
    """Every leaf command as (verb path, its click params). Typer vendors click, so this goes by duck type."""
    if hasattr(cmd, "commands"):
        for name, sub in cmd.commands.items():
            yield from _leaves(sub, path + (name,))
    else:
        yield " ".join(path), cmd.params


LEAVES = dict(_leaves(typer.main.get_command(app)))


@pytest.mark.parametrize("verb", sorted(commands.GRAMMAR))
def test_every_grammar_verb_and_flag_exists_in_the_cli(verb, request):
    if verb in ROBOT and NO_ROBOT_CLI:
        request.applymarker(pytest.mark.xfail(reason="the robot card's cli/robot.py is not on main yet", strict=True))
    assert verb in LEAVES, f"tacit {verb} does not exist"
    params = LEAVES[verb]
    flags = {o for p in params for o in getattr(p, "opts", []) if o.startswith("--")}
    positionals = [p for p in params if getattr(p, "param_type_name", "") == "argument"]
    g = commands.GRAMMAR[verb]
    assert len(positionals) >= len(g["args"]), f"tacit {verb} takes {len(positionals)} positionals, the grammar {len(g['args'])}"
    for flag in g["flags"].values():
        assert "--" + flag.replace("_", "-") in flags, f"tacit {verb} has no --{flag.replace('_', '-')}"


def test_the_grammar_renders_only_verbs_a_step_runs():
    from tacit import steps
    assert set(steps.STEP_VERBS.values()) == set(commands.GRAMMAR)
