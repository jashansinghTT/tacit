# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Policy export and serving: ONNX with the normalisation inside, and a small HTTP policy server.

    export_onnx("run/best.pt", "run/policy.onnx")        # + policy.onnx.json (schema, parity samples)
    python -m tt_robotics_sim.serve --policy run/best.pt --port 21031

The server (stdlib `http.server`, so the sim needs no web framework) answers:

- `POST /predict` `{"obs": [OBS_DIM floats]}` -> `{"actions": {"tcp_delta": [[dx, dy, dz] x H],
  "yaw_delta": [H], "gripper": [H]}, "action_horizon": H, "timing_ms": {"decode", "infer", "total"}}`
  (GR00T's bundle shape: actions by group, a horizon and a timing breakdown), 400 on a bad request;
- `GET /health` -> `{"ok": true, "policy", "backend", "requests", "errors"}`;
- `GET /info` -> the observation and action schema, the program, the task hash, the observation mode,
  the model's sha256, and 8 parity samples (observations with the training framework's outputs) that a
  client checks at connect.

Inference runs on ONNX Runtime (one thread) when the `serve` extra is installed, else on torch.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

from .features import ACT_DIM, CHUNK, OBS_DIM

OBS_NAMES = (["tcp_x", "tcp_y", "tcp_z", "finger_width", "yaw_to_goal", "goal_dx", "goal_dy", "goal_dz",
              "target_dx", "target_dy", "target_dz", "part_half_z", "part_half_width", "gripper_command",
              "phase_pick", "phase_place", "phase_done"] + [f"task_{i}" for i in range(OBS_DIM - 17)])
PARITY_SAMPLES = 8
PARITY_TOL = 1e-4


def _sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load(policy_path):
    import torch

    from .policy import FORMAT, FORMATS, ChunkMLP

    ck = torch.load(policy_path, map_location="cpu", weights_only=False)
    if ck.get("format") not in FORMATS:
        raise ValueError(f"{policy_path}: not a {FORMAT} checkpoint")
    cfg = ck["config"]
    model = ChunkMLP(cfg["obs_dim"], cfg["chunk"], cfg["act_dim"], cfg["hidden"], cfg["layers"])
    model.load_state_dict(ck["state_dict"])
    model.eval()
    return ck, model


def _exportable(ck, model):
    """The policy with its normalisation: raw observation in, de-normalised chunk out (gripper as probability)."""
    import torch
    from torch import nn

    class Exported(nn.Module):
        def __init__(self):
            super().__init__()
            self.net = model
            self.register_buffer("obs_mean", torch.as_tensor(ck["obs_mean"], dtype=torch.float32))
            self.register_buffer("obs_std", torch.as_tensor(ck["obs_std"], dtype=torch.float32))
            self.register_buffer("act_mean", torch.as_tensor(ck["act_mean"], dtype=torch.float32))
            self.register_buffer("act_std", torch.as_tensor(ck["act_std"], dtype=torch.float32))

        def forward(self, obs):
            out = self.net((obs - self.obs_mean) / self.obs_std)
            cont = out[..., :4] * self.act_std + self.act_mean
            grip = torch.sigmoid(out[..., 4:5])
            return torch.cat([cont, grip], dim=-1)

    return Exported().eval()


def reference_outputs(policy_path, obs: np.ndarray) -> np.ndarray:
    """The training framework's (torch) chunk for each observation: [N, CHUNK, ACT_DIM]."""
    import torch

    ck, model = _load(policy_path)
    m = _exportable(ck, model)
    with torch.no_grad():
        return m(torch.as_tensor(obs, dtype=torch.float32)).numpy()


def parity_observations(n: int = PARITY_SAMPLES, seed: int = 0) -> np.ndarray:
    """Observations from a scripted episode (realistic inputs, not random noise)."""
    from .env import SimEnv
    from .expert import ScriptedExpert
    from .features import observe

    example = Path(__file__).resolve().parents[1] / "examples" / "sort2.json"     # absent from a wheel
    prog = json.loads(example.read_text()) if example.exists() else [{"op": "pick", "object": "part"},
                                                                     {"op": "place", "target": "tray"}]
    env = SimEnv(prog, seed=seed)
    ex = ScriptedExpert(env)
    out = []
    for k in range(n * 40):
        if k % 40 == 0:
            out.append(observe(env))
        a = ex.act()
        env.step_ee(a.pos, a.yaw, a.grip)
    return np.asarray(out, dtype=np.float32)


