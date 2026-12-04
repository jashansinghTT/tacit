# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt-robotics-sim`: the robot pipeline without the TT-Robotics app (headless runs, CI, `tt tacit … --local`).

    tt-robotics-sim task init sort2.json --out task.json
    tt-robotics-sim task check task.json
    tt-robotics-sim dataset build task.json --out ds/ [--preset realistic] [--episodes 1000]
    tt-robotics-sim train ds/ --out run/ [--steps 20000] [--seeds 3]
    tt-robotics-sim eval run/best.pt --task task.json --split test-id --baseline scripted --out ev/
    tt-robotics-sim export ds/ --format lerobot-v21 --out v21/
    tt-robotics-sim run sort2.json --out pipe/ [--preset realistic]      every stage, one table

Progress goes to stderr; with `--json` stdout holds only the JSON result. Exit codes follow
tt-cli: 0 ok, 1 error, 2 usage, 7 unsupported (with the next step).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

EXIT_OK, EXIT_ERROR, EXIT_USAGE, EXIT_UNSUPPORTED = 0, 1, 2, 7
EXPORT_FORMATS = ("lerobot", "lerobot-v21", "gr00t", "mcap", "onnx", "npz")   # gr00t: exit 7 for now


class Usage(Exception):
    pass


# ---------------------------------------------------------------------------------------- output

class Progress:
    """One updating line on a terminal, a line per 10% otherwise. Always stderr."""

    def __init__(self, label: str, quiet: bool = False):
        self.label, self.quiet = label, quiet
        self.tty = sys.stderr.isatty()
        self.last_bucket = -1

    def update(self, done: int, total: int, extra: str = "") -> None:
        if self.quiet:
            return
        text = f"{self.label} {done}/{total}{('  ' + extra) if extra else ''}"
        if self.tty:
            sys.stderr.write("\r\033[K" + text)
            if done >= total:
                sys.stderr.write("\n")
            sys.stderr.flush()
        else:
            bucket = (10 * done) // max(1, total)
            if bucket != self.last_bucket or done >= total:
                self.last_bucket = bucket
                print(text, file=sys.stderr, flush=True)

    def line(self, text: str) -> None:
        if not self.quiet:
            if self.tty:
                sys.stderr.write("\r\033[K")
            print(text, file=sys.stderr, flush=True)


def _say(args, text: str) -> None:
    """Human output: stdout normally, stderr when stdout is reserved for --json."""
    print(text, file=sys.stderr if args.json else sys.stdout, flush=True)


def _emit_json(args, obj) -> None:
    if args.json:
        print(json.dumps(obj, indent=1, default=str))


def _pct(r: dict) -> str:
    from .stats import fmt_rate
    return fmt_rate(r)


# ---------------------------------------------------------------------------------------- helpers

def _load_program(path: str):
    p = Path(path)
    if not p.is_file():          # a name like `sort2` is an example (a directory named so is not a program)
        ex = Path(__file__).resolve().parents[1] / "examples" / f"{path}.json"
        if ex.exists():
            p = ex
        else:
            raise Usage(f"{path}: no such program file (or example name)")
    data = json.loads(p.read_text())
    if isinstance(data, dict) and "program" in data:
        return data          # already a task spec
    return data


def _load_task(path: str) -> dict:
    from .task import default_spec, validate

    data = _load_program(path)
    return validate(data) if isinstance(data, dict) else default_spec(data)


def _splits(text: str) -> list[str]:
    return [s.strip().replace("-", "_") for s in text.split(",") if s.strip()]


def _workers(n: int | None, default: int = 6) -> int:
    return max(1, min(n or default, os.cpu_count() or 2))


# ---------------------------------------------------------------------------------------- commands

