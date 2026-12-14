# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The robot verbs: `task`, `dataset`, `train`, `eval`, `export`, `deploy`, `sim` (CONTRACT 4).

Each verb uses the app's CLI client (`tt_robotics.cli.client`: `TT_ROBOTICS_URL`, else `$TT_ROBOTICS_HOME/run/app.json`,
else http://127.0.0.1:8710): it starts the job through the robot v2 API, follows the job's log on
stderr, and prints the result (with `--json`, stdout holds only the JSON). Failures are the client's
cards. `--detach` prints the job and returns at once. Ctrl-C stops following, not the job. Without
the app, `tt-robotics-sim` runs the same pipeline headless.

Exit codes: 0 ok, 1 error (or a task the expert cannot do), 2 usage, 7 unsupported (with the next step).
"""
from __future__ import annotations

import functools
import json
import math
import sys
from pathlib import Path

import typer

from .client import call, demo, run_verb, start
from .common import EXIT_ERROR, emit_json
from .ui import Failure, Ui

PANEL = "Robot (simulation)"
Z95 = 1.959963984540054


# ---------------------------------------------------------------------------------------- helpers

def _verb(fn):
    """Run a verb through the app's `run_verb`: a Failure becomes a card on stderr and its exit code."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        return run_verb(lambda: fn(*args, **kwargs), kwargs.get("json_out", False))
    return wrapper


def _start(path: str, body: dict, detach: bool, json_out: bool) -> tuple[dict, dict | None]:
    """POST a job and follow its log on stderr (unless detached; then --json prints the response)."""
    res, snap = start(path, Ui(), detach=detach, json=body)
    if detach and json_out:
        emit_json(res)
    return res, snap


def _wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p, z2 = k / n, Z95 * Z95
    den = 1 + z2 / n
    c = (p + z2 / (2 * n)) / den
    h = Z95 * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / den
    return (0.0 if k == 0 else max(0.0, c - h)), (1.0 if k == n else min(1.0, c + h))


def fmt_rate(r: dict | None) -> str:
    if not r:
        return "-"
    lo, hi = _wilson(r["k"], r["n"])
    return f"{r['k']}/{r['n']} = {100 * r['k'] / max(1, r['n']):.0f}% (95% CI {100 * lo:.1f}-{100 * hi:.1f})"


def _say(json_out: bool, text: str = "") -> None:
    print(text, file=sys.stderr if json_out else sys.stdout, flush=True)


def _opts(**kw) -> dict:
    return {k: v for k, v in kw.items() if v is not None}


# ---------------------------------------------------------------------------------------- verbs

