# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Client side of the policy server: what a robot (or the simulator standing in for one) runs.

- `PolicyClient(url)`: `predict(obs)` with a timeout, `info()`, `health()`, and `parity_check()`, which
  sends the server's 8 recorded observations and compares the answers with the training framework's
  outputs (max abs error within 1e-4), so a wrong or stale model is refused before it moves anything.
- `RemoteController(client)`: the same `act(env)` as `PolicyController`, with ACT-style temporal
  ensembling over the chunks it received. A failed or timed-out query falls back on the earlier
  chunks that still cover this step; when none do, the arm holds its position with the gripper as it
  is; after `max_misses` consecutive misses (one second) it raises `PolicyServerLost`, and the episode
  ends as a failure. Counters: queries, timeouts, errors, fallbacks, holds, late (over one control
  period), latencies.
- `soak(url, spec, seconds)`: closed-loop episodes on the task's test seeds against the server for a
  fixed time, reporting success with an interval, latency p50/p99 and every counter.
"""

from __future__ import annotations

import math
import time

import numpy as np

from .features import CHUNK, OBS_DIM

CONTROL_PERIOD_MS = 1000.0 / 30


class PolicyServerLost(RuntimeError):
    """The policy server stopped answering for longer than the controller tolerates."""


class ParityError(RuntimeError):
    """The server's answers differ from the training framework's: wrong model, or a broken runtime."""


class PolicyClient:
    def __init__(self, url: str, timeout_s: float = 0.25):
        import httpx

        self.url = url.rstrip("/")
        self.timeout_s = timeout_s
        self._http = httpx.Client(base_url=self.url, timeout=timeout_s)
        self.latencies_ms: list[float] = []
        self.timeouts = 0
        self.errors = 0
        self.late = 0

    def close(self) -> None:
        self._http.close()

    def health(self) -> dict:
        return self._http.get("/health", timeout=max(self.timeout_s, 2.0)).json()

    def info(self) -> dict:
        return self._http.get("/info", timeout=max(self.timeout_s, 5.0)).json()

    def predict(self, obs: np.ndarray) -> np.ndarray:
        """[CHUNK, ACT_DIM] (dx, dy, dz, dyaw, p_close) or raises (httpx.TimeoutException, HTTPStatusError, ...)."""
        import httpx

        t0 = time.perf_counter()
        try:
            r = self._http.post("/predict", json={"obs": [float(v) for v in obs]})
            r.raise_for_status()
        except httpx.TimeoutException:
            self.timeouts += 1
            raise
        except httpx.HTTPError:
            self.errors += 1
            raise
        ms = 1000 * (time.perf_counter() - t0)
        self.latencies_ms.append(ms)
        if ms > CONTROL_PERIOD_MS:
            self.late += 1
        a = r.json()["actions"]
        return np.concatenate([np.asarray(a["tcp_delta"], dtype=np.float32),
                               np.asarray(a["yaw_delta"], dtype=np.float32)[:, None],
                               np.asarray(a["gripper"], dtype=np.float32)[:, None]], axis=1)

    def parity_check(self) -> dict:
        """Send the server's own parity observations; compare with its reference outputs. Raises ParityError."""
        info = self.info()
        par = info.get("parity") or {}
        obs = np.asarray(par.get("obs") or [], dtype=np.float32)
        ref = np.asarray(par.get("reference") or [], dtype=np.float32)
        if obs.ndim != 2 or obs.shape[1] != OBS_DIM or len(obs) == 0:
            raise ParityError("the server publishes no parity samples")
        got = np.stack([self.predict(o) for o in obs])
        err = float(np.max(np.abs(got - ref)))
        tol = float(par.get("tolerance") or 1e-4)
        out = {"samples": int(len(obs)), "max_abs_err": err, "tolerance": tol, "ok": err <= tol,
               "sha256": info.get("sha256"), "backend": info.get("backend")}
        if not out["ok"]:
            raise ParityError(f"server answers differ from the reference by {err:.2e} (tolerance {tol:.0e})")
        return out

    def stats(self) -> dict:
        lat = np.asarray(self.latencies_ms) if self.latencies_ms else np.zeros(1)
        return {"queries": len(self.latencies_ms) + self.timeouts + self.errors, "timeouts": self.timeouts,
                "errors": self.errors, "late": self.late,
                "latency_ms": {"p50": round(float(np.percentile(lat, 50)), 3),
                               "p99": round(float(np.percentile(lat, 99)), 3), "max": round(float(lat.max()), 3)}}


