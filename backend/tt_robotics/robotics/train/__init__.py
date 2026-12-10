# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt robotics train`: train one of tt_rsl_rl's tasks on this box and get a checkpoint (v3 D9, CONTRACT 2 and 6).

`tasks()` lists what can be trained; `plan(job)` turns a job (CONTRACT 6) into a run: the task's sizes, the backend
(`tt`: tt_rsl_rl's PPO on Blackhole chips; `cpu`: upstream rsl_rl's PPO on the CPU, the reference) and the output
directory; `run(plan, ui, on_event)` installs what the run needs (`tool.ensure`), starts `driver.py` with the tool's own
interpreter in a process group of its own, follows its events and returns the run's record (`TrainRun`). Ctrl-C
(SIGINT) or SIGTERM is passed on once: the run ends after the current iteration with a checkpoint; a second one stops
it at once; a third kills it. Records live in `<run dir>/run.json`, so `runs()` lists every run, also one whose
process died."""
from __future__ import annotations

import contextlib
import json
import os
import queue
import re
import signal
import subprocess
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from ... import config
from ...cli.common import prog as _prog
from ...cli.ui import Failure, Ui, tilde
from . import container, tool

DRIVER = Path(__file__).with_name("driver.py")
# An open of a chip can block forever in the kernel driver (v3 D17); a run whose open does not return in this time is
# abandoned with a card naming the chips.
OPEN_TIMEOUT_S = float(os.environ.get("TT_ROBOTICS_TRAIN_OPEN_TIMEOUT", "120"))
BACKENDS = ("tt", "cpu")
JOB_CONFIG_KEYS = ("backend", "chips", "iterations", "envs", "steps", "seed", "save_every", "threads", "env", "take_chips")


@dataclass(frozen=True)
class Task:
    name: str
    title: str
    env: str                    # tt_rsl_rl's environment
    about: str
    num_envs: int
    num_steps: int
    iterations: int
    save_every: int
    needs: tuple[str, ...]      # tool components besides `base` (tool.COMPONENTS)
    reference: str              # what a trained run looks like, from tt_rsl_rl's own records

    def to_dict(self) -> dict:
        return {"name": self.name, "title": self.title, "env": self.env, "about": self.about, "num_envs": self.num_envs,
                "num_steps": self.num_steps, "iterations": self.iterations, "save_every": self.save_every,
                "needs": ["base", *self.needs], "reference": self.reference}


# Defaults and references: tt_rsl_rl 69b06dc, docs/porting/golden (upstream PPO, CPU, 8 threads) and examples/g1_walk.
TASKS: tuple[Task, ...] = (
    Task("cartpole", "Cart-pole", "cartpole",
         "Keep a pole upright on a cart by pushing the cart (continuous force); up to 500 steps per episode, "
         "the return is the number of steps the pole stayed up.",
         1024, 24, 100, 25, (), "return 500 (the maximum); upstream PPO on the CPU: about 20 s"),
    Task("pendulum", "Pendulum swing-up", "pendulum",
         "Swing a pendulum up and hold it upright with a weak motor (gym's Pendulum); 200-step episodes, return = minus "
         "the cost (a random policy scores about -1224).",
         1024, 32, 200, 50, (), "return about -152; upstream PPO on the CPU: about 50 s"),
    Task("tracking12", "12-joint tracking", "tracking12",
         "Twelve actuators follow position commands under randomised mass, damping and gain; the critic also sees the "
         "randomisation (the shape of an Isaac Lab locomotion task, without a robot).",
         2048, 24, 300, 50, (), "return about 191; upstream PPO on the CPU: about 230 s"),
    Task("g1-walk", "Unitree G1 walks on command", "g1",
         "A Unitree G1 humanoid (MuJoCo Menagerie) learns to follow forward and turning speed commands; MuJoCo runs on "
         "the CPU, the policy update on the chips.",
         4096, 24, 1500, 100, ("sim", "g1"),
         "walks at 0.39 and 0.78 m/s when asked for 0.4 and 0.8; 1.35 s per iteration on one chip, 3.9 s with "
         "upstream PPO on the CPU (tt_rsl_rl's run: 28 min on 8 chips)"),
    Task("remote", "An environment served over tt_rsl_rl's bridge", "remote",
         "An Isaac Lab task (or any rsl_rl environment) served on another machine, e.g. a GPU host, by tt_rsl_rl's "
         "isaac_env_server.py (--env tcp://HOST:5555); its size and training configuration come from the server, PPO runs "
         "here.",
         0, 0, 100, 50, ("sim",),
         "tt_rsl_rl's loopback check: tracking12 over the bridge trains exactly as in process (83 s vs 77 s for 300 "
         "iterations on one chip)"),
)


def tasks() -> list[Task]:
    return list(TASKS)


def task(name: str) -> Task:
    for t in TASKS:
        if t.name == name:
            return t
    raise Failure(f"No training task named {name!r}", detail="Tasks: " + ", ".join(t.name for t in TASKS) + ".",
                  actions=[f"{_prog()} train --list"], code=2)



def runs_dir() -> Path:
    return config.DATA / "train"


# ----------------------------------------------------------------------------------------------------------- plan
@dataclass
class Plan:
    task: Task
    backend: str
    chips: list[int]
    iterations: int
    num_envs: int
    num_steps: int
    seed: int
    save_every: int
    threads: int
    id: str
    out: Path
    inputs_config: dict = field(default_factory=dict)
    endpoint: str | None = None          # the remote task: tt_rsl_rl's env bridge (ZeroMQ), e.g. tcp://gpu-host:5555
    take_chips: bool = False             # stop the models served on its chips, serve them again afterwards (take.py)
    mesh_shape: tuple[int, int] | None = None   # what the chips' mesh-graph descriptor declares (4 of a QuietBox 2: 2x2)

    @property
    def mesh(self) -> tuple[int, int] | None:
        return (self.mesh_shape or (1, len(self.chips))) if self.backend == "tt" else None

    @property
    def components(self) -> set[str]:
        return {"base", *self.task.needs, *(("tt",) if self.backend == "tt" else ())}

    def where(self) -> str:
        """What runs where, in words (every number says it, v3 D10)."""
        if self.backend == "cpu":
            return f"the CPU (upstream rsl_rl PPO, {self.threads} threads)"
        n = len(self.chips)
        mesh = "x".join(map(str, self.mesh or ()))
        return f"{n} Blackhole chip{'s' if n > 1 else ''} ({', '.join(map(str, self.chips))}; tt_rsl_rl TTPPO, mesh {mesh})"

    def spec(self) -> dict:
        """What driver.py reads."""
        return {"task": self.task.name, "env": self.task.env, "backend": self.backend, "mesh": list(self.mesh) if self.mesh else None,
                "iterations": self.iterations, "num_envs": self.num_envs, "num_steps": self.num_steps, "seed": self.seed,
                "save_every": self.save_every, "threads": self.threads, "log_dir": str(self.out), "endpoint": self.endpoint}

    def job(self, checkpoint: str | None = None) -> dict:
        """The job (CONTRACT 6) this run is: what `train --job FILE` reads back to run it again."""
        return {"kind": "train", "inputs": {"task": self.task.name, "config": dict(self.inputs_config)}, "target": "local",
                "outputs": {"checkpoint": checkpoint}}


def _new_id(task_name: str) -> str:
    return time.strftime("tr_%Y%m%d-%H%M%S-", time.gmtime()) + task_name


def job_from_options(task_name: str, **config_values) -> dict:
    """A job (CONTRACT 6) from command-line options; options left at None are not part of it."""
    cfg = {k: v for k, v in config_values.items() if v is not None}
    return {"kind": "train", "inputs": {"task": task_name, "config": cfg}, "target": "local", "outputs": {}}


def read_job(path: Path) -> dict:
    try:
        job = json.loads(Path(path).read_text())
    except OSError as e:
        raise Failure(f"Cannot read the job file {path}", detail=str(e), code=2) from None
    except ValueError as e:
        raise Failure(f"The job file {path} is not JSON", detail=str(e), code=2) from None
    return job


def plan(job: dict, *, out: Path | None = None) -> Plan:
    """Check a job (CONTRACT 6) and resolve it into a run: task defaults, backend, chips, output directory."""
    if not isinstance(job, dict) or job.get("kind", "train") != "train":
        raise Failure("Not a training job",
                      detail='A job file is {"kind": "train", "inputs": {"task": …, "config": {…}}, "target": "local"}.',
                      code=2)
    target = job.get("target", "local")
    if target != "local":
        raise Failure(f"Training jobs run here only (target {target!r})", detail='Set "target": "local".',
                      consequence="Nothing was started.", code=7)
    inputs = job.get("inputs") or {}
    cfg = dict(inputs.get("config") or {})
    unknown = sorted(set(cfg) - set(JOB_CONFIG_KEYS))
    if unknown:
        raise Failure(f"Unknown training option{'s' if len(unknown) > 1 else ''}: {', '.join(unknown)}",
                      detail="Options: " + ", ".join(JOB_CONFIG_KEYS) + ".", code=2)
    t = task(str(inputs.get("task") or ""))
    backend = cfg.get("backend") or "tt"
    if backend not in BACKENDS:
        raise Failure(f"Unknown backend {backend!r}", detail="tt (the chips) or cpu (upstream PPO, the reference).", code=2)

    def positive(name: str, default: int, minimum: int = 1) -> int:
        v = cfg.get(name, default)
        if isinstance(v, bool) or not isinstance(v, int) or v < minimum:
            raise Failure(f"{name} must be a whole number of at least {minimum}", detail=f"got {v!r}", code=2)
        return v

    iterations = positive("iterations", t.iterations)
    num_envs = positive("envs", t.num_envs, minimum=0 if t.env == "remote" else 1)
    num_steps = positive("steps", t.num_steps, minimum=0 if t.env == "remote" else 1)
    seed = positive("seed", 0, minimum=0)
    save_every = positive("save_every", t.save_every)
    threads = positive("threads", min(8, os.cpu_count() or 1))
    endpoint = cfg.get("env")
    if t.env == "remote" and not endpoint:
        raise Failure("The remote task needs the environment's address", detail="--env tcp://HOST:5555 (tt_rsl_rl's isaac_env_server.py).",
                      code=2)
    if endpoint and t.env != "remote":
        raise Failure(f"--env is for the remote task, not {t.name}", detail=f"{t.name} runs its environment here.", code=2)
    if endpoint and not re.fullmatch(r"(tcp|ipc)://\S+", str(endpoint)):
        raise Failure(f"Not a bridge address: {endpoint!r}", detail="Like tcp://gpu-host:5555 or tcp://127.0.0.1:5555.", code=2)
    chips = _chips(cfg.get("chips"))
    if backend == "cpu" and chips:
        raise Failure("--chips needs the tt backend", detail="The cpu backend trains with upstream PPO on the CPU and uses no chip.",
                      code=2)
    take_chips = cfg.get("take_chips", False)
    if not isinstance(take_chips, bool):
        raise Failure(f"take_chips is true or false (got {take_chips!r})", code=2)
    if take_chips and (backend != "tt" or not chips):
        raise Failure("--take-chips needs the chips named", detail="Say which chips to free for the run, e.g. --chips 0 "
                      "--take-chips: the models served on them stop and are served again when the run ends.", code=2)
    if backend == "tt":
        chips = _pick_chips(t, chips, num_envs, take_chips=take_chips)
    rid = _new_id(t.name)
    if out is None:
        out = runs_dir() / rid
    else:
        out = Path(out).expanduser().resolve()
        if out.exists() and any(out.iterdir()):
            raise Failure(f"The output directory {tilde(out)} is not empty", detail="A run writes its checkpoints and metrics there.",
                          actions=["Pick a new directory, or leave out --out"], code=2)
    shape = None
    if backend == "tt":
        from .. import chips as box
        shape = container.mesh_shape(box.facts(chips[0])["card"], len(chips))
    return Plan(t, backend, chips, iterations, num_envs, num_steps, seed, save_every, threads, rid, out, inputs_config=cfg,
                endpoint=endpoint, take_chips=take_chips, mesh_shape=shape)


def busy_failure(busy: dict, t: Task) -> Failure:
    """A card naming who holds the chips a run wanted, and the ways forward."""
    lines = "\n".join(f"chip {c}: {h.describe()}" for c, h in sorted(busy.items()))
    return Failure(f"Chip{'s' if len(busy) > 1 else ''} {', '.join(map(str, sorted(busy)))} "
                   f"{'are' if len(busy) > 1 else 'is'} in use", detail=lines,
                   consequence="Nothing was started; a run never opens a chip someone else holds.",
                   actions=[f"Train on the CPU instead: {_prog()} train {t.name} --backend cpu",
                            *([(f"Stop the models on them for the run, and serve them again after: {_prog()} train {t.name} "
                                f"--chips {','.join(map(str, sorted(busy)))} --take-chips")]
                              if busy and all(h.kind == "model" for h in busy.values()) else []),
                            f"See who holds what: {_prog()} status"], code=1)


def _pick_chips(t: Task, wanted: list[int], num_envs: int, *, take_chips: bool = False) -> list[int]:
    """The chips a tt run uses: the ones asked for (they must exist and be free, or held by served models it may take),
    else the first free one."""
    from .. import chips as box

    present = box.chip_ids()
    if not present:
        raise Failure("This machine has no Tenstorrent chips", detail="/dev/tenstorrent lists none.",
                      actions=[f"{_prog()} train {t.name} --backend cpu"], code=7)
    missing = [c for c in wanted if c not in present]
    if missing:
        raise Failure(f"No chip {', '.join(map(str, missing))} on this machine", detail=f"Chips here: {', '.join(map(str, present))}.",
                      code=2)
    held = box.holders()
    if not wanted:
        free = [c for c, h in held.items() if h is None]
        if not free:
            raise busy_failure(held, t)
        wanted = free[:1]
    busy = {c: held[c] for c in wanted if held.get(c) is not None and not (take_chips and held[c].kind == "model")}
    if busy:                                   # said before anything is installed; the claim checks again, race-free
        raise busy_failure(busy, t)
    if num_envs and num_envs % (32 * len(wanted)):
        raise Failure(f"--envs must be a multiple of {32 * len(wanted)} on {len(wanted)} chip{'s' if len(wanted) > 1 else ''}",
                      detail=f"got {num_envs}: each chip takes a multiple of 32 environments.", code=2)
    return wanted


def _chips(value) -> list[int]:
    if value in (None, "", []):
        return []
    items = value if isinstance(value, list) else re.split(r"[,\s]+", str(value).strip())
    try:
        chips = sorted({int(c) for c in items if str(c) != ""})
    except (TypeError, ValueError):
        raise Failure(f"Chips are numbers, like 3 or 2,3 (got {value!r})", code=2) from None
    return chips


# ------------------------------------------------------------------------------------------------------------ run
TERMINAL = ("done", "stopped", "interrupted", "failed")


def _record(plan: Plan, **over) -> dict:
    """The run's record (TrainRun, CONTRACT 2): what `train --json`, `run.json` and the API return."""
    rec = {"id": plan.id, "task": plan.task.name, "framework": "tt_rsl_rl", "commit": tool.short(), "backend": plan.backend,
           "chips": list(plan.chips), "mesh": "x".join(map(str, plan.mesh)) if plan.mesh else None, "where": plan.where(),
           "state": "starting", "iteration": 0, "iterations": plan.iterations, "reward": None, "episode_length": None,
           "elapsed_s": 0.0, "checkpoint": None, "num_envs": plan.num_envs, "num_steps": plan.num_steps, "seed": plan.seed,
           "dir": str(plan.out), "log": str(plan.out / "train.log"), "started_at": None, "finished_at": None, "pid": None,
           "container": None, "machine": None, "error": None, "taken": None, "job": plan.job()}
    rec.update(over)
    rec["job"] = plan.job(rec.get("checkpoint"))
    return rec