def register(app: typer.Typer) -> None:
    task_app = typer.Typer(help="The task a skill's robot program becomes: scene, variation, splits.", no_args_is_help=True)
    dataset_app = typer.Typer(help="Demonstrations in simulation, written as LeRobot datasets.", no_args_is_help=True)
    sim_app = typer.Typer(help="The simulation environment bridge (for a remote GPU simulator).", no_args_is_help=True)
    app.add_typer(task_app, name="task", rich_help_panel=PANEL)
    app.add_typer(dataset_app, name="dataset", rich_help_panel=PANEL)
    app.add_typer(sim_app, name="sim", rich_help_panel=PANEL)
    JSON = typer.Option(False, "--json", help="Print only the JSON result on stdout.")
    DETACH = typer.Option(False, "--detach", help="Start the job and return; follow it with `logs`.")

    @task_app.command("init")
    @_verb
    def task_init(skill: str = typer.Argument(..., help="Skill id (sk_...)."),
                  out: Path = typer.Option(None, "--out", help="Also write the spec to this file."),
                  json_out: bool = JSON) -> None:
        """Save the skill's task spec (the defaults for its program) and print it."""
        spec = call("GET", f"/api/v2/robot/{skill}/task")
        spec = call("PUT", f"/api/v2/robot/{skill}/task", json=spec)
        ov = call("GET", f"/api/v2/robot/{skill}")
        if out:
            out.write_text(json.dumps(spec, indent=1) + "\n")
        if json_out:
            emit_json(spec)
            return
        s = ov["task"]["summary"]
        _say(False, f"Task     {skill} (hash {s['task_hash']})" + (f" -> {out}" if out else ""))
        _say(False, f"Program  {'; '.join(s['tasks'])}")
        _say(False, f"Scene    {', '.join(s['objects'])} -> {', '.join(s['bins']) or 'put back'}")
        _say(False, f"Spawn    x {s['spawn']['x']} y {s['spawn']['y']} · observation {s['observation']}")
        _say(False, "Splits   " + ", ".join(f"{k} {v['episodes']}" for k, v in s["splits"].items() if k != "train")
             + " episodes (seeds disjoint from training)")
        _say(False, f"Next: {demo(f'task check {skill}')}")

    @task_app.command("check")
    @_verb
    def task_check(skill: str = typer.Argument(..., help="Skill id."),
                   episodes: int = typer.Option(20, "--episodes", help="Episodes per split."),
                   json_out: bool = JSON) -> None:
        """Run the scripted expert on every split: the ceiling a policy can learn (exits 1 below 50% on train)."""
        _, snap = _start(f"/api/v2/robot/{skill}/task/check", {"episodes": episodes}, False, json_out)
        res = snap["result"]
        if json_out:
            emit_json(res)
        else:
            for name, r in res["splits"].items():
                _say(False, f"{name:<9} {fmt_rate(r)}")
            _say(False, "OK: the expert can do this task" if res["ok"] else f"Not learnable: {res['reason']}")
            if res["ok"]:
                _say(False, f"Next: {demo(f'dataset build {skill}')}")
        if not res["ok"]:
            raise typer.Exit(EXIT_ERROR)

    @dataset_app.command("build")
    @_verb
    def dataset_build(skill: str = typer.Argument(..., help="Skill id."),
                      preset: str = typer.Option(None, "--preset", help="quick (200 episodes) or realistic (1,000)."),
                      episodes: int = typer.Option(None, "--episodes"),
                      workers: int = typer.Option(None, "--workers", help="Simulation processes (at most 8)."),
                      seed: int = typer.Option(None, "--seed", help="Dataset seed (0-98): which train seeds."),
                      source: str = typer.Option(None, "--source", help="scripted (the expert in simulation), human "
                                                 "(generated from the expert's own motion) or mix (half each)."),
                      cameras: str = typer.Option(None, "--cameras", help="none (camera datasets come later)."),
                      detach: bool = DETACH, json_out: bool = JSON) -> None:
        """Generate demonstrations of the task's train split and write a validated LeRobot v3 dataset."""
        body = _opts(preset=preset, episodes=episodes, workers=workers, seed=seed, source=source,
                     cameras=None if cameras in (None, "none") else cameras.split(","))
        res, snap = _start(f"/api/v2/robot/{skill}/datasets", body, detach, json_out)
        if snap is None:
            return
        m = call("GET", f"/api/v2/robot/datasets/{res['dataset_id']}")
        if json_out:
            emit_json(m)
            return
        by = m.get("by_source") or {}
        _say(False, f"Dataset  {m['id']} · {m['kept']}/{m['episodes']} episodes kept · generator {fmt_rate(m['generator'])}"
                    + (f" · {', '.join(f'{g} {fmt_rate(r)}' for g, r in by.items())}" if m.get("source") != "scripted" else ""))
        _say(False, f"Frames   {m['frames']:,} ({m['robot_hours']} robot-hours) · {m['size_bytes'] / 1e6:.0f} MB · "
                    f"{', '.join(m['formats'])} · LeRobot {'validated' if m['lerobot_validated'] else 'NOT valid'}")
        _say(False, f"Path     {m['path']}")
        _say(False, f"Next: {demo(f'train {m['id']}')}")

    @dataset_app.command("inspect")
    @_verb
    def dataset_inspect(dataset: str = typer.Argument(..., help="Dataset id (ds_...)."), json_out: bool = JSON) -> None:
        """A dataset's manifest: episodes, generator success, frames, formats, validation."""
        m = call("GET", f"/api/v2/robot/datasets/{dataset}")
        if json_out:
            emit_json(m)
            return
        _say(False, f"{m['id']} ({m.get('status')}): {m.get('kept', '?')}/{m.get('episodes')} kept, "
                    f"{m.get('frames', 0):,} frames, task {m.get('task_hash')}")
        v = (m.get("validation") or {}).get("lerobot") or {}
        _say(False, f"LeRobot {v.get('version')}: {'valid' if v.get('ok') else 'not valid'} · {m.get('path')}")

    @app.command("train", rich_help_panel=PANEL)
    @_verb
    def train(dataset: str = typer.Argument(..., help="Dataset id (ds_...)."),
              steps: int = typer.Option(None, "--steps", help="Optimiser steps per seed (realistic: 20,000)."),
              seeds: int = typer.Option(None, "--seeds", help="Seeds trained in parallel (realistic: 3)."),
              preset: str = typer.Option(None, "--preset", help="quick or realistic."),
              policy: str = typer.Option(None, "--policy", help="bc-mlp or bc-mlp-noisy (gr00t: GPU host)."),
              device: str = typer.Option(None, "--device", help="cpu (tt:N comes later)."),
              batch: int = typer.Option(None, "--batch"),
              lr: float = typer.Option(None, "--lr"),
              val_every: int = typer.Option(None, "--val-every", help="Steps between validation losses."),
              sim_val_every: int = typer.Option(None, "--sim-val-every", help="Steps between checkpoints run in simulation."),
              sim_val_episodes: int = typer.Option(None, "--sim-val-episodes", help="Validation episodes per checkpoint."),
              dagger: int = typer.Option(None, "--dagger", help="DAgger rounds after training (0-10): the policy "
                                                                "drives, the expert labels, fine-tune. With noisy "
                                                                "perception it does not help yet (the best policy is kept)."),
              dagger_episodes: int = typer.Option(None, "--dagger-episodes", help="Policy rollouts per DAgger round "
                                                                                  "(default 200)."),
              dagger_steps: int = typer.Option(None, "--dagger-steps", help="Fine-tuning steps per DAgger round "
                                                                            "(default 5,000)."),
              detach: bool = DETACH, json_out: bool = JSON) -> None:
        """Train a policy on a dataset: episode-level validation, checkpoints chosen in simulation."""
        body = _opts(steps=steps, seeds=seeds, preset=preset, policy=policy, device=device, batch=batch, lr=lr,
                     val_every=val_every, sim_val_every=sim_val_every, sim_val_episodes=sim_val_episodes, dagger=dagger,
                     dagger_episodes=dagger_episodes, dagger_steps=dagger_steps)
        res, snap = _start(f"/api/v2/robot/datasets/{dataset}/train", body, detach, json_out)
        if snap is None:
            return
        run = call("GET", f"/api/v2/robot/runs/{res['run_id']}")
        if json_out:
            emit_json(run)
            return
        b = run.get("best") or {}
        _say(False, f"Policy   {run['policy']} · {run.get('params', 0) / 1e6:.2f} M params · {run['device']}")
        d = run.get("data") or {}
        _say(False, f"Data     {d.get('train_episodes')} train / {d.get('val_episodes')} validation episodes (split by episode)")
        for s in run.get("seeds_summary") or []:
            _say(False, f" seed {s['seed']}  loss {s['final_loss']:.4f}  val {s['final_val_loss']:.4f}  "
                        f"best step {s['best_step']}  sim-val {fmt_rate(s['best_sim_val'])}")
        for r in run.get("dagger") or []:
            _say(False, f" DAgger round {r['round']}: policy {fmt_rate(r['student_rollouts'])} on its rollouts · "
                        f"sim-val {fmt_rate(r['sim_val'])}")
        _say(False, f"Best     seed {b.get('seed')} @ step {b.get('step')}" + (f" (DAgger round {b['round']})" if b.get("round") else "")
                    + f" · sim-val {fmt_rate(b.get('sim_val'))}")
        _say(False, f"Run      {run['id']} · {', '.join(run.get('files') or [])}")
        _say(False, f"Next: {demo(f'eval {run['id']} --skill {run['skill_id']} --baseline scripted')}")

    @app.command("eval", rich_help_panel=PANEL)
    @_verb
    def evaluate(target: str = typer.Argument(..., help="Run id (tr_...) or scripted."),
                 skill: str = typer.Option(..., "--skill", help="Skill id whose task to evaluate on."),
                 split: str = typer.Option(None, "--split", help="Comma-separated: val, test-id, test-ood."),
                 episodes: int = typer.Option(None, "--episodes", help="Episodes per split (realistic: 100)."),
                 baseline: str = typer.Option(None, "--baseline", help="scripted or a run id, on the same seeds."),
                 workers: int = typer.Option(None, "--workers"),
                 preset: str = typer.Option(None, "--preset"),
                 detach: bool = DETACH, json_out: bool = JSON) -> None:
        """Evaluate on fixed test seeds: success with Wilson 95% intervals, paired against a baseline."""
        body = _opts(skill_id=skill, target=target, episodes=episodes, baseline=baseline, workers=workers, preset=preset,
                     splits=split.split(",") if split else None)
        res, snap = _start("/api/v2/robot/evals", body, detach, json_out)
        if snap is None:
            return
        ev = call("GET", f"/api/v2/robot/evals/{res['eval_id']}")
        if json_out:
            emit_json(ev)
            return
        _say(False, eval_table(ev))
        _say(False, f"Eval     {ev['id']} · eval.json · episodes.csv · simulation only")

    @app.command("export", rich_help_panel=PANEL)
    @_verb
    def export(source: str = typer.Argument(..., help="Dataset (ds_...), run (tr_..., --format onnx) or skill "
                                                     "(sk_...: the expert's own demonstration, no video)."),
               fmt: str = typer.Option("lerobot", "--format", help="lerobot (v3.0), lerobot-v21, mcap (ROS 2), "
                                                                   "onnx (a run) or npz."),
               out: Path = typer.Option(None, "--out", help="Download and unpack the files here."),
               detach: bool = DETACH, json_out: bool = JSON) -> None:
        """Write a dataset, a policy or the expert's demonstration in a format other tools load, validated."""
        res, snap = _start("/api/v2/robot/exports", {"source": source, "format": fmt}, detach, json_out)
        if snap is None:
            return
        ex = call("GET", f"/api/v2/robot/exports/{res['export_id']}")
        if out:
            _download(res["export_id"], out)
        if json_out:
            emit_json(ex)
            return
        total = sum(f["bytes"] for f in ex.get("files") or [])
        _say(False, f"Export   {ex['id']} · {ex['format']} · {len(ex.get('files') or [])} files, {total / 1e6:.1f} MB · "
                    f"{'valid' if (ex.get('validation') or {}).get('ok') else 'NOT valid'}" + (f" · {out}" if out else ""))

    @app.command("deploy", rich_help_panel=PANEL)
    @_verb
    def deploy(run: str = typer.Argument(None, help="Run id (tr_...) to serve."),
               port: int = typer.Option(None, "--port", help="Port of the policy server (default 21031)."),
               soak: str = typer.Option(None, "--soak", help="Then run closed-loop episodes against it, e.g. 30m."),
               status: bool = typer.Option(False, "--status", help="Show what is deployed."),
               stop: bool = typer.Option(False, "--stop", help="Stop the policy server TT-Robotics started."),
               json_out: bool = JSON) -> None:
        """Serve a policy on the CPU: health, parity with training, latency; optionally a soak test."""
        if status or stop:
            st = call("DELETE" if stop else "GET", "/api/v2/robot/deploy")
            if json_out:
                emit_json(st)
            elif not st:
                _say(False, "Nothing is deployed.")
            else:
                _deploy_lines(st, stopped=stop)
            return
        if not run:
            raise Failure("Name the run to deploy (tr_...), or use --status or --stop", code=2)
        minutes = _minutes(soak) if soak else None
        _start("/api/v2/robot/deploy", _opts(run_id=run, port=port), False, json_out)
        st = call("GET", "/api/v2/robot/deploy")
        if minutes:
            _, sj = _start("/api/v2/robot/deploy/soak", {"minutes": minutes}, False, json_out)
            st = {**st, "soak": sj["result"]}
        if json_out:
            emit_json(st)
            return
        _deploy_lines(st)

    @sim_app.command("serve")
    @_verb
    def sim_serve(skill: str = typer.Argument(..., help="Skill id (sk_...) whose task to serve."),
                  endpoint: str = typer.Option("tcp://127.0.0.1:5555", "--endpoint",
                                               help="Bind address; tcp://*:5555 accepts other hosts."),
                  quiet: bool = typer.Option(False, "--quiet", help="No banner.")) -> None:
        """Serve a skill's simulated episodes over ZeroMQ for a trainer or evaluator on another host."""
        server_mod = _bridge("server")
        spec = call("GET", f"/api/v2/robot/{skill}/task")
        srv = server_mod.BridgeServer(spec, endpoint)
        info = srv.env.info()
        if not quiet:
            Ui().say(f"Serving {skill} at {srv.endpoint} · task {info['task_hash']} · observation {info['observation']} "
                     f"· obs float32[{info['obs_dim']}], action float32[5] · Ctrl-C stops")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            srv.close()
        Ui().say(f"Stopped after {srv.requests} requests, {srv.errors} errors")

    @sim_app.command("check")
    @_verb
    def sim_check(endpoint: str = typer.Option(..., "--endpoint", help="tcp://host:5555"),
                  steps: int = typer.Option(50, "--steps"),
                  timeout: float = typer.Option(5.0, "--timeout", help="Seconds to wait for each reply."),
                  json_out: bool = JSON) -> None:
        """Check an environment bridge: protocol, shapes, finiteness, round trip, bytes per step."""
        client_mod = _bridge("client")
        try:
            r = client_mod.check(endpoint, steps=steps, timeout_s=timeout)
        except client_mod.BridgeTimeout as e:
            raise Failure(str(e), consequence="Nothing was checked.",
                          actions=[f"Start one: {demo('sim serve <skill> --endpoint tcp://*:5555')}"]) from None
        if json_out:
            emit_json(r)
        else:
            _say(False, f"Bridge   {r['endpoint']} · protocol {r['protocol']} · task {r['task_hash']} · {r['observation']}")
            _say(False, f"Shapes   obs {r['obs']} · state {r['state']} · action {r['action']}")
            _say(False, f"Steps    {r['steps']} · round trip p50 {r['round_trip_ms']['p50']:.2f} ms, "
                        f"p99 {r['round_trip_ms']['p99']:.2f} ms · {r['bytes_per_step']} bytes per step")
            _say(False, "OK" if r["ok"] else "Problems: " + "; ".join(r["problems"]))
        if not r["ok"]:
            raise typer.Exit(EXIT_ERROR)