def cmd_task_init(args) -> int:
    from .task import default_spec, save, summary

    data = _load_program(args.program)
    spec = data if isinstance(data, dict) else default_spec(data, args.skill_id)
    path = save(spec, args.out)
    s = summary(json.loads(Path(path).read_text()))
    _emit_json(args, {"path": str(path), **s})
    if not args.json:
        _say(args, f"Task     {path}  (hash {s['task_hash']})")
        _say(args, f"Program  {'; '.join(s['tasks'])}")
        _say(args, f"Scene    {', '.join(s['objects'])} -> {', '.join(s['bins']) or 'put back'}")
        _say(args, f"Splits   train seeds from {s['splits']['train']:,}; " + ", ".join(
            f"{k} {v['episodes']} from {v['first_seed']:,}" for k, v in s["splits"].items() if k != "train"))
        _say(args, f"Next: tt-robotics-sim task check {path}")
    return EXIT_OK


def cmd_task_check(args) -> int:
    from .task import check

    spec = _load_task(args.task)
    prog = Progress("expert", args.json)
    res = check(spec, episodes=args.episodes, workers=_workers(args.workers, 4),
                on_episode=lambda d, n, r: prog.update(d, n))
    _emit_json(args, res)
    if not args.json:
        for name, r in res["splits"].items():
            _say(args, f"{name:<9} {_pct(r)}")
        _say(args, "OK: the expert can do this task" if res["ok"] else f"Not learnable: {res['reason']}")
    return EXIT_OK if res["ok"] else EXIT_ERROR


def cmd_dataset_build(args) -> int:
    from .dataset import build
    from .presets import preset

    spec = _load_task(args.task)
    n = args.episodes or preset(args.preset)["dataset"]["episodes"]
    prog = Progress("episodes", args.json)
    ok = {"n": 0}

    def on_episode(done, total, success):
        ok["n"] += success
        prog.update(done, total, f"{100 * ok['n'] / max(1, done):.0f}% kept")

    human = None
    if args.source != "scripted":
        if not args.skill_dir:
            raise ValueError(f"--source {args.source} needs --skill-dir: a processed skill's directory "
                             "(skill.json, tracks.json, twin.json)")
        from .mimic import source_from_skill
        sk_dir = Path(args.skill_dir)
        files = {f: json.loads((sk_dir / f"{f}.json").read_text()) if (sk_dir / f"{f}.json").exists() else None
                 for f in ("skill", "tracks", "twin")}
        if not files["skill"] or not files["twin"]:
            raise ValueError(f"{sk_dir} needs skill.json and twin.json (process the video first)")
        human = source_from_skill(files["skill"], files["tracks"], files["twin"], spec["program"])
    m = build(spec, args.out, episodes=n, seed=args.seed, workers=_workers(args.workers),
              source=args.source, on_episode=on_episode, human=human)
    _emit_json(args, m)
    if not args.json:
        by = m.get("by_source") or {}
        _say(args, f"Dataset  {m['id']} · {m['kept']}/{m['episodes']} episodes kept · generator {_pct(m['generator'])}"
                   + ("" if len(by) < 2 and args.source == "scripted" else
                      " (" + ", ".join(f"{g} {_pct(r)}" for g, r in by.items()) + ")"))
        _say(args, f"Frames   {m['frames']:,} ({m['robot_hours']} robot-hours) · {m['size_bytes'] / 1e6:.1f} MB · "
                   f"{', '.join(m['formats'])} · LeRobot {'validated' if m['lerobot_validated'] else 'NOT valid'}")
        _say(args, f"Path     {m['path']}  ({m['seconds']} s)")
        _say(args, f"Next: tt-robotics-sim train {m['path']} --out <run dir>")
    return EXIT_OK if m["lerobot_validated"] else EXIT_ERROR


def cmd_dataset_inspect(args) -> int:
    from .dataset import inspect

    m = inspect(args.dataset, validate_lerobot=args.validate)
    _emit_json(args, m)
    if not args.json:
        _say(args, f"{m['id']}: {m['kept']}/{m['episodes']} kept, {m['frames']:,} frames, task {m['task_hash']}, "
                   f"{', '.join(m['formats'])}")
        v = m["validation"]["lerobot"]
        _say(args, f"LeRobot {v.get('version')}: {'valid' if v.get('ok') else 'INVALID'}"
                   + ("" if v.get("ok") else "\n  " + "\n  ".join(v.get("errors") or [])))
    return EXIT_OK if m["lerobot_validated"] else EXIT_ERROR


