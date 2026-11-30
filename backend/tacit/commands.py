"""The one place a `tt ...` command string is made (CONTRACT 2c).

Every `job.cli`, `stages[i].cli` and pipeline step `command` comes from `render` or `render_tt`, so
the command the UI shows is the command the CLI runs. Nobody else formats a `tt ...` string.

    render("train", "ds_8k2m", steps=20000, seeds=3)
    -> {"command": "tt tacit train ds_8k2m --steps 20000 --seeds 3",
        "argv": ["tt", "tacit", "train", "ds_8k2m", "--steps", "20000", "--seeds", "3"]}
"""
from __future__ import annotations

import shlex
from typing import Any


def _value(v: Any) -> str:
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def _argv(words: list[str], args: tuple, opts: dict) -> list[str]:
    argv = list(words)
    argv += [_value(a) for a in args if a is not None]
    for name, v in opts.items():
        if v is None or v is False:
            continue
        flag = "--" + name.replace("_", "-")
        if v is True:
            argv.append(flag)
        elif isinstance(v, (list, tuple)):
            argv += [flag, ",".join(_value(x) for x in v)]
        else:
            argv += [flag, _value(v)]
    return argv


def _out(argv: list[str]) -> dict:
    return {"command": shlex.join(argv), "argv": argv}


def render(verb: str, *args: Any, **opts: Any) -> dict:
    """`tt tacit <verb> <args> <--opts>`. `verb` is a CONTRACT 4 verb path with spaces ("skill ingest").

    Positionals are kept in order (None dropped). Options: `seeds=3` -> `--seeds 3`, `True` -> a bare
    flag, `None` and `False` dropped, lists joined by commas, `snake_case` -> `--kebab-case`."""
    return _out(_argv(["tt", "tacit", *verb.split()], args, opts))


def render_tt(*argv: Any, **opts: Any) -> dict:
    """Any other `tt` command (`tt serve ...`, `tt model logs ...`, `tt launch tacit`), same rules."""
    return _out(_argv(["tt"], argv, opts))


# ------------------------------------------------------------------------- the app's own commands
def skill_process(skill_id: str) -> dict:
    return render("skill process", skill_id)


def skill_verify(skill_id: str) -> dict:
    return render("skill verify", skill_id)


def audit_run(skill_id: str, video: str, worker: str | None = None) -> dict:
    return render("audit run", skill_id, video, worker=worker)


def logs(job_id: str, follow: bool = True) -> dict:
    return render("logs", job_id, follow=follow)


def cancel(job_id: str) -> dict:
    return render("cancel", job_id)


def status() -> dict:
    return render("status")


def setup() -> dict:
    return render("setup")