def export_onnx(policy_path, out_path, obs: np.ndarray | None = None) -> dict:
    """Write `out_path` (ONNX, batch 1) and `<out_path>.json` (schema + parity samples). Returns the sidecar,
    with `parity.max_abs_err` between ONNX Runtime and torch when ONNX Runtime is installed."""
    import torch

    ck, model = _load(policy_path)
    m = _exportable(ck, model)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # The TorchScript exporter (deprecated, still shipped): the torch.export one needs onnxscript as well,
    # and this MLP has no control flow for it to gain on. Parity below checks the result either way.
    torch.onnx.export(m, (torch.zeros(1, OBS_DIM),), str(out_path), input_names=["obs"], output_names=["chunk"],
                      opset_version=17, dynamo=False)
    obs = parity_observations() if obs is None else np.asarray(obs, dtype=np.float32)
    ref = reference_outputs(policy_path, obs)
    err = None
    try:
        import onnxruntime as ort

        sess = _session(out_path, ort)
        got = np.concatenate([sess.run(None, {"obs": o[None]})[0] for o in obs])
        err = float(np.max(np.abs(got - ref)))
    except ImportError:
        pass
    side = info_for(policy_path, ck) | {
        "onnx": {"path": out_path.name, "sha256": _sha256(out_path), "opset": 17, "input": "obs [1, %d]" % OBS_DIM,
                 "output": "chunk [1, %d, %d]" % (CHUNK, ACT_DIM)},
        "parity": {"obs": obs.tolist(), "reference": ref.tolist(), "max_abs_err": err, "tolerance": PARITY_TOL},
    }
    Path(str(out_path) + ".json").write_text(json.dumps(side))
    return side


def info_for(policy_path, ck=None) -> dict:
    if ck is None:
        ck, _ = _load(policy_path)
    return {
        "format": ck.get("format"), "policy": ck.get("policy", "bc-mlp"),
        "observation": {"mode": ck.get("observation", "privileged"), "dim": OBS_DIM, "names": OBS_NAMES},
        "action": {"horizon": CHUNK, "groups": {"tcp_delta": "metres, target minus current TCP, robot base frame",
                                                "yaw_delta": "radians, gripper yaw goal minus current yaw",
                                                "gripper": "probability of closing (close above 0.5)"},
                   "relative_to": "the TCP and yaw at the time of the query"},
        "program": ck.get("program"), "task_hash": ck.get("task_hash"), "trained_on": ck.get("trained_on"),
        "control_hz": 30, "sha256": _sha256(policy_path),
    }


def _session(path, ort):
    so = ort.SessionOptions()
    so.intra_op_num_threads = 1
    so.inter_op_num_threads = 1
    return ort.InferenceSession(str(path), sess_options=so, providers=["CPUExecutionProvider"])


class Backend:
    """`run(obs [OBS_DIM]) -> chunk [CHUNK, ACT_DIM]` on ONNX Runtime (if installed and exported) or torch."""

    def __init__(self, policy_path, onnx_path=None):
        self.policy_path = str(policy_path)
        self.name = "torch"
        self._lock = threading.Lock()
        self._ort = None
        if onnx_path is not None:
            try:
                import onnxruntime as ort
                self._ort = _session(onnx_path, ort)
                self.name = "onnxruntime"
            except ImportError:
                pass
        if self._ort is None:
            import torch
            torch.set_num_threads(1)
            ck, model = _load(policy_path)
            self._torch = _exportable(ck, model)

    def run(self, obs: np.ndarray) -> np.ndarray:
        x = np.asarray(obs, dtype=np.float32).reshape(1, OBS_DIM)
        if self._ort is not None:
            return self._ort.run(None, {"obs": x})[0][0]
        import torch
        with self._lock, torch.no_grad():
            return self._torch(torch.from_numpy(x)).numpy()[0]


class PolicyServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, addr, backend: Backend, info: dict):
        self.backend = backend
        self.info = info
        self.requests = 0
        self.errors = 0
        self.started = time.time()
        self.stall_s = 0.0             # test hook: delay every /predict (fault injection)
        super().__init__(addr, _Handler)


