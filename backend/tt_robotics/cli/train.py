# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`train`: train a tt_rsl_rl task on this box's chips (or on the CPU, the reference) and get a checkpoint.

Progress goes to stderr: the install steps the first time, then one live line (iteration, reward, time) on a terminal,
or a line every tenth of the run otherwise. With `--json`, stdout holds the run's record (TrainRun, CONTRACT 2).
Ctrl-C ends the run after the current iteration and keeps a checkpoint (exit 130); press it again to stop at once."""
from __future__ import annotations

import time
from pathlib import Path

import typer
from rich.text import Text

from .common import emit_json
from .common import prog as _prog
from .ui import GLYPH_DONE, GLYPH_FAIL, GLYPH_SKIP, Failure, Ui, elapsed, tilde

PANEL = "Train"
EXIT_STOPPED = 130



def _fmt_reward(r) -> str:
    return "–" if r is None else f"{r:.1f}"


class _Progress:
    """The run's progress on stderr: a live line on a terminal, else a line per tenth of the run."""

    def __init__(self, ui: Ui, total: int):
        self.ui, self.total, self.status, self.last_line = ui, total, None, 0.0
        self.step = max(1, total // 10)
        self.stopping = ""

    def __enter__(self):
        if self.ui.console.is_terminal:
            self.status = self.ui.console.status(Text("Starting the trainer…"), spinner="dots")
            self.status.__enter__()
        return self

    def __exit__(self, *exc):
        if self.status is not None:
            self.status.__exit__(*exc)

    def line(self, ev: dict) -> str:
        return (f"iteration {ev['iteration']}/{self.total} · reward {_fmt_reward(ev.get('reward'))} · "
                f"{elapsed(ev.get('elapsed_s') or 0.0)}{self.stopping}")

    def event(self, ev: dict) -> None:
        if ev.get("event") != "iteration":
            return
        if self.status is not None:
            self.status.update(Text(self.line(ev)))
        elif ev["iteration"] % self.step == 0 or ev["iteration"] == self.total or time.monotonic() - self.last_line > 30:
            self.last_line = time.monotonic()
            self.ui.note(self.line(ev))

    def stop(self, count: int) -> None:
        self.stopping = (" · stopping after this iteration (Ctrl-C again to stop now)" if count == 1 else
                         " · stopping now" if count == 2 else " · killed")
        msg = {1: "Stopping after this iteration and saving a checkpoint (Ctrl-C again to stop now)…",
               2: "Stopping now; the last saved checkpoint stays.", 3: "Killed the trainer."}.get(count, "")
        if self.status is not None:
            self.status.update(Text(msg))
        else:
            self.ui.note(msg)


def _list(json_out: bool) -> None:
    from ..robotics import train
    from ..robotics.train import tool

    st = tool.status()
    if json_out:
        emit_json({"tasks": [t.to_dict() for t in train.tasks()], "tool": st})
        return
    ui = Ui()
    typer.echo(f"Training tasks (tt_rsl_rl {tool.short()}, {st['repo']}):")
    width = max(len(t.name) for t in train.tasks()) + 2
    for t in train.tasks():
        size = (f"{t.num_envs} envs × {t.num_steps} steps × {t.iterations} iterations" if t.num_envs else
                "size and configuration from the server (--env tcp://HOST:5555)")
        typer.echo(f"  {t.name:<{width}}{t.title} · {size}")
        typer.echo(f"  {'':<{width}}trained: {t.reference}")
    have = [c for c, ok in st["components"].items() if ok]
    ui.note(f"installed: {', '.join(have) if have else 'nothing yet (the first run installs it)'} · {tilde(st['path'])}")
    ui.note(f"Train one: {_prog()} train cartpole   (on the CPU: --backend cpu)")


def _setup(task_name: str | None, backend: str, json_out: bool) -> None:
    from ..robotics import train
    from ..robotics.train import tool

    comps = {"base", *(("tt",) if backend == "tt" else ())}
    if task_name:
        comps |= set(train.task(task_name).needs)
    else:
        comps = set(tool.COMPONENTS)
    ui = Ui()
    t = tool.ensure(comps, ui)
    ui.say(f"tt_rsl_rl {tool.short()} is installed in {tilde(t.root)}")
    if json_out:
        emit_json(tool.status())


def _train(job: dict, out: Path | None, json_out: bool) -> int:
    from ..robotics import train
    from ..robotics.train import tool

    ui = Ui()
    p = train.plan(job, out=out)
    tool.ensure(p.components, ui)          # the first time: one line per install step, before the live line
    if p.endpoint:
        ui.say(f"Training the environment at {p.endpoint} on {p.where()}: {p.iterations} iterations, seed {p.seed} "
               "(its size and configuration come from the server)")
    else:
        ui.say(f"Training {p.task.name} on {p.where()}: {p.num_envs} envs × {p.num_steps} steps × {p.iterations} iterations, "
               f"seed {p.seed}")
    ui.note(f"run {p.id} · {tilde(p.out)}")
    t0 = time.monotonic()
    prog = _Progress(ui, p.iterations)
    with prog:
        rec = train.run(p, ui, on_event=prog.event, on_stop=prog.stop)
    secs = time.monotonic() - t0
    summary = f"{rec['iteration']}/{rec['iterations']} iterations · reward {_fmt_reward(rec['reward'])}"
    if rec["state"] == "done":
        ui.row(GLYPH_DONE, f"Trained {p.task.name}", "success", secs, summary)
    elif rec["state"] in ("stopped", "interrupted"):
        ui.row(GLYPH_SKIP, f"Stopped {p.task.name}", "warning", secs, summary)
    else:
        ui.row(GLYPH_FAIL, f"Training {p.task.name} failed", "error", secs, summary)
    if rec["checkpoint"]:
        ui.note(f"checkpoint  {tilde(rec['checkpoint'])}")
    ui.note(f"log         {tilde(rec['log'])}")
    if rec["state"] == "failed":
        err = rec.get("error") or {}
        ui.card(Failure(f"Training {p.task.name} failed", detail=err.get("message") or "", evidence=err.get("evidence") or "",
                        consequence="The last saved checkpoint, if any, is kept." if rec["checkpoint"] else "No checkpoint was saved.",
                        actions=[f"Read the log: less {tilde(rec['log'])}"], log_path=rec["log"]))
    if json_out:
        emit_json(rec)
    code = {"done": 0, "stopped": EXIT_STOPPED, "interrupted": EXIT_STOPPED}.get(rec["state"], 1)
    if code == 0 and any(m["state"] not in ("restored", "running") for m in rec.get("taken") or []):
        return 1                           # trained, but a model it stopped is not back (its card said so)
    return code


def _restore(json_out: bool) -> int:
    """`train --restore`: serve again what killed `--take-chips` runs stopped."""
    from ..robotics.train import take

    ui = Ui()
    recs = take.restore_pending(ui)
    left = take.pending()
    if not recs and not left:
        ui.say("Nothing to restore: every model a --take-chips run stopped is served again.")
    for rec in recs:
        if rec["state"] == "restored":
            ui.say(f"Run {rec['run']}: every model it stopped is served again", "success")
        else:
            ui.card(take.failure(rec))
    if json_out:
        emit_json({"ok": all(r["state"] == "restored" for r in recs), "restored": [r["run"] for r in recs if r["state"] == "restored"],
                   "records": recs, "pending": [r["run"] for r in left]})
    return 0 if all(r["state"] == "restored" for r in recs) else 1


def register(app: typer.Typer) -> None:
    @app.command("train", rich_help_panel=PANEL)
    def train_cmd(
        task: str = typer.Argument(None, help="The task to train (see --list): cartpole, pendulum, tracking12, g1-walk, remote."),
        list_tasks: bool = typer.Option(False, "--list", help="List the tasks and what a trained run looks like, then exit."),
        backend: str = typer.Option(None, "--backend", help="tt: PPO on Blackhole chips (default). cpu: upstream rsl_rl PPO on the "
                                                            "CPU, the reference."),
        chips: str = typer.Option(None, "--chips", help="Chips to train on, e.g. 3 or 2,3 (default: free chips)."),
        iterations: int = typer.Option(None, "--iterations", min=1, help="Training iterations (default: the task's)."),
        envs: int = typer.Option(None, "--envs", min=1, help="Environments simulated in parallel (default: the task's)."),
        seed: int = typer.Option(None, "--seed", min=0, help="Random seed (default 0)."),
        out: Path = typer.Option(None, "--out", help="Directory for checkpoints, metrics and the log (default: a new run "
                                                     "directory under the data directory)."),
        job_file: Path = typer.Option(None, "--job", help="Run a job file ({\"kind\": \"train\", \"inputs\": {\"task\": …, "
                                                          "\"config\": {…}}, \"target\": \"local\"}); options given here override it."),
        env: str = typer.Option(None, "--env", help="Train an environment served over tt_rsl_rl's bridge, e.g. Isaac Lab on a "
                                                     "GPU host: tcp://HOST:5555 (the remote task)."),
        take_chips: bool = typer.Option(False, "--take-chips", help="Stop the models served on --chips for the run and serve "
                                                                     "them again when it ends (same model, profile, chips, port)."),
        restore: bool = typer.Option(False, "--restore", help="Serve again the models a killed --take-chips run stopped, "
                                                              "then exit."),
        setup: bool = typer.Option(False, "--setup", help="Install tt_rsl_rl (what TASK needs, or everything) and exit."),
        json_out: bool = typer.Option(False, "--json", help="Print the run's record (TrainRun) as JSON on stdout."),
    ) -> None:
        """Train a task with tt_rsl_rl on this box's chips (or on the CPU) and save a checkpoint."""
        from ..robotics import train

        code = 0
        try:
            if list_tasks:
                _list(json_out)
                return
            if setup:
                _setup(task, backend or "tt", json_out)
                return
            if restore:
                code = _restore(json_out)
                if code:
                    raise typer.Exit(code)
                return
            if env and not task:
                task = "remote"
            if job_file is not None:
                job = train.read_job(job_file)
            elif task:
                job = train.job_from_options(task)
            else:
                raise Failure("Name a task to train", detail="For example: cartpole, pendulum, tracking12, g1-walk.",
                              actions=[f"{_prog()} train --list"], code=2)
            inputs = job.setdefault("inputs", {})
            if task:
                inputs["task"] = task
            cfg = inputs.setdefault("config", {})
            for k, v in (("backend", backend), ("chips", chips), ("iterations", iterations), ("envs", envs), ("seed", seed),
                         ("env", env), ("take_chips", take_chips or None)):
                if v is not None:
                    cfg[k] = v
            code = _train(job, out, json_out)
        except Failure as f:
            Ui().card(f)
            if json_out:
                emit_json({"ok": False, "error": f.to_dict()})
            raise typer.Exit(f.code) from None
        if code:
            raise typer.Exit(code)
