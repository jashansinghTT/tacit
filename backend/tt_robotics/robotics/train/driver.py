# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""One training run of tt_rsl_rl, executed by the tool environment's interpreter, not by TT-Robotics' own:

    <tools/tt_rsl_rl/venv>/bin/python -I driver.py '<spec as JSON>'

The spec (made by `tt_robotics.robotics.train`) names the task's environment, the backend (`cpu`: upstream PPO;
`tt`: tt_rsl_rl's TTPPO on the chips this process can see, as a `mesh` of rows x columns), the sizes, the seed and the
output directory. The run is upstream's unmodified `OnPolicyRunner`; this script only builds it and reports on it.
On the chips it runs in a container that sees only them (`container.py`); tt_rsl_rl's device guard is pointed at the
description of those chips that tt-robotics wrote (`spec["tray_env"]`) and stays on.

Output: one JSON object per line on stdout (`opening` and `opened` around a chip open, `start`, `iteration`,
`checkpoint`, `done`, `error`); everything
the libraries print goes to stderr, which the caller keeps as the run log. Stopping: SIGINT or SIGTERM, or stdin closing
(tt-robotics keeps it open while it follows the run, so its death closes it), ends the run after the current iteration,
saves a checkpoint and exits 0 with state `stopped`; a second SIGINT stops at once (exit 130; the last periodic
checkpoint stays). This file imports nothing from tt_robotics.
"""
from __future__ import annotations

import json
import os
import signal
import statistics
import sys
import threading
import time
import traceback
from pathlib import Path

_events = None          # the real stdout, for events only
_stop = {"requested": False, "why": ""}


class StopTraining(Exception):
    """Raised at an iteration boundary when a stop was requested."""


def emit(event: str, **data) -> None:
    _events.write(json.dumps({"event": event, "t": round(time.time(), 3), **data}) + "\n")
    _events.flush()


def _request_stop(signum, _frame) -> None:
    if _stop["requested"]:
        return
    _stop.update(requested=True, why=signal.Signals(signum).name)   # no I/O here: the handler may run inside emit()
    # A second Ctrl-C interrupts at once.
    signal.signal(signal.SIGINT, signal.default_int_handler)


def _watch_stdin() -> None:
    """Stop at the next iteration boundary when stdin closes: tt-robotics (or the `docker run -i` that carries it into
    the container) went away, so nobody follows the run any more."""
    def watch() -> None:
        try:   # the raw fd: a daemon thread blocked in the buffered reader aborts the interpreter at exit
            while os.read(0, 4096):
                pass
        except OSError:
            pass
        if not _stop["requested"]:
            _stop.update(requested=True, why="stdin closed")

    threading.Thread(target=watch, name="stdin-watch", daemon=True).start()


def _guard(spec: dict) -> None:
    """Chip runs: point tt_rsl_rl's device guard at the chips this run claimed and set the environment it checks
    (`TT_VISIBLE_DEVICES` by PCI address, the lock marker); it re-checks all of it before it opens a chip."""
    from functools import partial

    from rsl_rl_tt import device

    device.load_expected_env = partial(device.load_expected_env, tray_env=Path(spec["tray_env"]))
    expected = device.load_expected_env(" ".join(map(str, spec["chips"])))
    for k, v in expected.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    os.environ["RSL_RL_TT_LOCK_HELD"] = expected["TT_TRAY_ID"]   # tt-robotics holds the claim on these chips
    if spec.get("groupings"):   # a mesh of several chips: the physical groupings the ttnn wheel does not ship
        os.environ["TT_METAL_PHYSICAL_GROUPING_DESCRIPTOR_PATH"] = spec["groupings"]

    # Tell tt-robotics when the chips are being opened and when they are open: an open can block in the kernel driver
    # (v3 D17), and tt-robotics gives up on a run whose open does not return.
    open_mesh = device.open_tray_mesh

    def open_tray_mesh(mesh_shape, **kw):
        emit("opening", chips=spec["chips"], mesh=list(mesh_shape))
        mesh = open_mesh(mesh_shape, **kw)
        emit("opened", chips=spec["chips"])
        return mesh

    device.open_tray_mesh = open_tray_mesh


def _build(spec: dict):
    """The environment and the rsl_rl 5 runner configuration of the task."""
    env_name, n_envs, n_steps, seed = spec["env"], spec["num_envs"], spec["num_steps"], spec["seed"]
    if env_name == "remote":
        # tt_rsl_rl's env bridge: the environment and the configuration it was set up with come from the server.
        from rsl_rl_tt.bridge.client import RemoteVecEnv

        # 120 s for a reply (tt_rsl_rl's trainer waits 600): a stop request waits until a blocked call returns.
        env = RemoteVecEnv(spec["endpoint"], timeout_s=spec.get("bridge_timeout_s", 120.0))
        cfg = dict(env.agent_cfg or {})
        missing = [k for k in ("actor", "critic", "obs_groups", "algorithm") if k not in cfg]
        if missing:
            raise RuntimeError(f"the environment server at {spec['endpoint']} sent no rsl_rl 5.x training configuration "
                               f"(missing {missing}); serve it with its agent configuration (tt_rsl_rl docs/porting/ISAAC_RUNBOOK.md)")
        if n_steps:
            cfg["num_steps_per_env"] = n_steps
        cfg["save_interval"] = spec["save_every"]
        cfg["logger"] = {"class_name": "rsl_rl_tt.testing.csv_writer:CsvLogWriter"}
        if spec["backend"] == "cpu":
            cfg["algorithm"] = {**cfg["algorithm"], "class_name": "PPO"}
    elif env_name == "g1":
        from rsl_rl_tt.demos.g1_cfg import g1_train_cfg
        from rsl_rl_tt.demos.mujoco_g1 import MujocoG1VecEnv

        env = MujocoG1VecEnv(n_envs, seed=seed, num_threads=spec.get("env_threads") or os.cpu_count() or 8)
        cfg = g1_train_cfg(num_steps=n_steps, save_interval=spec["save_every"])
    else:
        import dataclasses

        from rsl_rl_tt.testing.envs import make_env
        from rsl_rl_tt.testing.reference import REF_SPECS, make_train_cfg

        ref = dataclasses.replace(REF_SPECS[env_name], num_envs=n_envs, num_steps=n_steps)
        env = make_env(env_name, n_envs, seed=seed)
        cfg = make_train_cfg(env_name, ref)
        cfg["save_interval"] = spec["save_every"]
    if spec["backend"] == "tt":
        from rsl_rl_tt.bridge.config import tt_agent_cfg

        cfg = tt_agent_cfg(cfg, mesh_shape=tuple(spec["mesh"]), trace=spec.get("trace", True))
    return env, cfg


def _latest_checkpoint(log_dir: Path) -> str | None:
    pts = sorted(log_dir.glob("model_*.pt"), key=lambda p: int(p.stem.split("_")[1]) if p.stem.split("_")[1].isdigit() else -1)
    return str(pts[-1]) if pts else None


def main() -> int:
    global _events
    spec = json.loads(sys.argv[1])
    _events = os.fdopen(os.dup(1), "w", buffering=1)
    os.dup2(2, 1)                     # whatever the libraries print (upstream's per-iteration table) goes to the log
    signal.signal(signal.SIGINT, _request_stop)
    signal.signal(signal.SIGTERM, _request_stop)
    _watch_stdin()

    log_dir = Path(spec["log_dir"])
    log_dir.mkdir(parents=True, exist_ok=True)
    iterations = spec["iterations"]
    t0 = time.time()
    state = {"it": -1, "reward": None, "episode_length": None}
    runner = env = None
    try:
        import torch

        torch.set_num_threads(spec.get("threads") or min(8, os.cpu_count() or 1))
        torch.manual_seed(spec["seed"])
        from rsl_rl.runners import OnPolicyRunner

        if spec["backend"] == "tt":
            _guard(spec)

        env, cfg = _build(spec)
        runner = OnPolicyRunner(env, cfg, log_dir=str(log_dir), device="cpu")
        logger = runner.logger
        upstream_log, upstream_save = logger.log, runner.save

        def log(*args, **kw):
            upstream_log(*args, **kw)
            it = kw["it"]
            state["it"] = it
            if logger.rewbuffer:
                state["reward"] = statistics.mean(logger.rewbuffer)
                state["episode_length"] = statistics.mean(logger.lenbuffer)
            emit("iteration", iteration=it + 1, iterations=iterations, reward=state["reward"], episode_length=state["episode_length"],
                 collect_s=round(kw.get("collect_time", 0.0), 4), learn_s=round(kw.get("learn_time", 0.0), 4),
                 elapsed_s=round(time.time() - t0, 2))
            if _stop["requested"]:
                raise StopTraining()

        def save(path, infos=None):
            upstream_save(path, infos)
            emit("checkpoint", path=str(path), iteration=runner.current_learning_iteration + 1)

        logger.log, runner.save = log, save
        emit("start", task=spec["task"], env=spec["env"], backend=spec["backend"], mesh=spec.get("mesh"), iterations=iterations,
             num_envs=getattr(env, "num_envs", spec["num_envs"]), num_steps=cfg.get("num_steps_per_env", spec["num_steps"]),
             seed=spec["seed"], threads=torch.get_num_threads(), log_dir=str(log_dir), pid=os.getpid(), endpoint=spec.get("endpoint"),
             load_1m=round(os.getloadavg()[0], 2), cpus=os.cpu_count())
        if _stop["requested"]:
            raise StopTraining()
        runner.learn(num_learning_iterations=iterations, init_at_random_ep_len=True)
        final = log_dir / f"model_{runner.current_learning_iteration}.pt"
        emit("done", state="done", iteration=state["it"] + 1, iterations=iterations, reward=state["reward"],
             episode_length=state["episode_length"], checkpoint=str(final) if final.exists() else _latest_checkpoint(log_dir),
             elapsed_s=round(time.time() - t0, 2), load_1m=round(os.getloadavg()[0], 2))
        return 0
    except StopTraining:
        ckpt = None
        if runner is not None and state["it"] >= 0:
            ckpt = log_dir / f"model_{runner.current_learning_iteration}.pt"
            runner.save(str(ckpt))
        emit("done", state="stopped", why=_stop["why"], iteration=state["it"] + 1, iterations=iterations, reward=state["reward"],
             episode_length=state["episode_length"], checkpoint=str(ckpt) if ckpt else _latest_checkpoint(log_dir),
             elapsed_s=round(time.time() - t0, 2), load_1m=round(os.getloadavg()[0], 2))
        return 0
    except KeyboardInterrupt:
        emit("done", state="interrupted", iteration=state["it"] + 1, iterations=iterations, reward=state["reward"],
             episode_length=state["episode_length"], checkpoint=_latest_checkpoint(log_dir), elapsed_s=round(time.time() - t0, 2))
        return 130
    except BaseException as e:  # noqa: BLE001  (reported, then the exit code says it failed; tt-metal's backtrace: the log)
        traceback.print_exc()
        message = str(e).split("\nbacktrace:")[0].strip()[:2000]
        emit("error", type=type(e).__name__, message=message, iteration=state["it"] + 1, checkpoint=_latest_checkpoint(log_dir),
             elapsed_s=round(time.time() - t0, 2))
        return 1
    finally:
        if runner is not None and hasattr(runner.alg, "release_traces"):
            try:
                runner.alg.release_traces()   # TT: captured traces must not outlive the mesh
            except Exception:  # noqa: BLE001
                traceback.print_exc()
        if env is not None and hasattr(env, "close"):
            try:
                env.close()
            except Exception:  # noqa: BLE001
                traceback.print_exc()


if __name__ == "__main__":
    sys.exit(main())
