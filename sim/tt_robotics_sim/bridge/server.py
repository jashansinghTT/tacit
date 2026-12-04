# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Serve a task's `EpisodeEnv` over ZeroMQ (one client at a time; REQ/REP).

    python -m tt_robotics_sim.bridge.server --task task.json --endpoint tcp://*:5555

A request that fails (an unknown op, a bad array, a step before reset) gets `{"ok": false, "error"}` and the
server keeps serving: the client sees the remote error, nothing hangs.
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time

from .env import EpisodeEnv
from .protocol import ACTION, OBS, STATE, ProtocolError, decode, encode


class BridgeServer:
    def __init__(self, spec: dict, endpoint: str = "tcp://127.0.0.1:5555", env: EpisodeEnv | None = None):
        """Serve `env` (default: the task on TT-Robotics' MuJoCo sim; see `tt_robotics_sim.bridge.external` for others)."""
        import zmq

        self.env = env if env is not None else EpisodeEnv(spec)
        self.ctx = zmq.Context.instance()
        self.sock = self.ctx.socket(zmq.REP)
        self.sock.setsockopt(zmq.LINGER, 0)
        if endpoint.endswith(":0"):
            port = self.sock.bind_to_random_port(endpoint.rsplit(":", 1)[0])
            endpoint = f"{endpoint.rsplit(':', 1)[0]}:{port}"
        else:
            self.sock.bind(endpoint)
        self.endpoint = endpoint.replace("*", "127.0.0.1")
        self.requests = 0
        self.errors = 0
        self.stop_event = threading.Event()
        self._serving = False

    def handle(self, frames: list[bytes]) -> list[bytes]:
        try:
            req, arrays = decode(frames)
            op = req.get("op")
            if op == "info":
                return encode({"ok": True, **self.env.info()})
            if op == "reset":
                obs, state = self.env.reset(int(req.get("seed", 0)), str(req.get("split", "test_id")))
                return encode({"ok": True}, {OBS: obs, STATE: state})
            if op == "step":
                if ACTION not in arrays:
                    raise ProtocolError("step needs an 'action' array")
                obs, state, done, info = self.env.step(arrays[ACTION])
                return encode({"ok": True, "done": done, "info": info}, {OBS: obs, STATE: state})
            if op == "close":
                return encode({"ok": True})
            raise ProtocolError(f"unknown op {op!r} (info, reset, step, close)")
        except Exception as e:  # noqa: BLE001 - every failure goes back to the client as an error reply
            self.errors += 1
            return encode({"ok": False, "error": f"{type(e).__name__}: {e}"})

    def serve_forever(self, poll_ms: int = 200) -> None:
        """Serve until `close()`. The socket belongs to this thread (ZeroMQ sockets are not thread-safe), so it
        is closed here on the way out."""
        import zmq

        self._serving = True
        poller = zmq.Poller()
        poller.register(self.sock, zmq.POLLIN)
        try:
            while not self.stop_event.is_set():
                if dict(poller.poll(poll_ms)).get(self.sock):
                    frames = self.sock.recv_multipart()
                    self.requests += 1
                    self.sock.send_multipart(self.handle(frames))
        finally:
            self.sock.close(0)

    def close(self) -> None:
        """Stop serving; a server that never served closes its socket here."""
        self.stop_event.set()
        if not self._serving:
            self.sock.close(0)


def main(argv=None) -> int:
    from ..task import load

    ap = argparse.ArgumentParser(prog="python -m tt_robotics_sim.bridge.server",
                                 description="Serve a task's simulated episodes over ZeroMQ.")
    ap.add_argument("--task", required=True, help="task.json")
    ap.add_argument("--endpoint", default="tcp://127.0.0.1:5555")
    args = ap.parse_args(argv)
    srv = BridgeServer(load(args.task), args.endpoint)
    print(json.dumps({"serving": srv.endpoint, **{k: srv.env.info()[k] for k in ("task_hash", "observation")}}),
          flush=True)
    t0 = time.time()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.close()
        print(json.dumps({"requests": srv.requests, "errors": srv.errors, "seconds": round(time.time() - t0, 1)}),
              file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
