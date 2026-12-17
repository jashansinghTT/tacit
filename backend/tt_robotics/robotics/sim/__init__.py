# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt robotics sim`: run a policy in a simulator (DEVSTACK-685, 680.5; CONTRACT 2).

`run_policy_loop(model)` runs a served policy (one that follows the policy-server contract: GR00T, the reference server,
…) in a closed loop with the Robot Lab's MuJoCo scene, through `tt_robotics_sim.gr00t.ContractController`, for full
episodes, and films the first. `play(checkpoint)` plays a checkpoint that `train` made in the task's own simulator
(tt_rsl_rl's test environments, or MuJoCo for the G1), with the policy run deterministically by torch on the CPU: it
measures it over a number of episodes
and films one (`player.py`, in the tool's environment). Results are kept in `DATA/sim/<id>/` (`result.json`, the video,
`sim.log`) and returned as a SimResult.

What is a task check and what is not (v3 D10): the checkpoint tasks come with their own measure (cart-pole: the pole
stays up for the whole episode; G1: the velocity tracking error). A closed loop with a served policy is a smoke test
and reports no task success without a configured task check."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

from ... import config
from ...cli.common import prog as _prog
from ...cli.ui import Failure, Ui, tilde
from ..train import runs_dir, tool
from ..train import task as train_task

PLAYER = Path(__file__).with_name("player.py")
#: The scene for a served policy that names no program of its own (GR00T): one pick and place.
DEFAULT_PROGRAM = [{"op": "pick", "object": "bracket"}, {"op": "place", "target": "left bin"}]
VIDEO_EVERY = 2                    # control steps per video frame: 15 fps of the 30 Hz loop, real time
SMOKE_NOTE = ("A smoke test: the served policy drove the Robot Lab's simulated arm through the policy-server contract. "
              "It says nothing about whether the task was done: no task check was asked for (--task-check).")
EPISODES = {"cartpole": 64, "pendulum": 64, "tracking12": 64, "g1": 64}



def sims_dir() -> Path:
    return config.DATA / "sim"


def resolve_checkpoint(ref: str, task_name: str | None = None) -> tuple[Path, str, dict | None]:
    """A checkpoint, from a run id (`tr_…`, its last checkpoint), a run directory, or a `.pt` file; and its task (from the
    run's record, else `task_name`)."""
    p = Path(ref).expanduser()
    rec = None
    if not p.exists() and (runs_dir() / ref).is_dir():
        p = runs_dir() / ref
    if p.is_dir():
        try:
            rec = json.loads((p / "run.json").read_text())
        except (OSError, ValueError):
            rec = None
        ck = (rec or {}).get("checkpoint")
        if not ck:
            pts = sorted(p.glob("model_*.pt"), key=lambda q: int(q.stem.split("_")[1]) if q.stem.split("_")[1].isdigit() else -1)
            ck = str(pts[-1]) if pts else None
        if not ck or not Path(ck).exists():
            raise Failure(f"No checkpoint in {tilde(p)}", detail="A run writes model_<iteration>.pt files; this one has none.",
                          actions=[f"{_prog()} train --list"], code=2)
        p = Path(ck)
    elif p.is_file():
        try:
            rec = json.loads((p.parent / "run.json").read_text())
        except (OSError, ValueError):
            rec = None
    else:
        raise Failure(f"No checkpoint {ref!r}", detail="Give a run id (tr_…), a run directory or a model_<iteration>.pt file.",
                      actions=[f"See the runs: ls {tilde(runs_dir())}"], code=2)
    name = task_name or (rec or {}).get("task")
    if not name:
        raise Failure(f"Which task is {tilde(p)} for?", detail="It is not in a run directory of tt-robotics train.",
                      actions=[f"{_prog()} sim --checkpoint {tilde(p)} --task cartpole"], code=2)
    t = train_task(name)
    if rec and task_name and rec.get("task") and rec["task"] != task_name:
        raise Failure(f"{tilde(p)} was trained on {rec['task']}, not {task_name}", code=2)
    return p.resolve(), t.name, rec


def _new_id(task_name: str) -> str:
    return time.strftime("sim_%Y%m%d-%H%M%S-", time.gmtime()) + task_name


def play(ref: str, ui: Ui, *, task_name: str | None = None, episodes: int | None = None, seed: int = 0, video: bool = True,
         out: Path | None = None, on_event: Callable[[dict], None] = lambda e: None) -> dict:
    """Play a trained checkpoint in its task's simulator: measure it, film it (SimResult)."""
    ckpt, name, rec = resolve_checkpoint(ref, task_name)
    t = train_task(name)
    t_tool = tool.ensure({"base", "sim", *t.needs}, ui)
    sid = _new_id(t.name)
    out = Path(out).expanduser().resolve() if out else sims_dir() / sid
    out.mkdir(parents=True, exist_ok=True)
    label = f"{(rec or {}).get('id') or ckpt.parent.name}/{ckpt.name}"
    spec = {"task": t.name, "env": t.env, "checkpoint": str(ckpt), "episodes": episodes or EPISODES[t.env], "seed": seed,
            "label": label, "video": str(out / f"{t.name}.mp4") if video else None}
    result = {"id": sid, "kind": "checkpoint", "task": t.name, "checkpoint": str(ckpt), "run": (rec or {}).get("id"),
              "trained_on": (rec or {}).get("where"), "where": f"the CPU: the policy with torch, in tt_rsl_rl's "
              f"{'MuJoCo G1' if t.env == 'g1' else t.env + ' environment'}", "episodes": spec["episodes"], "seed": seed,
              "state": "running", "metrics": None, "check": None, "video": None, "video_url": None, "dir": str(out),
              "log": str(out / "sim.log"), "elapsed_s": None, "error": None}
    _player(t_tool, spec, out, result, on_event)
    if result["video"] and out == sims_dir() / sid:   # the API serves the videos of results kept under DATA/sim
        result["video_url"] = video_url(sid)
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def video_url(sim_id: str) -> str:
    """Where a browser gets a playback's video: GET /api/robotics/sim/{id}/video (sim/api.py)."""
    return f"/api/robotics/sim/{sim_id}/video"


def _player(t_tool: tool.Tool, spec: dict, out: Path, result: dict, on_event: Callable[[dict], None]) -> None:
    """Run player.py with the tool's interpreter, follow its events and fill `result` (state, metrics, check, video, error)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "VIRTUAL_ENV", "UV_"))}
    env.update(PYTHONUNBUFFERED="1", MUJOCO_GL=env.get("MUJOCO_GL", "egl"))
    with (out / "sim.log").open("ab") as log:
        proc = subprocess.Popen([str(t_tool.python), "-I", str(PLAYER), json.dumps(spec)], stdout=subprocess.PIPE, stderr=log,
                                stdin=subprocess.DEVNULL, cwd=str(out), env=env, text=True, start_new_session=True)
    last = None
    try:
        assert proc.stdout is not None
        for line in proc.stdout:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            last = ev
            if ev.get("event") == "done":
                result.update(state="done", metrics=ev.get("metrics"), video=ev.get("video"), elapsed_s=ev.get("elapsed_s"))
                result["check"] = (ev.get("metrics") or {}).pop("check", None)
            on_event(ev)
        code = proc.wait()
    except KeyboardInterrupt:
        os.killpg(proc.pid, signal.SIGINT)
        proc.wait()
        code = 130
    if result["state"] != "done":
        err = last if last and last.get("event") == "error" else {}
        message = err.get("message") or f"the player exited with {code}"
        lines = [ln for ln in (out / "sim.log").read_text(errors="replace").splitlines() if ln.strip()]
        result.update(state="failed", error={"exit_code": code, "type": err.get("type"), "message": message,
                                             "evidence": evidence(lines, message)})


def evidence(lines: list[str], message: str) -> str:
    """The log's last words for a card: its last lines that are not a traceback's frames (`Traceback …`, `  File …`
    and their source lines), and nothing when they only repeat `message` (the card says it already; the frames are in
    the log the card names)."""
    said = [ln for ln in lines if not ln.startswith((" ", "\t", "Traceback ", "During handling", "The above exception"))]
    said = [ln for ln in said[-2:] if message.strip() not in ln]
    return "\n".join(said)[-600:]


def require_bridge(endpoint: str) -> None:
    """A Failure card unless `endpoint` is a bridge address something listens on: said at once, before the tool is
    installed or the player waits 30 s for a reply that cannot come (Nate's QB2 test, finding 20)."""
    import re

    if not re.fullmatch(r"(tcp://\S+:\d+|ipc://\S+)", endpoint):
        raise Failure(f"Not a bridge address: {endpoint!r}", detail="Like tcp://gpu-host:5555 or tcp://127.0.0.1:5555.", code=2)
    why = bridge_listens(endpoint)
    if why:
        raise Failure(f"No environment answers at {endpoint}", detail=why[:1].upper() + why[1:] + ".",
                      consequence="Nothing was checked.",
                      actions=["Start the server there: tt_rsl_rl's scripts/isaac_env_server.py",
                               "Or check the address: tcp://HOST:PORT, as the server printed it"])


def bridge_listens(endpoint: str, timeout_s: float = 3.0) -> str | None:
    """Why nothing can answer at a bridge address, before a 30 s wait for a reply that cannot come: "nothing listens"
    (TCP refused, no ipc socket) or "no answer" (no TCP handshake in `timeout_s`); None when something listens."""
    import socket

    kind, _, where = endpoint.partition("://")
    if kind == "ipc":
        return None if Path(where).exists() else f"there is no socket {where}"
    host, _, port = where.rpartition(":")
    try:
        with socket.create_connection((host.strip("[]") or "127.0.0.1", int(port)), timeout=timeout_s):
            return None
    except ConnectionRefusedError:
        return f"nothing listens on {host}:{port}"
    except (TimeoutError, socket.timeout):
        return f"{host}:{port} did not answer in {timeout_s:g} s"
    except (OSError, ValueError) as e:
        return f"{host}:{port} cannot be reached: {e}"


def check_env(endpoint: str, ui: Ui, *, steps: int = 50, seed: int = 0, timeout_s: float = 30.0, out: Path | None = None,
              on_event: Callable[[dict], None] = lambda e: None) -> dict:
    """Connect to an environment served over tt_rsl_rl's env bridge (Isaac Lab on a GPU host: its isaac_env_server.py)
    and check it with random actions: what it serves, shapes, dtypes, finite values, round trip (SimResult, kind "bridge").
    The server keeps running. Isaac Sim itself needs an NVIDIA GPU, which this box does not have (v3 D10)."""
    require_bridge(endpoint)
    t_tool = tool.ensure({"base", "sim"}, ui)
    sid = time.strftime("sim_%Y%m%d-%H%M%S-bridge", time.gmtime())
    out = Path(out).expanduser().resolve() if out else sims_dir() / sid
    out.mkdir(parents=True, exist_ok=True)
    spec = {"mode": "bridge", "endpoint": endpoint, "steps": steps, "seed": seed, "timeout_s": timeout_s}
    result = {"id": sid, "kind": "bridge", "endpoint": endpoint, "where": "the environment: the server's machine; random "
              "actions from here", "state": "running", "metrics": None, "check": None, "video": None, "dir": str(out),
              "log": str(out / "sim.log"), "elapsed_s": None, "error": None}
    _player(t_tool, spec, out, result, on_event)
    if result["state"] == "done" and not (result["metrics"] or {}).get("ok", False):
        result["state"] = "failed"
        result["error"] = {"exit_code": 0, "type": "BridgeCheck", "message": "; ".join(result["metrics"]["problems"][:3]),
                           "evidence": ""}
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def _slug(text: str) -> str:
    import re
    return re.sub(r"[^A-Za-z0-9._-]+", "-", text).strip("-")[:40] or "policy"


def run_policy_loop(model: str | None, ui: Ui, *, episodes: int = 1, seed: int = 0, seconds: float | None = None,
                    task_check: bool = False, requery: int | None = None, asynchronous: bool = True, video: bool = True,
                    out: Path | None = None, on_episode: Callable[[dict], None] = lambda e: None) -> dict:
    """A served policy (MODEL as `tt robotics spec` takes it) in a closed loop with the Robot Lab's scene, `episodes`
    full episodes (or `seconds` each) from `seed` on (SimResult, kind "policy"). The scene runs here on the CPU, the
    policy wherever it is served. Task success only with `task_check` (v3 D10)."""
    os.environ.setdefault("EGL_LOG_LEVEL", "fatal")   # Mesa's software EGL warns that it cannot open a GPU; there is none
    from tt_robotics_sim.gr00t import Unsupported, problems, served_episode

    from ...cli.policy import _connect, resolve_url

    url = resolve_url(model)
    client = _connect(url)
    info = client.info()
    raw = client.raw_info()
    inputs = info.inputs.model_dump(exclude_none=True)
    name = info.name or info.model
    bad = problems(inputs)
    if bad:
        raise Failure(f"{name} needs what the simulated scene cannot give", detail="; ".join(bad),
                      consequence="Nothing ran.", actions=[f"See what it takes: {_prog()} spec {model or url}"], code=7)
    health = client.health()
    device = (health.doc or {}).get("device") if isinstance(health.doc, dict) else None
    program = raw.get("program") or DEFAULT_PROGRAM

    def predict(body: dict) -> dict:
        r = client.predict(body)
        if not r.ok:
            detail = r.doc.get("error") if isinstance(r.doc, dict) else r.doc
            raise RuntimeError(f"HTTP {r.status}: {str(detail)[:300]}")
        return r.doc

    sid = time.strftime("sim_%Y%m%d-%H%M%S-", time.gmtime()) + _slug(str(name))
    out = Path(out).expanduser().resolve() if out else sims_dir() / sid
    out.mkdir(parents=True, exist_ok=True)
    result = {"id": sid, "kind": "policy", "model": model or url, "policy": info.model, "endpoint": url, "device": device,
              "contract": getattr(client, "contract", "full"), "program": program,
              "where": f"the Robot Lab's scene (MuJoCo) on this machine's CPU; the policy at {url}"
                       + (f" on {device}" if device else ""),
              "smoke_test": not task_check, "episodes": episodes, "seed": seed, "state": "running", "runs": [], "metrics": None,
              "check": None, "video": None, "video_url": None, "dir": str(out), "log": None, "elapsed_s": None,
              "error": None, "notes": [] if task_check else [SMOKE_NOTE]}
    t0 = time.monotonic()
    runs = []
    try:
        for i in range(episodes):
            ep = served_episode(program, inputs, predict, seed=seed + i, seconds=seconds, task_check=task_check,
                                requery=requery, asynchronous=asynchronous, video_every=VIDEO_EVERY if video and i == 0 else 0)
            frames = ep.pop("frames")
            if frames:
                from ...pipeline.video import write_frames_video

                path = out / f"{_slug(str(name))}.mp4"
                write_frames_video(frames, 30 / VIDEO_EVERY, path)
                result["video"] = str(path)
                if out == sims_dir() / sid:
                    result["video_url"] = video_url(sid)
            runs.append(ep)
            on_episode(ep)
    except Unsupported as e:                 # a reply the scene cannot apply (its groups differ from its /info)
        result.update(state="failed", error={"type": "Unsupported", "message": str(e)})
    finally:
        client.close()
    errors = [r["error"] for r in runs if r.get("error")]
    if result["state"] != "failed":
        result["state"] = "failed" if errors else "done"
        if errors:
            result["error"] = {"type": "PolicyServerLost", "message": errors[0]}
    result["runs"] = runs                    # each episode: steps, queries, holds, latencies, task check
    result["metrics"] = {"episodes": len(runs), "steps": sum(r["steps"] for r in runs),   # numbers only, as a checkpoint's
                         "queries": sum(r["answered"] for r in runs), "failed_queries": sum(r["failed"] for r in runs),
                         "holds": sum(r["holds"] for r in runs)}
    if task_check:
        result["check"] = {"rule": "the program's tasks are done: every object in its target at the end",
                           "passed": sum(1 for r in runs if r.get("success")), "of": len(runs)}
    result["elapsed_s"] = round(time.monotonic() - t0, 2)
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result