def _bridge(part: str):
    """tt_robotics_sim.bridge.<part>, or exit 7 when pyzmq (the serve extra) is not installed."""
    import importlib
    import importlib.util

    if importlib.util.find_spec("zmq") is None:
        raise Failure("Not supported: the environment bridge needs pyzmq, which is not installed here",
                      actions=["Install TT-Robotics' robot extra (pyzmq), then run this again"], code=7)
    return importlib.import_module(f"tt_robotics_sim.bridge.{part}")


def _minutes(text: str) -> float:
    """'30m', '1h', '90s' or a bare number of minutes."""
    t = text.strip().lower()
    try:
        if t.endswith("h"):
            return float(t[:-1]) * 60
        if t.endswith("m"):
            return float(t[:-1])
        if t.endswith("s"):
            return float(t[:-1]) / 60
        return float(t)
    except ValueError:
        raise Failure(f"--soak takes a duration like 30m, 1h or 90s, not {text!r}", code=2) from None


def _deploy_lines(st: dict, stopped: bool = False) -> None:
    par, lat = st.get("parity") or {}, st.get("latency_ms") or {}
    state = "stopped" if stopped or not st.get("running", True) else ("healthy" if st.get("healthy") else "NOT healthy")
    backend = {"onnxruntime": "ONNX Runtime", "torch": "torch"}.get(st.get("backend") or "", "ONNX Runtime")
    _say(False, f"Deploy   {st.get('run_id')} at {st.get('url')} · {state} · CPU ({backend})")
    if st.get("note"):
        _say(False, f"Note     {st['note']}")
    if par:
        _say(False, f"Parity   max error {par.get('max_abs_err', 0):.1e} over {par.get('samples')} recorded observations "
                    f"(tolerance {par.get('tolerance', 0):.0e})")
    if lat:
        _say(False, f"Latency  p50 {lat.get('p50', 0):.2f} ms · p99 {lat.get('p99', 0):.2f} ms"
                    + (f" · ready in {st['ready_s']} s" if st.get("ready_s") else ""))
    sk = st.get("soak")
    if sk:
        sl = sk.get("latency_ms") or {}
        _say(False, f"Soak     {sk.get('seconds', 0) / 60:.1f} min · {sk.get('episodes')} episodes · success "
                    f"{fmt_rate(sk.get('success'))} · {sk.get('queries')} queries, {sk.get('errors')} errors, "
                    f"{sk.get('timeouts')} timeouts, {sk.get('fallbacks')} fallbacks · p50 {sl.get('p50', 0):.2f} ms, "
                    f"p99 {sl.get('p99', 0):.2f} ms")
    if not stopped and st.get("healthy"):
        _say(False, f"Stop: {demo('deploy --stop')}")


