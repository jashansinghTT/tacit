# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Helpers for the v3 acceptance suite: run `tt robotics …` as a person would, read the app's API, keep a record.

Settings (environment):
  QA_CLI      the command under test (default `tt robotics`; `tt-robotics` runs TT-Robotics without the forwarder)
  QA_TT       tt itself, for the `tt model list` comparison (default `tt`)
  QA_URL      the app whose /api/robotics is read (default http://127.0.0.1:8710)
  QA_STRICT   1: what would skip (a verb or route not landed, the app or a policy not answering) fails instead
  QA_EVIDENCE where each run's record goes (default ~/.local/state/tt-robotics-qa); never the repository
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shlex
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

import pytest

CLI = shlex.split(os.environ.get("QA_CLI", "tt robotics"))
TT = shlex.split(os.environ.get("QA_TT", "tt"))
BASE = os.environ.get("QA_URL", "http://127.0.0.1:8710").rstrip("/")
STRICT = os.environ.get("QA_STRICT") == "1"
HARDWARE_OWNER = os.environ.get("QA_HARDWARE_OWNER") == "1"
LOAD = os.environ.get("QA_LOAD") == "1"
EVIDENCE = Path(os.environ.get("QA_EVIDENCE") or Path.home() / ".local/state/tt-robotics-qa").expanduser()

# The shapes the contract pins (CONTRACT 2 and 4); a test fails on a missing key, not on an added one.
MODEL_ROW = {"id", "name", "role", "hardware", "runs_here", "cached", "verified", "source", "size_gb", "command"}
RUNNING_ROW = {"name", "model", "role", "group", "chips", "endpoint", "health", "why", "uptime_s", "container", "stack",
               "started_by", "bundle", "commands"}
HEALTH = {"ready", "busy", "starting", "down"}
INSTANCE = {"name", "model", "chips", "port", "state", "container", "why", "started_by_stack"}


def utc_stamp() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def not_landed(what: str):
    """A verb or route that is not on the build under test: skip, or fail under QA_STRICT."""
    msg = f"not landed: {what}"
    if STRICT:
        pytest.fail(msg, pytrace=False)
    pytest.skip(msg)


def unavailable(what: str):
    if STRICT:
        pytest.fail(what, pytrace=False)
    pytest.skip(what)


@dataclass
class Result:
    argv: list[str]
    code: int
    out: str
    err: str
    seconds: float

    @property
    def doc(self):
        """stdout as exactly one JSON document (CONTRACT 1: with --json, stdout holds one document and nothing else)."""
        text = self.out.strip()
        assert text, f"{shlex.join(self.argv)}: nothing on stdout (stderr: {self.err[-600:]})"
        dec = json.JSONDecoder()
        obj, end = dec.raw_decode(text)
        assert text[end:].strip() == "", f"{shlex.join(self.argv)}: more than one JSON document on stdout"
        return obj

    @property
    def text(self) -> str:
        return self.out + self.err


@dataclass
class Recorder:
    """What a test ran and saw, written to the run's folder as it happens."""
    name: str
    folder: Path
    lines: list[str] = field(default_factory=list)

    def note(self, text: str) -> None:
        self.lines.append(text)
        self.folder.mkdir(parents=True, exist_ok=True)
        with (self.folder / f"{self.name}.txt").open("a") as f:
            f.write(text.rstrip("\n") + "\n")


def run(args: list[str], *, rec: Recorder | None = None, timeout: float = 180, base: list[str] | None = None,
        stdin: str | None = None, env: dict | None = None) -> Result:
    """Run the CLI under test (or `base`) with args; stdin is not a terminal unless the caller wraps it."""
    argv = [*(CLI if base is None else base), *args]
    t0 = time.monotonic()
    p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout,
                       input=stdin, stdin=None if stdin is not None else subprocess.DEVNULL,
                       env={**os.environ, **(env or {})})
    r = Result(argv, p.returncode, p.stdout, p.stderr, round(time.monotonic() - t0, 2))
    if rec:
        rec.note(f"$ {shlex.join(argv)}    # {utc_stamp()}, exit {r.code}, {r.seconds} s\n{r.out}{r.err}")
    return r


def run_tty(command: str, answer: str, *, rec: Recorder | None = None, timeout: float = 120) -> Result:
    """Run a command line in a pseudo-terminal (util-linux `script`), typing `answer`."""
    if not shutil.which("script"):
        pytest.skip("util-linux `script` is not installed")
    argv = ["script", "-qec", command, "/dev/null"]
    t0 = time.monotonic()
    p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, input=answer)
    r = Result(argv, p.returncode, p.stdout, p.stderr, round(time.monotonic() - t0, 2))
    if rec:
        rec.note(f"$ {command}    # in a terminal, typed {answer!r}; {utc_stamp()}, exit {r.code}\n{r.out}{r.err}")
    return r


_HELP: dict[str, Result] = {}


def help_of(*verb: str) -> Result:
    key = " ".join(verb)
    if key not in _HELP:
        _HELP[key] = run([*verb, "--help"], timeout=120)
    return _HELP[key]


def has_verb(*verb: str) -> bool:
    r = help_of(*verb)
    return r.code == 0 and "No such command" not in r.text


def need_verb(*verb: str) -> None:
    if not has_verb(*verb):
        not_landed(f"`{shlex.join([*CLI, *verb])}`")


def docker_names() -> set[str]:
    p = subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True, timeout=30)
    return {n for n in p.stdout.split() if n}


def docker_chips(container: str) -> list[int]:
    """The chips a container was given: /dev/tenstorrent/N devices, else tt-model's devices label."""
    p = subprocess.run(["docker", "inspect", container], capture_output=True, text=True, timeout=30)
    if p.returncode != 0:
        return []
    info = json.loads(p.stdout)[0]
    chips = sorted({int(d["PathOnHost"].rsplit("/", 1)[-1]) for d in (info["HostConfig"].get("Devices") or [])
                    if d.get("PathOnHost", "").startswith("/dev/tenstorrent/") and d["PathOnHost"].rsplit("/", 1)[-1].isdigit()})
    if chips:
        return chips
    label = (info["Config"].get("Labels") or {}).get("org.tenstorrent.tt-model.devices", "")
    return sorted(int(x) for x in label.replace(" ", "").split(",") if x.isdigit())