def _train_config(args):
    from .presets import preset
    from .train import TrainConfig

    p = preset(args.preset)["train"]
    seeds = args.seeds or p["seeds"]
    return TrainConfig(policy=args.policy, steps=args.steps or p["steps"], batch=args.batch, lr=args.lr,
                       seeds=tuple(range(seeds)), device=args.device, val_every=args.val_every,
                       sim_val_every=p["sim_val_every"] if args.sim_val_every is None else args.sim_val_every,
                       sim_val_episodes=p["sim_val_episodes"] if args.sim_val_episodes is None else args.sim_val_episodes,
                       sim_val_workers=args.sim_val_workers, threads=args.threads, dagger=getattr(args, "dagger", 0) or 0)


def _run_train(args, dataset_dir, out_dir, cfg, quiet=False):
    from .train import train

    last: dict[int, dict] = {}
    sv: dict[int, str] = {}
    t0 = time.time()
    tty = sys.stderr.isatty() and not quiet
    every = max(1000, cfg.steps // 10)
    printed = {"bucket": 0}

    def on_event(e):
        if e["type"] == "metrics":
            last[e["seed"]] = e
            if e.get("sim_val_n"):
                sv[e["seed"]] = f"{e['sim_val_k']}/{e['sim_val_n']}"
            # Without a terminal: one line each time the slowest seed passes another tenth.
            slowest = min(r["step"] for r in last.values()) if len(last) == len(cfg.seeds) else 0
            due = slowest // every > printed["bucket"] or slowest == cfg.steps
            if due:
                printed["bucket"] = slowest // every + (1 if slowest == cfg.steps else 0)
            if not quiet and (tty or due):
                line = "  ".join(f"seed {s} {r['step']}/{cfg.steps} loss {r['loss']:.4f}"
                                 + (f" sim-val {sv[s]}" if s in sv else "") for s, r in sorted(last.items()))
                if tty:
                    sys.stderr.write("\r\033[K" + line[: os.get_terminal_size(2).columns - 1])
                    sys.stderr.flush()
                else:
                    print(f"{line}  {time.time() - t0:.0f}s", file=sys.stderr, flush=True)

    s = train(dataset_dir, out_dir, cfg, on_event=on_event, resume=getattr(args, "resume", False))
    if tty:
        sys.stderr.write("\n")
    return s


def cmd_train(args) -> int:
    cfg = _train_config(args)
    s = _run_train(args, args.dataset, args.out, cfg, quiet=args.json)
    _emit_json(args, s)
    if not args.json:
        b = s["best"]
        _say(args, f"Policy   {s['policy']} · {s['params'] / 1e6:.2f} M params · obs {s['observation']}")
        _say(args, f"Data     {s['data']['train_episodes']} train / {s['data']['val_episodes']} validation "
                   f"episodes (split by episode)")
        for seed in s["seeds"]:
            bs = seed["best_sim_val"]
            _say(args, f" seed {seed['seed']}  loss {seed['final_loss']:.4f}  val {seed['final_val_loss']:.4f}  "
                       f"best step {seed['best_step']}" + (f"  sim-val {bs['k']}/{bs['n']}" if bs else ""))
        _say(args, f"Best     seed {b['seed']} @ step {b['step']}" + (f" · sim-val {_pct(b['sim_val'])}" if b["sim_val"] else ""))
        _say(args, f"Run      {args.out} · {', '.join(s['files'])} · {s['seconds']} s")
        _say(args, f"Next: tt-robotics-sim eval {Path(args.out) / 'best.pt'} --task <task.json> --baseline scripted")
    return EXIT_OK


def cmd_eval(args) -> int:
    from .evaluate import evaluate, table
    from .presets import preset

    spec = _load_task(args.task)
    p = preset(args.preset)["eval"]
    splits = _splits(args.split) if args.split else p["splits"]
    target = args.target
    if Path(target).is_dir() and (Path(target) / "best.pt").exists():
        target = str(Path(target) / "best.pt")
    prog = Progress("episodes", args.json)
    res = evaluate(spec, target, splits=splits, episodes=args.episodes or p["episodes"], workers=_workers(args.workers),
                   baseline=args.baseline, out_dir=args.out, on_episode=lambda d, n, r: prog.update(d, n))
    body = {k: v for k, v in res.items() if k != "episodes"}
    _emit_json(args, body)
    if not args.json:
        _say(args, table(res))
        _say(args, f"Eval     {res['seconds']} s on {res['workers']} workers"
                   + (f" · {args.out}/eval.json, episodes.csv" if args.out else "") + " · simulation only")
    return EXIT_OK


def cmd_export(args) -> int:
    from .exports import export

    res = export(args.source, args.format, args.out)
    _emit_json(args, res)
    if not args.json:
        _say(args, f"Export   {args.format} -> {args.out} ({len(res['files'])} files) · "
                   f"{'valid' if res['validation']['ok'] else 'INVALID'}")
        for t in res.get("topics") or []:
            _say(args, f"  {t['topic']:<24} {t['type']:<32} {t['messages']:>9,} messages")
    return EXIT_OK if res["validation"]["ok"] else EXIT_ERROR


def cmd_sim_serve(args) -> int:
    from .bridge.server import BridgeServer

    srv = BridgeServer(_load_task(args.task), args.endpoint)
    info = srv.env.info()
    _say(args, f"Serving  {srv.endpoint} · task {info['task_hash']} · observation {info['observation']} · "
               f"obs float32[{info['obs_dim']}], action float32[5] · Ctrl-C stops")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.close()
    _say(args, f"Stopped  {srv.requests} requests, {srv.errors} errors")
    return EXIT_OK


def cmd_sim_check(args) -> int:
    from .bridge.client import BridgeTimeout, check

    try:
        r = check(args.endpoint, steps=args.steps, timeout_s=args.timeout)
    except BridgeTimeout as e:
        print(f"error: {e}", file=sys.stderr)
        return EXIT_ERROR
    _emit_json(args, r)
    if not args.json:
        _say(args, f"Bridge   {r['endpoint']} · protocol {r['protocol']} · task {r['task_hash']} · {r['observation']}")
        _say(args, f"Shapes   obs {r['obs']} · state {r['state']} · action {r['action']}")
        _say(args, f"Steps    {r['steps']} · round trip p50 {r['round_trip_ms']['p50']:.2f} ms, p99 "
                   f"{r['round_trip_ms']['p99']:.2f} ms · {r['bytes_per_step']} bytes per step")
        _say(args, "OK" if r["ok"] else "Problems: " + "; ".join(r["problems"]))
    return EXIT_OK if r["ok"] else EXIT_ERROR


def cmd_run(args) -> int:
    """Every stage of the pipeline on one program, timed: the M1 end-to-end check."""
    from .dataset import build
    from .evaluate import evaluate, table
    from .presets import preset
    from .task import check, default_spec, save, task_hash

    p = preset(args.preset)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    data = _load_program(args.program)
    spec = data if isinstance(data, dict) else default_spec(data)
    stages = []
    t_all = time.time()

    def stage(name, fn):
        t = time.time()
        _say(args, f"== {name}")
        r = fn()
        stages.append({"stage": name, "seconds": round(time.time() - t, 1), "load": round(os.getloadavg()[0], 1)})
        return r

    save(spec, out / "task.json")
    prog = Progress("  ", args.json)
    chk = stage("task check", lambda: check(spec, episodes=20, workers=_workers(args.workers, 4),
                                            on_episode=lambda d, n, r: prog.update(d, n)))
    if not chk["ok"]:
        _say(args, f"Not learnable: {chk['reason']}")
        return EXIT_ERROR
    ds = stage("dataset", lambda: build(spec, out / "dataset", episodes=p["dataset"]["episodes"],
                                        workers=_workers(args.workers), on_episode=lambda d, n, s: prog.update(d, n)))
    targs = argparse.Namespace(policy=None, steps=None, batch=512, lr=1e-3, seeds=None, device="cpu",
                               val_every=1000, sim_val_every=None, sim_val_episodes=None, sim_val_workers=2,
                               threads=2, preset=args.preset)
    tr = stage("train", lambda: _run_train(args, out / "dataset", out / "run", _train_config(targs), quiet=args.json))
    ev = stage("eval", lambda: evaluate(spec, str(out / "run" / "best.pt"), splits=p["eval"]["splits"],
                                        episodes=p["eval"]["episodes"], workers=_workers(args.workers),
                                        baseline="scripted", out_dir=out / "eval",
                                        on_episode=lambda d, n, r: prog.update(d, n)))
    total = round(time.time() - t_all, 1)
    summary = {"preset": args.preset, "task_hash": task_hash(spec), "program": spec["program"],
               "check": chk["splits"], "dataset": {k: ds[k] for k in ("id", "episodes", "kept", "generator", "frames",
                                                                     "robot_hours", "size_bytes", "lerobot_validated")},
               "train": {"best": tr["best"], "seeds": tr["seeds"], "steps": tr["steps"]},
               "eval": {k: v for k, v in ev.items() if k != "episodes"}, "stages": stages, "seconds": total,
               "cpu_count": os.cpu_count()}
    (out / "run_summary.json").write_text(json.dumps(summary, indent=1, default=str) + "\n")
    _emit_json(args, summary)
    if not args.json:
        _say(args, "")
        _say(args, f"{'Stage':<11} {'Time':>8}  Key number")
        keys = {"task check": f"expert train {_pct(chk['splits']['train'])}",
                "dataset": f"{ds['kept']}/{ds['episodes']} kept, {ds['frames']:,} frames, LeRobot "
                           f"{'valid' if ds['lerobot_validated'] else 'INVALID'}",
                "train": f"best seed {tr['best']['seed']} @ {tr['best']['step']}"
                         + (f", sim-val {_pct(tr['best']['sim_val'])}" if tr["best"]["sim_val"] else ""),
                "eval": ", ".join(f"{s['name']} {_pct(s)}" for s in ev["splits"])}
        for s in stages:
            _say(args, f"{s['stage']:<11} {s['seconds']:>7.1f}s  {keys[s['stage']]}")
        _say(args, f"{'total':<11} {total:>7.1f}s")
        _say(args, "")
        _say(args, table(ev))
    return EXIT_OK


# ---------------------------------------------------------------------------------------- parser

def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="tt-robotics-sim", description="TT-Robotics' robot pipeline in simulation (MuJoCo, CPU).")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(p, *names, **kw):
        p.add_argument(*names, **kw)

    def common(p):
        p.add_argument("--json", action="store_true", help="print only the JSON result on stdout")

    t = sub.add_parser("task", help="task specs").add_subparsers(dest="sub", required=True)
    p = t.add_parser("init", help="write task.json for a program")
    add(p, "program", help="program JSON file or example name (sort2, kit3)")
    add(p, "--out", default="task.json")
    add(p, "--skill-id", default=None)
    common(p)
    p.set_defaults(fn=cmd_task_init)
    p = t.add_parser("check", help="scripted expert success per split")
    add(p, "task")
    add(p, "--episodes", type=int, default=20)
    add(p, "--workers", type=int, default=4)
    common(p)
    p.set_defaults(fn=cmd_task_check)

    d = sub.add_parser("dataset", help="datasets").add_subparsers(dest="sub", required=True)
    p = d.add_parser("build", help="demonstrations of the train split")
    add(p, "task")
    add(p, "--out", required=True)
    add(p, "--preset", choices=("quick", "realistic"), default="realistic")
    add(p, "--episodes", type=int, default=None)
    add(p, "--seed", type=int, default=0)
    add(p, "--workers", type=int, default=6)
    add(p, "--source", choices=("scripted", "human", "mix"), default="scripted")
    add(p, "--skill-dir", default=None, help="for --source human|mix: the processed skill's directory")
    common(p)
    p.set_defaults(fn=cmd_dataset_build)
    p = d.add_parser("inspect", help="a dataset's manifest")
    add(p, "dataset")
    add(p, "--validate", action="store_true")
    common(p)
    p.set_defaults(fn=cmd_dataset_inspect)

    p = sub.add_parser("train", help="train a policy on a dataset")
    add(p, "dataset")
    add(p, "--out", required=True)
    add(p, "--preset", choices=("quick", "realistic"), default="realistic")
    add(p, "--policy", default=None, help="bc-mlp-noisy or bc-mlp (default: the one the dataset's observations fit)")
    add(p, "--steps", type=int, default=None)
    add(p, "--batch", type=int, default=512)
    add(p, "--lr", type=float, default=1e-3)
    add(p, "--seeds", type=int, default=None)
    add(p, "--device", default="cpu")
    add(p, "--val-every", type=int, default=1000)
    add(p, "--sim-val-every", type=int, default=None)
    add(p, "--sim-val-episodes", type=int, default=None)
    add(p, "--sim-val-workers", type=int, default=2)
    add(p, "--threads", type=int, default=2)
    add(p, "--resume", action="store_true")
    add(p, "--dagger", type=int, default=0, help="DAgger rounds after training (the policy drives, the expert labels); "
                                                 "with noisy_state it does not help yet, see dagger.py")
    common(p)
    p.set_defaults(fn=cmd_train)

    p = sub.add_parser("eval", help="evaluate a policy (or scripted) on test splits")
    add(p, "target", help="policy file, run directory, or scripted")
    add(p, "--task", required=True)
    add(p, "--preset", choices=("quick", "realistic"), default="realistic")
    add(p, "--split", default=None, help="comma-separated: val, test-id, test-ood")
    add(p, "--episodes", type=int, default=None)
    add(p, "--workers", type=int, default=6)
    add(p, "--baseline", default=None, help="scripted or another policy file")
    add(p, "--out", default=None)
    common(p)
    p.set_defaults(fn=cmd_eval)

    p = sub.add_parser("export", help="write a dataset (or, for onnx, a run) in another format")
    add(p, "source", help="dataset directory, or a run directory for --format onnx")
    add(p, "--format", choices=EXPORT_FORMATS, default="lerobot")
    add(p, "--out", required=True)
    common(p)
    p.set_defaults(fn=cmd_export)

    s = sub.add_parser("sim", help="the environment bridge (ZeroMQ) for a remote trainer or evaluator")
    s = s.add_subparsers(dest="sub", required=True)
    p = s.add_parser("serve", help="serve a task's episodes over ZeroMQ")
    add(p, "task", help="task.json or example name")
    add(p, "--endpoint", default="tcp://127.0.0.1:5555", help="bind address (tcp://*:5555 to accept other hosts)")
    common(p)
    p.set_defaults(fn=cmd_sim_serve)
    p = s.add_parser("check", help="check a bridge server: shapes, finiteness, round trip")
    add(p, "--endpoint", required=True)
    add(p, "--steps", type=int, default=50)
    add(p, "--timeout", type=float, default=5.0)
    common(p)
    p.set_defaults(fn=cmd_sim_check)

    p = sub.add_parser("run", help="task check, dataset, train and eval in one go")
    add(p, "program")
    add(p, "--out", required=True)
    add(p, "--preset", choices=("quick", "realistic"), default="realistic")
    add(p, "--workers", type=int, default=6)
    common(p)
    p.set_defaults(fn=cmd_run)
    return ap


def _sigterm(signum, frame):  # noqa: ARG001
    raise KeyboardInterrupt  # unwinds through the pools' shutdown instead of orphaning their workers


def main(argv=None) -> int:
    import signal
    import threading

    from .control import Cancelled, Unsupported
    from .task import TaskError

    if threading.current_thread() is threading.main_thread():
        signal.signal(signal.SIGTERM, _sigterm)
    ap = parser()
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return EXIT_USAGE if e.code else EXIT_OK
    try:
        return args.fn(args)
    except Usage as e:
        print(f"error: {e}", file=sys.stderr)
        return EXIT_USAGE
    except Unsupported as e:
        print(f"Unsupported: {e}\nNext: {e.next_step}", file=sys.stderr)
        return EXIT_UNSUPPORTED
    except (TaskError, ValueError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return EXIT_ERROR
    except Cancelled:
        print("cancelled", file=sys.stderr)
        return EXIT_ERROR
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130
    except Exception as e:  # noqa: BLE001 - one line and exit 1, not a traceback
        print(f"error: {type(e).__name__}: {e}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