def eval_table(ev: dict) -> str:
    """Split, N, success, 95% CI, baseline, paired difference, McNemar p, top failure."""
    has_base = any(s.get("baseline") for s in ev.get("splits") or [])
    rows = [["Split", "N", "Success", "95% CI"] + (["Baseline", "Paired diff", "McNemar p"] if has_base else [])
            + ["Top failure"]]
    for s in ev.get("splits") or []:
        lo, hi = _wilson(s["k"], s["n"])
        row = [s["name"].replace("_", "-"), str(s["n"]), f"{s['k']} ({100 * s['rate']:.0f}%)", f"{100 * lo:.1f}-{100 * hi:.1f}"]
        if has_base:
            b, p = s.get("baseline"), s.get("paired")
            row += ([f"{b['k']}/{b['n']}", f"{100 * p['diff']:+.0f} pts",
                     "<0.001" if p["mcnemar_p"] < 0.001 else f"{p['mcnemar_p']:.3f}"] if b and p else ["-", "-", "-"])
        top = (s.get("top_reasons") or [None])[0]
        row.append(f"{top[0]} x{top[1]}" if top else "-")
        rows.append(row)
    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    return "\n".join("  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip() for r in rows)


def _download(art_id: str, out: Path) -> None:
    import io
    import zipfile

    data = call("GET", f"/api/v2/robot/artifacts/{art_id}/download", timeout=600.0)
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for name in z.namelist():
            dest = (out / name).resolve()
            if out.resolve() not in dest.parents and dest != out.resolve():
                raise Failure(f"Refusing to unpack {name} outside {out}")
        z.extractall(out)
