"""The robot verbs: `task`, `dataset`, `train`, `eval`, `export`, `deploy`, `sim` (CONTRACT 4).

Each verb is an HTTP client of the running app (`$TACIT_HOME/run/app.json`, else `TACIT_URL`, else
http://127.0.0.1:8710): it starts the job through the robot v2 API, follows the job's log on stderr,
and prints the result (with `--json`, stdout holds only the JSON). `--detach` prints the job and
returns at once. Ctrl-C stops following, not the job. Without the app, `tacit-sim` runs the same
pipeline headless.

Exit codes: 0 ok, 1 error (or a task the expert cannot do), 2 usage, 7 unsupported (with the next step).
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Any, NoReturn

import typer

from .common import EXIT_ERROR, EXIT_UNSUPPORTED, emit_json, err, fail, frontend_tt, start_hint

PANEL = "Robot (simulation)"
Z95 = 1.959963984540054


# ---------------------------------------------------------------------------------------- client

def app_url() -> str:
    """Where the app listens: its run file, then TACIT_URL, then the default port."""
    try:
        from ..config import RUN_DIR
        info = json.loads((RUN_DIR / "app.json").read_text())
        if info.get("url"):
            return str(info["url"]).rstrip("/")
    except (OSError, ValueError, ImportError):
        pass
    return os.environ.get("TACIT_URL", "http://127.0.0.1:8710").rstrip("/")


def _client():
    import httpx
    return httpx.Client(base_url=app_url(), timeout=30.0)


def _tt(cmd: str) -> str:
    return f"tt tacit {cmd}" if frontend_tt() else f"tacit {cmd}"


def _call(method: str, path: str, body: dict | None = None) -> Any:
    import httpx

    try:
        with _client() as c:
            r = c.request(method, path, json=body)
    except httpx.TransportError:
        fail(f"The Tacit app is not answering at {app_url()}.", f"Start it: {start_hint()}",
             f"Or point at it: TACIT_URL=http://host:port {_tt('...')}")
    if r.status_code < 400:
        return r.json()
    try:
        e = r.json().get("error") or {}
    except ValueError:
        e = {}
    msg = e.get("message") or f"HTTP {r.status_code}"
    if r.status_code == 501 or e.get("code") == "unsupported":
        fail(f"Unsupported: {msg}", f"Next: {(e.get('detail') or {}).get('next_step', '')}", code=EXIT_UNSUPPORTED)
    fail(msg, code=EXIT_ERROR)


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


def follow(job_id: str, quiet: bool = False, poll: float = 0.5) -> dict:
    """Print the job's log lines on stderr until it ends; return its final snapshot. Exits 1 on failure."""
    after = 0
    snap: dict = {}
    try:
        while True:
            page = _call("GET", f"/api/jobs/{job_id}/log?after={after}")
            for line in page.get("lines", []):
                if not quiet:
                    print(line["text"], file=sys.stderr, flush=True)
            after = page.get("next", after)
            snap = _call("GET", f"/api/jobs/{job_id}")
            if snap["status"] in ("done", "failed", "cancelled"):
                # Lines written between the two reads.
                for line in _call("GET", f"/api/jobs/{job_id}/log?after={after}").get("lines", []):
                    if not quiet:
                        print(line["text"], file=sys.stderr, flush=True)
                break
            time.sleep(poll)
    except KeyboardInterrupt:
        err(f"Stopped following; job {job_id} keeps running in the app.",
            f"Follow it again: {_tt(f'logs {job_id} --follow')}", f"Stop it: {_tt(f'cancel {job_id}')}")
        raise typer.Exit(130) from None
    if snap["status"] == "failed":
        _failure_card(snap)
    if snap["status"] == "cancelled":
        fail(f"Job {job_id} was cancelled.")
    return snap


def _failure_card(snap: dict) -> NoReturn:
    e = snap.get("error") or {}
    lines = [e.get("cause") or "The job failed."]
    for key in ("evidence", "consequence"):
        if e.get(key):
            lines.append(f"  {e[key]}")
    hints = [a.get("command") or a.get("label") for a in e.get("actions") or [] if a.get("command") or a.get("label")]
    if e.get("log_path"):
        hints.append(f"Full log: {e['log_path']}")
    fail("\n".join(lines), *hints)