class _Handler(BaseHTTPRequestHandler):
    server: PolicyServer
    protocol_version = "HTTP/1.1"

    def setup(self):
        super().setup()
        # Headers and body go out as two writes: without this, Nagle plus the client's delayed ACK
        # add about 40 ms to every answer.
        self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

    def log_message(self, fmt, *args):  # quiet: one line per request would drown the logs
        return

    def _send(self, code: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):  # noqa: N802
        s = self.server
        if self.path == "/health":
            self._send(200, {"ok": True, "policy": s.info.get("sha256"), "backend": s.backend.name,
                             "requests": s.requests, "errors": s.errors, "uptime_s": round(time.time() - s.started, 1)})
        elif self.path == "/info":
            self._send(200, {**s.info, "backend": s.backend.name})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):  # noqa: N802
        s = self.server
        if self.path != "/predict":
            self._send(404, {"error": "not found"})
            return
        t0 = time.perf_counter()
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}")
            obs = np.asarray(body.get("obs"), dtype=np.float32)
            if obs.shape != (OBS_DIM,) or not np.isfinite(obs).all():
                raise ValueError(f"obs must be {OBS_DIM} finite numbers")
        except (ValueError, TypeError) as e:
            s.errors += 1
            self._send(400, {"error": str(e)})
            return
        t1 = time.perf_counter()
        if s.stall_s:
            time.sleep(s.stall_s)
        chunk = s.backend.run(obs)
        t2 = time.perf_counter()
        s.requests += 1
        self._send(200, {"actions": {"tcp_delta": chunk[:, :3].tolist(), "yaw_delta": chunk[:, 3].tolist(),
                                     "gripper": chunk[:, 4].tolist()},
                         "action_horizon": int(chunk.shape[0]),
                         "timing_ms": {"decode": round(1000 * (t1 - t0), 3), "infer": round(1000 * (t2 - t1), 3),
                                       "total": round(1000 * (time.perf_counter() - t0), 3)}})


def onnx_unavailable(e: BaseException) -> bool:
    """True when an error only means the ONNX packages are not installed (the `serve` extra)."""
    return isinstance(e, ImportError) or (isinstance(e, RuntimeError) and "onnx" in str(e).lower()
                                          and "not installed" in str(e).lower())


def make_server(policy_path, host: str = "127.0.0.1", port: int = 21031, onnx: bool = True) -> PolicyServer:
    """A ready server (not yet serving). Exports ONNX next to the policy if asked and not there yet; without
    the ONNX packages it serves torch and says so (`/info` `note`), never fails for that."""
    policy_path = Path(policy_path)
    onnx_path = None
    info = info_for(policy_path)
    note = None
    if onnx:
        onnx_path = policy_path.with_suffix(".onnx")
        side = Path(str(onnx_path) + ".json")
        try:
            if not (onnx_path.exists() and side.exists()
                    and json.loads(side.read_text()).get("sha256") == info["sha256"]):
                export_onnx(policy_path, onnx_path)
            info = json.loads(side.read_text())
        except Exception as e:  # noqa: BLE001 - only a missing package is tolerated
            if not onnx_unavailable(e):
                raise
            onnx_path = None
            note = f"ONNX is not available here ({e}); serving with torch. Install the serve extra for ONNX Runtime."
    if onnx_path is None:
        obs = parity_observations()
        info = info | {"parity": {"obs": obs.tolist(), "reference": reference_outputs(policy_path, obs).tolist(),
                                  "max_abs_err": 0.0, "tolerance": PARITY_TOL}}
    backend = Backend(policy_path, onnx_path)
    if backend.name != "onnxruntime" and onnx and note is None:
        note = "ONNX Runtime is not installed; serving the ONNX-exported policy's torch original"
    if note:
        info = {**info, "note": note}
    return PolicyServer((host, port), backend, info)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m tt_robotics_sim.serve", description="Serve a TT-Robotics policy over HTTP.")
    ap.add_argument("--policy", required=True, help="policy file (best.pt)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=21031)
    ap.add_argument("--no-onnx", action="store_true", help="serve with torch instead of ONNX Runtime")
    args = ap.parse_args(argv)
    srv = make_server(args.policy, args.host, args.port, onnx=not args.no_onnx)
    print(json.dumps({"ready": True, "url": f"http://{args.host}:{srv.server_address[1]}",
                      "backend": srv.backend.name, **({"note": srv.info["note"]} if srv.info.get("note") else {})}),
          flush=True)
    try:
        srv.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
