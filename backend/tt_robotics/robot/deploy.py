# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Deploy: serve a trained policy on this box (CPU, ONNX Runtime) and check it before anyone uses it.

One deployment at a time, on the robot policy server's port (CONTRACT 6: 21031). Starting one runs
`python -m tt_robotics_sim.serve --policy <run>/best.pt --port P` as a child of the app, waits for
`/health`, checks parity (the server's answers against the training framework's on 8 recorded
observations) and measures latency, and records it in `<data>/robot/deploy.json`. Stopping it stops
only that process (its pid and command line must match what was recorded). The app stops it on
shutdown too.
"""
from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

from ..config import DATA
from ..storage import new_id, read_json, write_json
from . import runs

PORT = 21031
READY_TIMEOUT_S = 60.0
RELEASE_TIMEOUT_S = 15.0      # how long our own stopped server may take to let go of its port


def state_path() -> Path:
    return DATA / "robot" / "deploy.json"


def _alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    try:
        cmd = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode()
    except OSError:
        return True
    return "tt_robotics_sim.serve" in cmd or "tacit_sim.serve" in cmd   # the latter: started by an older version


def current() -> dict | None:
    """The recorded deployment with a fresh health flag, or None."""
    st = read_json(state_path())
    if not st:
        return None
    st["running"] = _alive(st.get("pid"))
    st["healthy"] = st["running"] and _health(st["url"])
    return st


def port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def _health(url: str) -> bool:
    import httpx
    try:
        return bool(httpx.get(f"{url}/health", timeout=1.0).json().get("ok"))
    except Exception:  # noqa: BLE001 - any failure is "not healthy"
        return False


def start(run_id: str, port: int = PORT, log=print, stop=None) -> dict:
    """Start serving `run_id` (blocking; run it in a thread). Replaces a deployment this app started."""
    hit = runs.find(run_id)
    if not hit or runs.kind_of(run_id) != "tr":
        raise ValueError(f"no training run {run_id}")
    skill_id, run_dir = hit
    policy = run_dir / "best.pt"
    if not policy.exists():
        raise ValueError(f"run {run_id} has no best.pt yet")
    old = current()
    if old and old.get("running"):
        log(f"Stopping the deployment of {old.get('run_id')} first")
        stop_deployment()
    if port_in_use(port) and not (old and old.get("port") == port and _port_released(port)):
        raise RuntimeError(f"port {port} is in use by something TT-Robotics did not start; free it or pass another port")
    logs = DATA / "robot" / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    dep_id = new_id("dp")
    log_file = logs / f"{dep_id}.log"
    cmd = [sys.executable, "-m", "tt_robotics_sim.serve", "--policy", str(policy), "--host", "127.0.0.1", "--port", str(port)]
    t0 = time.time()
    with log_file.open("ab") as out:
        proc = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                env={**os.environ, "OMP_NUM_THREADS": "1"})
    url = f"http://127.0.0.1:{port}"
    st = {"id": dep_id, "run_id": run_id, "skill_id": skill_id, "target": "cpu", "port": port, "url": url,
          "pid": proc.pid, "cmd": cmd, "log": str(log_file), "started_at": runs._now(), "parity": None,
          "latency_ms": None, "healthy": False}
    write_json(state_path(), st)
    log(f"Started the policy server (pid {proc.pid}) on {url}; exporting ONNX and loading")
    while not _health(url):
        if proc.poll() is not None:
            raise RuntimeError(f"the policy server exited with code {proc.returncode}; see {log_file}")
        if time.time() - t0 > READY_TIMEOUT_S or (stop is not None and stop()):
            _terminate(proc.pid)
            raise RuntimeError(f"the policy server was not ready within {READY_TIMEOUT_S:.0f} s; see {log_file}")
        time.sleep(0.2)
    ready_s = round(time.time() - t0, 2)
    log(f"Ready in {ready_s} s; checking parity")
    from tt_robotics_sim.client import PolicyClient
    from tt_robotics_sim.serve import parity_observations

    client = PolicyClient(url, timeout_s=2.0)
    try:
        note = client.info().get("note")
        if note:
            log(note)                       # e.g. serving with torch: the ONNX packages are not installed
        parity = client.parity_check()
        log(f"Parity: max error {parity['max_abs_err']:.1e} over {parity['samples']} observations (tolerance "
            f"{parity['tolerance']:.0e}) on {parity['backend']}")
        client.latencies_ms.clear()
        for o in parity_observations(8):
            for _ in range(12):
                client.predict(o)
        lat = client.stats()["latency_ms"]
        log(f"Latency over {len(client.latencies_ms)} queries: p50 {lat['p50']:.2f} ms, p99 {lat['p99']:.2f} ms")
    finally:
        client.close()
    st.update(parity=parity, latency_ms={"p50": lat["p50"], "p99": lat["p99"]}, ready_s=ready_s, healthy=True,
              backend=parity.get("backend"), note=note)
    write_json(state_path(), st)
    return st


def _port_released(port: int, timeout_s: float = RELEASE_TIMEOUT_S) -> bool:
    """Wait for our own (stopped or stopping) server's port to be free. An exiting process drops its command line
    before the kernel closes its sockets, so under load the port can outlive the process check by seconds."""
    deadline = time.monotonic() + timeout_s
    while port_in_use(port):
        if time.monotonic() > deadline:
            return False
        time.sleep(0.1)
    return True


def _terminate(pid: int) -> None:
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        return
    for _ in range(50):
        if not _alive(pid):
            return
        time.sleep(0.1)
    try:
        os.kill(pid, signal.SIGKILL)
    except OSError:
        return
    for _ in range(20):                  # SIGKILL is asynchronous too: give it a moment to land
        if not _alive(pid):
            return
        time.sleep(0.1)


def stop_deployment() -> dict | None:
    """Stop the recorded deployment if its process is the one this app started. Returns what was stopped."""
    st = read_json(state_path())
    if not st:
        return None
    if _alive(st.get("pid")):
        _terminate(st["pid"])
    st.update(running=False, healthy=False, stopped_at=runs._now())
    write_json(state_path(), st)
    return st


def stop_on_shutdown() -> None:
    try:
        stop_deployment()
    except Exception:  # noqa: BLE001 - shutdown must not fail on this
        pass


def public(st: dict | None) -> dict | None:
    """The CONTRACT 3 shape (plus the details the UI shows)."""
    if not st:
        return None
    keys = ("id", "run_id", "skill_id", "target", "url", "port", "healthy", "running", "backend", "note", "parity",
            "latency_ms", "ready_s", "started_at", "stopped_at", "log", "soak")
    return {k: st.get(k) for k in keys}


def record_soak(result: dict) -> None:
    st = read_json(state_path()) or {}
    st["soak"] = result
    write_json(state_path(), st)

