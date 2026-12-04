# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`RemoteEnv`: an `EpisodeEnv` on the other end of the bridge, and `check(endpoint)`.

A call that gets no reply within `timeout_s` raises `BridgeTimeout` (and the socket is rebuilt, since a
ZeroMQ REQ socket cannot send again without a reply); an error reply raises `RemoteError` with the
server's message.
"""

from __future__ import annotations

import time

import numpy as np

from .protocol import ACTION, OBS, STATE, decode, encode


class BridgeTimeout(TimeoutError):
    """The bridge server did not answer in time."""


class RemoteError(RuntimeError):
    """The bridge server answered with an error."""


class RemoteEnv:
    def __init__(self, endpoint: str, timeout_s: float = 5.0):
        import zmq

        self.endpoint = endpoint
        self.timeout_s = timeout_s
        self.ctx = zmq.Context.instance()
        self.sock = None
        self.bytes_sent = 0
        self.bytes_received = 0
        self.latencies_ms: list[float] = []
        self._connect()

    def _connect(self) -> None:
        import zmq

        if self.sock is not None:
            self.sock.close(0)
        self.sock = self.ctx.socket(zmq.REQ)
        self.sock.setsockopt(zmq.LINGER, 0)
        self.sock.connect(self.endpoint)

    def _call(self, header: dict, arrays: dict | None = None) -> tuple[dict, dict]:
        import zmq

        frames = encode(header, arrays)
        t0 = time.perf_counter()
        self.sock.send_multipart(frames)
        self.bytes_sent += sum(len(f) for f in frames)
        if not self.sock.poll(int(self.timeout_s * 1000), zmq.POLLIN):
            self._connect()
            raise BridgeTimeout(f"no reply from {self.endpoint} to '{header.get('op')}' within {self.timeout_s:g} s")
        reply = self.sock.recv_multipart()
        self.latencies_ms.append(1000 * (time.perf_counter() - t0))
        self.bytes_received += sum(len(f) for f in reply)
        head, arrs = decode(reply)
        if not head.get("ok"):
            raise RemoteError(head.get("error") or "the server reported an error")
        return head, arrs

    def info(self) -> dict:
        head, _ = self._call({"op": "info"})
        return {k: v for k, v in head.items() if k not in ("ok", "v")}

    def reset(self, seed: int, split: str = "test_id") -> tuple[np.ndarray, np.ndarray]:
        _, a = self._call({"op": "reset", "seed": int(seed), "split": split})
        return a[OBS], a[STATE]

    def step(self, action) -> tuple[np.ndarray, np.ndarray, bool, dict]:
        head, a = self._call({"op": "step"}, {ACTION: np.asarray(action, dtype=np.float32)})
        return a[OBS], a[STATE], bool(head["done"]), head["info"]

    def close(self) -> None:
        try:
            self._call({"op": "close"})
        except (BridgeTimeout, RemoteError):
            pass
        self.sock.close(0)


def check(endpoint: str, steps: int = 50, seed: int = 3_000_000, timeout_s: float = 5.0) -> dict:
    """Talk to a bridge server: protocol, shapes, dtypes, finiteness, round trip, bytes per step. The arm holds
    still (each step commands the current TCP and yaw, gripper open)."""
    env = RemoteEnv(endpoint, timeout_s)
    try:
        info = env.info()
        obs, state = env.reset(seed)
        problems = []
        n = 0
        b0 = env.bytes_sent + env.bytes_received
        lat0 = len(env.latencies_ms)
        for _ in range(steps):
            action = np.array([*state[:3], state[3], 0.0], dtype=np.float32)
            obs, state, done, _ = env.step(action)
            n += 1
            if obs.shape != (info["obs_dim"],) or obs.dtype != np.float32:
                problems.append(f"obs is {obs.dtype}{list(obs.shape)}, expected float32[{info['obs_dim']}]")
            if not (np.isfinite(obs).all() and np.isfinite(state).all()):
                problems.append("non-finite values in obs or state")
            if done:
                break
        lat = np.array(env.latencies_ms[lat0:]) if len(env.latencies_ms) > lat0 else np.zeros(1)
        return {"ok": not problems, "endpoint": endpoint, "protocol": 1, "task_hash": info["task_hash"],
                "observation": info["observation"], "obs": f"float32[{info['obs_dim']}]",
                "state": f"float32[{len(state)}]", "action": "float32[5]", "steps": n,
                "round_trip_ms": {"p50": round(float(np.percentile(lat, 50)), 3), "p99": round(float(np.percentile(lat, 99)), 3)},
                "bytes_per_step": round((env.bytes_sent + env.bytes_received - b0) / max(1, n)),
                "problems": problems[:5]}
    finally:
        env.close()