def _start(path: str, body: dict, detach: bool, json_out: bool) -> tuple[dict, dict | None]:
    """POST a job; follow it unless detached. Returns (response, final snapshot or None)."""
    res = _call("POST", path, body)
    job_id = res["job_id"]
    if detach:
        snap = _call("GET", f"/api/jobs/{job_id}")
        if json_out:
            emit_json({**res, "job": snap})
        else:
            _say(False, f"Job      {job_id} ({snap.get('cli') or ''})")
            _say(False, f"Follow:  {_tt(f'logs {job_id} --follow')}")
        return res, None
    return res, follow(job_id, quiet=False)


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
    def task_init(skill: str = typer.Argument(..., help="Skill id (sk_...)."),
                  out: Path = typer.Option(None, "--out", help="Also write the spec to this file."),
                  json_out: bool = JSON) -> None:
        """Save the skill's task spec (the defaults for its program) and print it."""
        spec = _call("GET", f"/api/v2/robot/{skill}/task")
        spec = _call("PUT", f"/api/v2/robot/{skill}/task", spec)
        ov = _call("GET", f"/api/v2/robot/{skill}")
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
        _say(False, f"Next: {_tt(f'task check {skill}')}")

    @task_app.command("check")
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
                _say(False, f"Next: {_tt(f'dataset build {skill}')}")
        if not res["ok"]:
            raise typer.Exit(EXIT_ERROR)

    @dataset_app.command("build")
    def dataset_build(skill: str = typer.Argument(..., help="Skill id."),
                      preset: str = typer.Option(None, "--preset", help="quick (200 episodes) or realistic (1,000)."),
                      episodes: int = typer.Option(None, "--episodes"),
                      workers: int = typer.Option(None, "--workers", help="Simulation processes (at most 8)."),
                      seed: int = typer.Option(None, "--seed", help="Dataset seed (0-98): which train seeds."),
                      source: str = typer.Option(None, "--source", help="scripted (human and mix come later)."),
                      cameras: str = typer.Option(None, "--cameras", help="none (camera datasets come later)."),
                      detach: bool = DETACH, json_out: bool = JSON) -> None:
        """Generate demonstrations of the task's train split and write a validated LeRobot v3 dataset."""
        body = _opts(preset=preset, episodes=episodes, workers=workers, seed=seed, source=source,
                     cameras=None if cameras in (None, "none") else cameras.split(","))
        res, snap = _start(f"/api/v2/robot/{skill}/datasets", body, detach, json_out)
        if snap is None:
            return
        m = _call("GET", f"/api/v2/robot/datasets/{res['dataset_id']}")
        if json_out:
            emit_json(m)
            return
        _say(False, f"Dataset  {m['id']} · {m['kept']}/{m['episodes']} episodes kept · generator {fmt_rate(m['generator'])}")
        _say(False, f"Frames   {m['frames']:,} ({m['robot_hours']} robot-hours) · {m['size_bytes'] / 1e6:.0f} MB · "
                    f"{', '.join(m['formats'])} · LeRobot {'validated' if m['lerobot_validated'] else 'NOT valid'}")
        _say(False, f"Path     {m['path']}")
        _say(False, f"Next: {_tt(f'train {m['id']}')}")

    @dataset_app.command("inspect")
    def dataset_inspect(dataset: str = typer.Argument(..., help="Dataset id (ds_...)."), json_out: bool = JSON) -> None:
        """A dataset's manifest: episodes, generator success, frames, formats, validation."""
        m = _call("GET", f"/api/v2/robot/datasets/{dataset}")
        if json_out:
            emit_json(m)
            return
        _say(False, f"{m['id']} ({m.get('status')}): {m.get('kept', '?')}/{m.get('episodes')} kept, "
                    f"{m.get('frames', 0):,} frames, task {m.get('task_hash')}")
        v = (m.get("validation") or {}).get("lerobot") or {}
        _say(False, f"LeRobot {v.get('version')}: {'valid' if v.get('ok') else 'not valid'} · {m.get('path')}")

    @app.command("train", rich_help_panel=PANEL)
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
              detach: bool = DETACH, json_out: bool = JSON) -> None:
        """Train a policy on a dataset: episode-level validation, checkpoints chosen in simulation."""
        body = _opts(steps=steps, seeds=seeds, preset=preset, policy=policy, device=device, batch=batch, lr=lr,
                     val_every=val_every, sim_val_every=sim_val_every, sim_val_episodes=sim_val_episodes)
        res, snap = _start(f"/api/v2/robot/datasets/{dataset}/train", body, detach, json_out)
        if snap is None:
            return
        run = _call("GET", f"/api/v2/robot/runs/{res['run_id']}")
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
        _say(False, f"Best     seed {b.get('seed')} @ step {b.get('step')} · sim-val {fmt_rate(b.get('sim_val'))}")
        _say(False, f"Run      {run['id']} · {', '.join(run.get('files') or [])}")
        _say(False, f"Next: {_tt(f'eval {run['id']} --skill {run['skill_id']} --baseline scripted')}")

    @app.command("eval", rich_help_panel=PANEL)
    def evaluate(target: str = typer.Argument(..., help="Run id (tr_...) or scripted."),
                 skill: str = typer.Option(..., "--skill", help="Skill id whose task to evaluate on."),
                 split: str = typer.Option(None, "--split", help="Comma-separated: val, test-id (test-ood comes later)."),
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
        ev = _call("GET", f"/api/v2/robot/evals/{res['eval_id']}")
        if json_out:
            emit_json(ev)
            return
        _say(False, eval_table(ev))
        _say(False, f"Eval     {ev['id']} · eval.json · episodes.csv · simulation only")

    @app.command("export", rich_help_panel=PANEL)
    def export(source: str = typer.Argument(..., help="Dataset id (ds_...)."),
               fmt: str = typer.Option("lerobot", "--format", help="lerobot (v3.0), lerobot-v21 or npz."),
               out: Path = typer.Option(None, "--out", help="Download and unpack the files here."),
               detach: bool = DETACH, json_out: bool = JSON) -> None:
        """Write a dataset in a format other tools load, validated."""
        res, snap = _start("/api/v2/robot/exports", {"source": source, "format": fmt}, detach, json_out)
        if snap is None:
            return
        ex = _call("GET", f"/api/v2/robot/exports/{res['export_id']}")
        if out:
            _download(res["export_id"], out)
        if json_out:
            emit_json(ex)
            return
        total = sum(f["bytes"] for f in ex.get("files") or [])
        _say(False, f"Export   {ex['id']} · {ex['format']} · {len(ex.get('files') or [])} files, {total / 1e6:.1f} MB · "
                    f"{'valid' if (ex.get('validation') or {}).get('ok') else 'NOT valid'}" + (f" · {out}" if out else ""))

    @app.command("deploy", rich_help_panel=PANEL)
    def deploy(run: str = typer.Argument(None, help="Run id (tr_...) to serve."),
               port: int = typer.Option(None, "--port", help="Port of the policy server (default 21031)."),
               soak: str = typer.Option(None, "--soak", help="Then run closed-loop episodes against it, e.g. 30m."),
               status: bool = typer.Option(False, "--status", help="Show what is deployed."),
               stop: bool = typer.Option(False, "--stop", help="Stop the policy server Tacit started."),
               json_out: bool = JSON) -> None:
        """Serve a policy on the CPU: health, parity with training, latency; optionally a soak test."""
        if status or stop:
            st = _call("DELETE" if stop else "GET", "/api/v2/robot/deploy")
            if json_out:
                emit_json(st)
            elif not st:
                _say(False, "Nothing is deployed.")
            else:
                _deploy_lines(st, stopped=stop)
            return
        if not run:
            fail("Name the run to deploy (tr_...), or use --status or --stop.", code=2)
        minutes = _minutes(soak) if soak else None
        _start("/api/v2/robot/deploy", _opts(run_id=run, port=port), False, json_out)
        st = _call("GET", "/api/v2/robot/deploy")
        if minutes:
            _, sj = _start("/api/v2/robot/deploy/soak", {"minutes": minutes}, False, json_out)
            st = {**st, "soak": sj["result"]}
        if json_out:
            emit_json(st)
            return
        _deploy_lines(st)

    @sim_app.command("serve")
    def sim_serve() -> None:
        """Serve the MuJoCo environment over ZeroMQ for a remote trainer (not in this build yet)."""
        fail("Unsupported: the environment bridge is not in this build yet.",
             "Next: run the pipeline locally with tacit-sim run <program> --out <dir>", code=EXIT_UNSUPPORTED)

    @sim_app.command("check")
    def sim_check(endpoint: str = typer.Option(..., "--endpoint", help="tcp://host:5555")) -> None:
        """Check a remote environment server (not in this build yet)."""
        _ = endpoint
        fail("Unsupported: the environment bridge is not in this build yet.",
             "Next: run the pipeline locally with tacit-sim run <program> --out <dir>", code=EXIT_UNSUPPORTED)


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
        fail(f"--soak takes a duration like 30m, 1h or 90s, not {text!r}", code=2)


def _deploy_lines(st: dict, stopped: bool = False) -> None:
    par, lat = st.get("parity") or {}, st.get("latency_ms") or {}
    state = "stopped" if stopped or not st.get("running", True) else ("healthy" if st.get("healthy") else "NOT healthy")
    _say(False, f"Deploy   {st.get('run_id')} at {st.get('url')} · {state} · CPU (ONNX Runtime)")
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
        _say(False, f"Stop: {_tt('deploy --stop')}")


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

    with _client() as c:
        r = c.get(f"/api/v2/robot/artifacts/{art_id}/download", timeout=600.0)
    if r.status_code >= 400:
        fail(f"Download of {art_id} failed: HTTP {r.status_code}")
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        for name in z.namelist():
            dest = (out / name).resolve()
            if out.resolve() not in dest.parents and dest != out.resolve():
                fail(f"Refusing to unpack {name} outside {out}")
        z.extractall(out)
