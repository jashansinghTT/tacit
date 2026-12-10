# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`sim`: run a policy in a simulator. `sim --checkpoint RUN` plays a checkpoint of `train` in its task's simulator,
measures it and films it (DEVSTACK-680.5); `sim --env tcp://HOST:5555` checks an environment served over tt_rsl_rl's
bridge, e.g. Isaac Lab on a GPU host (685.2). Progress on stderr; with `--json`, stdout holds the SimResult."""
from __future__ import annotations

from pathlib import Path

import typer

from .common import emit_json
from .ui import Failure, Ui, tilde

PANEL = "Simulate"


def _prog() -> str:
    from ..robotics.sim import _prog as prog
    return prog()


def _say_result(ui: Ui, r: dict) -> None:
    m = r.get("metrics") or {}
    if r["task"] == "g1-walk":
        ui.say(f"   velocity tracking error {m.get('lin_vel_error_m_s')} m/s, yaw rate {m.get('yaw_rate_error_rad_s')} rad/s, "
               f"{m.get('falls_per_robot_minute')} falls per robot-minute ({m.get('robots')} robots, {m.get('seconds')} s of commands)")
    else:
        ui.say(f"   {m.get('episodes')} episodes: return {m.get('mean_return')} on average "
               f"(min {m.get('min_return')}, max {m.get('max_return')}), length {m.get('mean_length')} of {m.get('steps_per_episode')} steps")
    if r.get("check"):
        c = r["check"]
        ui.say(f"   task check: {c['passed']}/{c['of']} — {c['rule']}")
    if r.get("video"):
        ui.note(f"video   {tilde(r['video'])}")
    ui.note(f"result  {tilde(Path(r['dir']) / 'result.json')}")


def _say_bridge(ui: Ui, r: dict) -> None:
    m = r.get("metrics") or {}
    rtt = m.get("round_trip_ms") or {}
    ui.say(f"   {m.get('num_envs')} environments, {m.get('num_actions')} actions, observation groups "
           + ", ".join(f"{g} {tuple(v)}" for g, v in (m.get("obs_shapes") or {}).items()))
    ui.say(f"   {m.get('steps')} random steps: round trip {rtt.get('median')} ms (p95 {rtt.get('p95')}), "
           f"{(m.get('bytes_per_step') or 0) / 1000:.1f} kB per step")
    cfg = ("an rsl_rl 5.x training configuration: ready for `train --env`" if m.get("agent_cfg_rsl_rl_5") else
           "a training configuration not in rsl_rl 5.x form (actor, critic, obs_groups): train needs that" if m.get("agent_cfg")
           else "no training configuration: train needs the server to send one")
    ui.say(f"   the server sent {cfg}")
    ui.note(f"result  {tilde(Path(r['dir']) / 'result.json')}")


def register(app: typer.Typer) -> None:
    @app.command("sim", rich_help_panel=PANEL)
    def sim_cmd(
        checkpoint: str = typer.Option(None, "--checkpoint", help="Play a checkpoint of `train`: a run id (tr_…), a run "
                                                                  "directory or a model_<iteration>.pt file."),
        env: str = typer.Option(None, "--env", help="Check an environment served over tt_rsl_rl's bridge (Isaac Lab on a GPU "
                                                     "host: tcp://HOST:5555): what it serves, random steps, the round trip."),
        steps: int = typer.Option(50, "--steps", min=1, help="--env: random steps to check."),
        task: str = typer.Option(None, "--task", help="The task of a checkpoint that is not in a run directory."),
        episodes: int = typer.Option(None, "--episodes", min=1, help="Episodes to measure (G1: robots; default 64)."),
        seed: int = typer.Option(0, "--seed", min=0, help="Seed of the measured episodes."),
        no_video: bool = typer.Option(False, "--no-video", help="Measure only; no video."),
        out: Path = typer.Option(None, "--out", help="Directory for the video and the result (default: a new one under the "
                                                     "data directory)."),
        json_out: bool = typer.Option(False, "--json", help="Print the result (SimResult) as JSON on stdout."),
    ) -> None:
        """Run a policy in a simulator: play a trained checkpoint, measure it and film it."""
        from ..robotics import sim, train
        from ..robotics.train import tool

        ui = Ui()
        try:
            if not checkpoint and not env:
                raise Failure("Name what to simulate", detail="A checkpoint of `train` (--checkpoint RUN), or an environment "
                              "served over tt_rsl_rl's bridge (--env tcp://HOST:5555).",
                              actions=[f"{_prog()} sim --checkpoint tr_…", f"{_prog()} train --list"], code=2)
            extra = train.task(sim.resolve_checkpoint(checkpoint, task)[1]).needs if checkpoint else ()
            tool.ensure({"base", "sim", *extra}, ui)  # the first time: one line per install step, before the spinner
            if env:
                with ui.step(f"Check the environment at {env}") as st:
                    r = sim.check_env(env, ui, steps=steps, seed=seed, out=out)
                    if r["state"] != "done":
                        err = r.get("error") or {}
                        raise Failure(f"The environment at {env} did not pass", detail=err.get("message") or "",
                                      evidence=err.get("evidence") or "",
                                      actions=["Is the server running there? tt_rsl_rl's scripts/isaac_env_server.py",
                                               f"Read the log: less {tilde(r['log'])}"], log_path=r["log"])
                    st.label = f"The environment at {env} answers"
                _say_bridge(ui, r)
                if json_out:
                    emit_json(r)
                return
            with ui.step("Play the checkpoint") as st:
                r = sim.play(checkpoint, ui, task_name=task, episodes=episodes, seed=seed, video=not no_video, out=out)
                st.label = f"Played {r['task']} ({Path(r['checkpoint']).name}) on {r['where']}"
                if r["state"] != "done":
                    err = r.get("error") or {}
                    raise Failure(f"Playing {r['task']} failed", detail=err.get("message") or "", evidence=err.get("evidence") or "",
                                  actions=[f"Read the log: less {tilde(r['log'])}"], log_path=r["log"])
            _say_result(ui, r)
        except Failure as f:
            ui.card(f)
            if json_out:
                emit_json({"ok": False, "error": f.to_dict()})
            raise typer.Exit(f.code) from None
        if json_out:
            emit_json(r)
