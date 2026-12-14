# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The one place a `tt ...` command string is made (CONTRACT 2c, v3 D11).

Every `job.cli`, `stages[i].cli` and pipeline step `command` comes from `render`, `render_robotics` or
`render_tt`, so the command the UI shows is the command the CLI runs. Nobody else formats a `tt ...` string.

    render("train", "ds_8k2m", steps=20000, seeds=3)          # the reference app's verbs live under `demo`
    -> {"command": "tt robotics demo train ds_8k2m --steps 20000 --seeds 3",
        "argv": ["tt", "robotics", "demo", "train", "ds_8k2m", "--steps", "20000", "--seeds", "3"]}
    render_robotics("serve", "changh95/GR00T-N1.6-3B-p150", yes=True)
    -> {"command": "tt robotics serve changh95/GR00T-N1.6-3B-p150 --yes", ...}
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


#: The common path's short forms (v3 D41): a verb path here is written as its short form, the same command.
SHORT = {"skill ingest": "ingest"}


def render(verb: str, *args: Any, **opts: Any) -> dict:
    """`tt robotics demo <verb> <args> <--opts>`: a verb of the reference app. `verb` is a verb path with spaces
    ("skill ingest"); one with a short form (SHORT) is written short (`tt robotics demo ingest …`).

    Positionals are kept in order (None dropped). Options: `seeds=3` -> `--seeds 3`, `True` -> a bare
    flag, `None` and `False` dropped, lists joined by commas, `snake_case` -> `--kebab-case`."""
    return _out(_argv(["tt", "robotics", "demo", *SHORT.get(verb, verb).split()], args, opts))


def render_robotics(verb: str, *args: Any, **opts: Any) -> dict:
    """`tt robotics <verb> <args> <--opts>`: a verb of the robotics group itself (`list`, `serve`, `logs`, ...)."""
    return _out(_argv(["tt", "robotics", *verb.split()], args, opts))


def render_tt(*argv: Any, **opts: Any) -> dict:
    """Any other `tt` command (`tt serve ...`, `tt model logs ...`), same rules."""
    return _out(_argv(["tt"], argv, opts))


# ------------------------------------------------------------------------- the app's own commands
def skill_process(skill_id: str) -> dict:
    return render("skill process", skill_id)


def skill_verify(skill_id: str) -> dict:
    return render("skill verify", skill_id)


def audit_run(skill_id: str, video: str, worker: str | None = None) -> dict:
    return render("audit run", skill_id, video, worker=worker)


def logs(job_id: str, follow: bool = True) -> dict:
    return render_robotics("logs", job_id, follow=follow)   # a job's log is `tt robotics logs JOB`, whatever the job


def cancel(job_id: str) -> dict:
    return render("cancel", job_id)


def status() -> dict:
    return render_robotics("status")   # every model on the box, chips and health (the reference app's: `demo status`)


def setup() -> dict:
    return render("setup")


def first_steps(status: dict, video: str | None = None) -> list[dict]:
    """Three commands to try next, in stage order, from the `status --json` document (v3 D40): a robot policy
    serves → look at it, check it, measure it; none → see what can serve, serve one, then the reference app (start
    it, or with its models and app running, give it a video: `video`, else a placeholder). Each is a rendered
    command plus `why`; the first screen prints them and the web UI can show the same ones."""
    policy = next((m["name"] for m in status.get("models") or [] if m.get("role") == "policy"), None)
    if policy:
        steps = [(render_robotics("spec", policy), "what the policy takes and returns"),
                 (render_robotics("check", policy), "send it its demo request and check the answer"),
                 (render_robotics("bench", policy), "measure its latency")]
    else:
        free = status.get("free_chips")
        reference = any(m.get("stack") == "reference" for m in status.get("models") or [])
        steps = [(render_robotics("list"), "the robot policies this box can serve"),
                 (render_robotics("serve", "MODEL"), "serve one on a free chip" if free or free is None else
                  "serve one (no chip is free now: status shows what holds them)")]
        if reference and (status.get("app") or {}).get("running"):
            steps.append((render("ingest", video or "VIDEO"), "teach the reference app a skill from a video"))
        else:
            steps.append((render("up"), "the reference app: its models and the web UI"))
    return [{**r, "why": why} for r, why in steps]


# ------------------------------------------------------------------- run params → the CONTRACT 4 grammar
# For each verb a step runs: which of its API params (CONTRACT 3 names) are positionals, and which are
# flags (and the flag's name). `preview` uses it so an edited step shows the command it would run.
GRAMMAR = {
    "setup": {"args": [], "flags": {"no_samples": "no_samples"}},
    "skill ingest": {"args": ["video"], "flags": {"title": "title", "expert": "expert", "consent": "consent"}},
    "skill process": {"args": ["skill_id"], "flags": {}},
    "audit run": {"args": ["skill_id", "video"], "flags": {"worker": "worker"}},
    "task check": {"args": ["skill_id"], "flags": {"episodes": "episodes"}},
    "dataset build": {"args": ["skill_id"], "flags": {"preset": "preset", "episodes": "episodes", "workers": "workers", "seed": "seed",
                                                      "source": "source"}},
    "train": {"args": ["dataset_id"], "flags": {"steps": "steps", "seeds": "seeds", "preset": "preset", "policy": "policy",
                                                "device": "device", "batch": "batch", "lr": "lr", "val_every": "val_every",
                                                "sim_val_every": "sim_val_every", "sim_val_episodes": "sim_val_episodes",
                                                "dagger": "dagger", "dagger_episodes": "dagger_episodes", "dagger_steps": "dagger_steps"}},
    "eval": {"args": ["target"], "flags": {"skill_id": "skill", "splits": "split", "episodes": "episodes", "baseline": "baseline",
                                           "workers": "workers", "preset": "preset"}},
    "export": {"args": ["source"], "flags": {"format": "format"}},
    "deploy": {"args": ["run_id"], "flags": {"soak": "soak", "port": "port"}},
}
_VALUE = {"split": lambda v: [str(x).replace("_", "-") for x in (v if isinstance(v, (list, tuple)) else str(v).split(","))]}


def from_params(verb: str, params: dict, *, args: list | tuple = (), defaults: dict | None = None,
                keep: set | frozenset = frozenset()) -> dict:
    """The command `verb` runs with these API params. Positionals not in `params` come from `args` (the
    step's own command); a flag is shown when its param is in `keep` or differs from `defaults` (so the
    unedited params give the step's own command). `unrendered` names edited params the grammar has no
    flag for; `missing` names positionals nobody knows yet."""
    g = GRAMMAR[verb]
    defaults = defaults or {}
    pos = [params.get(n) if params.get(n) is not None else (args[i] if i < len(args) else None) for i, n in enumerate(g["args"])]
    opts = {}
    for name, flag in g["flags"].items():
        if params.get(name) is not None and (name in keep or name not in defaults or params[name] != defaults[name]):
            opts[flag] = _VALUE.get(flag, lambda v: v)(params[name])
    known = set(g["args"]) | set(g["flags"]) | {"skill_id"}
    missing = [n for n, v in zip(g["args"], pos) if v is None]
    out = render(verb, *pos, **opts) if not missing else {"command": None, "argv": None}
    out["unrendered"] = sorted(k for k in params if k not in known and params[k] != defaults.get(k))
    out["missing"] = missing
    return out