class RemoteController:
    """`act(env) -> (tcp target, yaw goal, grip)` from a policy server, robust to a slow or absent server."""

    def __init__(self, client: PolicyClient, observer=None, ensemble: float = 0.25, max_misses: int = 30):
        self.client = client
        self.observer = observer
        self.ensemble = ensemble
        self.max_misses = max_misses
        self.chunk = CHUNK
        self.fallbacks = 0
        self.holds = 0
        self.reset()

    def reset(self) -> None:
        self.history: list[tuple[int, np.ndarray, np.ndarray]] = []
        self.step = 0
        self.misses = 0

    def _observe(self, env) -> np.ndarray:
        if self.observer is not None:
            return self.observer(env)
        from .features import observe
        return observe(env)

    def act(self, env) -> tuple[np.ndarray, float, float]:
        obs = self._observe(env)
        tcp, yaw = env.tcp_pos(), env.gripper_yaw()
        try:
            chunk = self.client.predict(obs)
            targets = np.concatenate([tcp + chunk[:, :3], (yaw + chunk[:, 3])[:, None]], axis=1)
            self.history.append((self.step, targets, chunk[:, 4]))
            self.misses = 0
        except Exception:  # noqa: BLE001 - any failed query: fall back, then hold, then give up
            self.misses += 1
            if self.misses > self.max_misses:
                raise PolicyServerLost(f"no answer from {self.client.url} for {self.misses} control steps") from None
            self.fallbacks += 1
        self.history = [h for h in self.history if self.step - h[0] < self.chunk]
        if not self.history:
            self.holds += 1
            self.step += 1
            return tcp, yaw, float(env.grip_cmd)
        n = len(self.history)
        ws = np.array([math.exp(-self.ensemble * (n - 1 - i)) for i in range(n)]) if self.ensemble > 0 else \
            np.eye(1, n, n - 1)[0]
        ws = ws / ws.sum()
        ps = np.array([tg[self.step - s] for s, tg, _ in self.history])
        gs = np.array([gr[self.step - s] for s, _, gr in self.history])
        pos = (ws[:, None] * ps[:, :3]).sum(0)
        ref = ps[-1, 3]
        ygoal = ref + float((ws * (((ps[:, 3] - ref) + np.pi / 2) % np.pi - np.pi / 2)).sum())
        grip = float((ws * gs).sum())
        self.step += 1
        return pos, float(ygoal), 1.0 if grip > 0.5 else 0.0

    def counters(self) -> dict:
        return {"fallbacks": self.fallbacks, "holds": self.holds}


def soak(url: str, spec: dict, seconds: float, timeout_s: float = 0.25, stop=None, on_episode=None) -> dict:
    """Closed-loop episodes against the server for `seconds`, cycling the task's test_id seeds."""
    from . import stats
    from .control import check
    from .randomize import variation
    from .runner import run_episode
    from .task import horizon_seconds, split_seeds, validate

    spec = validate(spec)
    seeds = split_seeds(spec, "test_id")
    client = PolicyClient(url, timeout_s)
    t0 = time.time()
    parity = client.parity_check()
    rows: list[dict] = []
    counters = {"fallbacks": 0, "holds": 0, "lost": 0}
    try:
        while time.time() - t0 < seconds:
            check(stop)
            seed = seeds[len(rows) % len(seeds)]
            r = run_episode(spec["program"], "remote", seed, remote_client=client,
                            max_seconds=horizon_seconds(spec), variation=variation(spec, "test_id", seed))
            for k in ("fallbacks", "holds"):
                counters[k] += int((r.get("remote") or {}).get(k, 0))
            counters["lost"] += int(r.get("reason") == "policy server unavailable")
            rows.append({"seed": seed, "success": bool(r["success"]), "reason": r.get("reason"),
                         "seconds": r.get("seconds")})
            if on_episode:
                on_episode(len(rows), rows[-1], client.stats())
    finally:
        client.close()
    k = sum(r["success"] for r in rows)
    return {"url": url, "seconds": round(time.time() - t0, 1), "episodes": len(rows),
            "success": stats.rate(k, len(rows)), "parity": parity, **client.stats(), **counters,
            "failed_seeds": [r["seed"] for r in rows if not r["success"]]}


__all__ = ["PolicyClient", "RemoteController", "PolicyServerLost", "ParityError", "soak"]