def _write(plan: Plan, rec: dict) -> None:
    path = plan.out / "run.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec, indent=2) + "\n")
    tmp.replace(path)


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _log_tail(path: Path, n: int = 3) -> str:
    try:
        lines = [ln for ln in path.read_text(errors="replace").splitlines() if ln.strip()]
    except OSError:
        return ""
    return "\n".join(lines[-n:])[-600:]


class _Stopper:
    """Ctrl-C / SIGTERM while a run is going: the first asks the run to stop after this iteration, the second stops
    it now, the third kills it (its process group; for a chip run, `docker stop` of its own container). Installed only
    in the main thread (signals are delivered there). `docker run` passes the first two on to the container."""

    def __init__(self, proc: subprocess.Popen, on_stop: Callable[[int], None], container_name: str | None = None):
        self.proc, self.on_stop, self.count, self.old = proc, on_stop, 0, {}
        self.container_name = container_name

    def __enter__(self):
        if threading.current_thread() is threading.main_thread():
            for s in (signal.SIGINT, signal.SIGTERM):
                self.old[s] = signal.signal(s, self._handle)
        return self

    def __exit__(self, *exc):
        for s, h in self.old.items():
            signal.signal(s, h)

    def _handle(self, _signum, _frame) -> None:
        self.count += 1
        if self.count > 2 and self.container_name:
            subprocess.Popen(["docker", "stop", "--time", "5", self.container_name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.on_stop(self.count)
            return
        sig = signal.SIGINT if self.count <= 2 else signal.SIGKILL
        try:
            os.killpg(self.proc.pid, sig)
        except ProcessLookupError:
            return
        self.on_stop(self.count)


def run(plan: Plan, ui: Ui, on_event: Callable[[dict], None] = lambda e: None,
        on_stop: Callable[[int], None] = lambda n: None) -> dict:
    """Train: install what the plan needs, claim its chips, run the driver, follow it; return the final TrainRun.
    The chips are claimed for the whole run and released when it ends, however it ends. With `take_chips`, the models
    served on them are stopped just before the trainer starts and served again when it ends (`take.py`), before the
    claim is released."""
    from .. import chips as box
    from . import take

    t = tool.ensure(plan.components, ui)
    claim = None
    if plan.backend == "tt":
        try:
            claim = box.claim(plan.chips, f"tt-robotics train {plan.task.name} ({plan.id})",
                              allow=frozenset(plan.chips) if plan.take_chips else frozenset())
        except box.ChipBusy as e:
            raise busy_failure(e.busy, plan.task) from None
        except box.NoSuchChip as e:
            raise Failure(str(e), code=2) from None
    taken: dict | None = None

    def take_chips() -> list[dict] | None:
        nonlocal taken
        if not plan.take_chips:
            return None
        models = take.plan(plan.chips)
        if not models:
            ui.note("--take-chips: the chips are free; nothing to stop")
            return None
        ui.say(f"Taking chip{'s' if len(plan.chips) > 1 else ''} {', '.join(map(str, plan.chips))}: stopping "
               f"{', '.join(m.name for m in models)}; they are served again when the run ends")
        taken = take.new_record(plan.id, plan.chips, models)
        ui.note(f"restore record {tilde(take.record_dir() / (plan.id + '.json'))} (if this run is killed: "
                f"{_prog()} train --restore)")
        take.stop(taken, ui)
        return take.summary(taken)

    rec: dict | None = None
    try:
        rec = _run(plan, t, on_event, on_stop, before_start=take_chips)
    finally:
        try:
            if taken is not None:
                if any(m["state"] != "running" for m in taken["models"]):
                    ui.say("Serving the models this run stopped again")
                try:
                    take.restore(taken, ui)
                except KeyboardInterrupt:
                    raise Failure("Stopped while serving the models again",
                                  consequence=f"The restore record stays: {tilde(take.record_dir() / (plan.id + '.json'))}",
                                  actions=[f"Finish it: {_prog()} train --restore"], code=130) from None
                if taken["state"] != "restored":
                    ui.card(take.failure(taken))
        finally:
            if claim is not None:
                claim.release()
    if taken is not None and rec is not None:
        rec["taken"] = take.summary(taken)
        _write(plan, rec)
    return rec


def _run(plan: Plan, t: tool.Tool, on_event: Callable[[dict], None], on_stop: Callable[[int], None],
         before_start: Callable[[], list[dict] | None] = lambda: None) -> dict:
    plan.out.mkdir(parents=True, exist_ok=True)
    (plan.out / "job.json").write_text(json.dumps(plan.job(), indent=2) + "\n")
    spec = plan.spec()
    name = None
    if plan.backend == "tt":
        bdfs = {c: container.bdf(c) for c in plan.chips}
        if not all(bdfs.values()):
            raise Failure("Cannot read the chips' PCI addresses", detail=f"{container.SYSFS.format(chip='N')} is missing for "
                          + ", ".join(str(c) for c, b in bdfs.items() if not b), code=1)
        from .. import chips as box

        card = box.facts(plan.chips[0])["card"]
        desc = container.mesh_descriptor(t, plan.chips, card)
        if desc is None:
            raise Failure(f"No mesh for {len(plan.chips)} chip{'s' if len(plan.chips) > 1 else ''} of a {card or 'unknown'} board",
                          detail="tt-metal needs a mesh-graph descriptor for the chips a run sees; the ttnn wheel has them "
                                 "for 1, 2 or 4 chips of p300 boards and 1, 2, 4 or 8 of p150 boards.",
                          actions=["Train on 1, 2 or 4 chips"], code=2)
        (plan.out / "tray_env.sh").write_text(container.tray_env(plan.chips, bdfs, desc))   # type: ignore[arg-type]
        spec.update(chips=plan.chips, tray_env=str(plan.out / "tray_env.sh"))
        if len(plan.chips) > 1:
            (plan.out / "physical_groupings.textproto").write_text(
                container.physical_groupings(*plan.mesh, bdfs=[bdfs[c] for c in plan.chips]))  # type: ignore[misc]
            spec.update(groupings=str(plan.out / "physical_groupings.textproto"))
        (plan.out / "tt_logs").mkdir(exist_ok=True)
        (t.root / "cache" / ("chips-" + "-".join(map(str, plan.chips)))).mkdir(parents=True, exist_ok=True)
        name = container.name(plan.id)
        argv = container.argv(plan.id, plan.chips, t, plan.out, DRIVER, json.dumps(spec))
    else:
        argv = [str(t.python), "-I", str(DRIVER), json.dumps(spec)]
    taken = before_start()                 # --take-chips: the models on its chips stop here, after every check
    rec = _record(plan, started_at=_now(), container=name, taken=taken)
    _write(plan, rec)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "VIRTUAL_ENV", "UV_"))}
    env["PYTHONUNBUFFERED"] = "1"
    with (plan.out / "train.log").open("ab") as log:
        # stdin stays open while we follow the run: when tt-robotics dies it closes, and the run stops (driver.py).
        proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=log, stdin=subprocess.PIPE, cwd=str(plan.out), env=env,
                                start_new_session=True, text=True, bufsize=1)
    rec.update(state="running", pid=proc.pid)
    _write(plan, rec)
    last, abandoned = None, False
    lines: queue.Queue = queue.Queue()

    def pump() -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            lines.put(line)
        lines.put(None)

    threading.Thread(target=pump, name="train-events", daemon=True).start()
    opening_since: float | None = None
    with _Stopper(proc, on_stop, name):
        while True:
            try:
                line = lines.get(timeout=1.0)
            except queue.Empty:
                if opening_since is not None and time.monotonic() - opening_since > OPEN_TIMEOUT_S:
                    abandoned = True
                    break
                continue
            if line is None:
                break
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            last = ev
            kind = ev.get("event")
            if kind == "start":
                # what else ran on the machine: the CPU side (environments, the update on the CPU backend) shares it
                rec["machine"] = {"cpus": ev.get("cpus"), "load_1m_start": ev.get("load_1m"), "load_1m_end": None}
            elif kind == "opening":
                opening_since = time.monotonic()
            elif kind == "opened":
                opening_since = None
            elif kind == "iteration":
                rec.update(iteration=ev["iteration"], reward=ev.get("reward"), episode_length=ev.get("episode_length"),
                           elapsed_s=ev.get("elapsed_s", rec["elapsed_s"]))
            elif kind == "checkpoint":
                rec["checkpoint"] = ev.get("path")
            elif kind in ("done", "error"):
                rec.update(iteration=ev.get("iteration", rec["iteration"]), elapsed_s=ev.get("elapsed_s", rec["elapsed_s"]),
                           checkpoint=ev.get("checkpoint") or rec["checkpoint"])
                if kind == "done":
                    rec.update(state=ev["state"], reward=ev.get("reward", rec["reward"]), episode_length=ev.get("episode_length"))
                    if rec["machine"] is not None:
                        rec["machine"]["load_1m_end"] = ev.get("load_1m")
            if kind in ("iteration", "checkpoint", "done"):
                _write(plan, {**rec, "job": plan.job(rec["checkpoint"])})
            on_event(ev)
        if abandoned:
            # The trainer may be stuck in the kernel and unkillable: ask once, never wait for it.
            if name:
                subprocess.Popen(["docker", "stop", "--time", "5", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(proc.pid, signal.SIGKILL)
            code = None
        else:
            code = proc.wait()
        if proc.stdin:
            with contextlib.suppress(OSError):
                proc.stdin.close()
    if abandoned:
        n = len(plan.chips)
        rec["state"] = "failed"
        rec["error"] = {"exit_code": None, "type": "OpenTimeout",
                        "message": f"Chip{'s' if n > 1 else ''} {', '.join(map(str, plan.chips))} did not open within "
                                   f"{OPEN_TIMEOUT_S:.0f} s: something may hold {'them' if n > 1 else 'it'} in a way this "
                                   "machine cannot show. The trainer was abandoned (a blocked open cannot be killed; "
                                   f"{'its container ' + name if name else 'it'} stays until the chip lets it go).",
                        "evidence": _log_tail(plan.out / "train.log")}
    if rec["state"] not in TERMINAL:
        err = last if last and last.get("event") == "error" else None
        rec["state"] = "failed"
        rec["error"] = {"exit_code": code, "type": (err or {}).get("type"),
                        "message": (err or {}).get("message") or f"the trainer exited with {code} before it finished",
                        "evidence": _log_tail(plan.out / "train.log")}
    rec.update(finished_at=_now(), pid=None)
    rec["job"] = plan.job(rec["checkpoint"])
    _write(plan, rec)
    return rec


# ----------------------------------------------------------------------------------------------------------- runs
def _alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def runs(limit: int = 50) -> list[dict]:
    """Every run's record, newest first; a run whose process is gone without a result reads as `failed`."""
    out = []
    root = runs_dir()
    for f in sorted(root.glob("*/run.json"), reverse=True) if root.is_dir() else []:
        try:
            rec = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        if rec.get("state") not in TERMINAL and not _alive(rec.get("pid")):
            rec["state"] = "failed"
            rec["error"] = rec.get("error") or {"message": "the run ended without a result (its process is gone)"}
        out.append(rec)
        if len(out) >= limit:
            break
    return out


__all__ = ["BACKENDS", "TASKS", "Plan", "Task", "job_from_options", "plan", "read_job", "run", "runs", "runs_dir", "task", "tasks"]
