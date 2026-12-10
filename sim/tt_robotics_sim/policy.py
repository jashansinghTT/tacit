# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Behaviour-cloning policy: an MLP that maps the observation to a chunk of TCP commands.

Training (`train_policy`) and closed-loop use (`PolicyController`) live here. The file at
`policy_path` is a torch checkpoint with the weights, normalisation statistics and config, so
it is self-contained.
"""

from __future__ import annotations

import json
import math
import os
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

from .env import SimEnv
from .features import ACT_DIM, CHUNK, OBS_DIM, chunk_labels, observe

FORMAT = "tt-robotics-bc-chunk-mlp/1"
#: What a policy file may say it is: FORMAT, or the name it had before the rename (runs made by Tacit).
FORMATS = (FORMAT, "tacit-bc-chunk-mlp/1")

# Torch threads for training and inference. The model is small, so 2 threads lose little on a
# quiet host and win big on a busy one: at load average 50 on this 16-core box, 8 threads took
# 68 s per epoch (OpenMP threads spin waiting for cores) and 2 threads 5.5 s.
TORCH_THREADS = int(os.environ.get("TT_ROBOTICS_SIM_TORCH_THREADS", "2"))
# Frames per training epoch (a random sample each epoch). 200 sort2 demos have about 110k
# frames, a five-part program 280k; capping keeps training within minutes on a busy host.
EPOCH_SAMPLES = 60_000


def _set_threads(n: int | None) -> None:
    n = max(1, n or TORCH_THREADS)
    if torch.get_num_threads() != n:
        torch.set_num_threads(n)


class ChunkMLP(nn.Module):
    def __init__(self, obs_dim: int = OBS_DIM, chunk: int = CHUNK, act_dim: int = ACT_DIM,
                 hidden: int = 512, layers: int = 3):
        super().__init__()
        mods: list[nn.Module] = []
        d = obs_dim
        for _ in range(layers):
            mods += [nn.Linear(d, hidden), nn.LayerNorm(hidden), nn.GELU()]
            d = hidden
        mods.append(nn.Linear(d, chunk * act_dim))
        self.net = nn.Sequential(*mods)
        self.chunk, self.act_dim = chunk, act_dim

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x).view(-1, self.chunk, self.act_dim)


def _load_demos(demos_path: str | os.PathLike):
    p = Path(demos_path)
    if p.is_dir():
        p = p / "episodes.npz"
    z = np.load(p)
    keep = z["success"]
    starts, ends = z["starts"][keep], z["ends"][keep]
    if len(starts) == 0:
        raise ValueError(f"{p}: no successful episodes to learn from")
    idx = np.concatenate([np.arange(s, e) for s, e in zip(starts, ends)])
    lengths = ends - starts
    new_ends = np.cumsum(lengths)
    new_starts = new_ends - lengths
    take = {k: z[k][idx] for k in ("obs", "tcp", "yaw", "tgt_pos", "tgt_yaw", "grip")}
    labels = chunk_labels(take["tcp"], take["yaw"], take["tgt_pos"], take["tgt_yaw"], take["grip"],
                          new_starts, new_ends)
    return take["obs"].astype(np.float32), labels, len(starts)


def train_policy(demos_path: str | os.PathLike, out_path: str | os.PathLike, epochs: int = 30,
                 on_epoch=None, batch_size: int = 512, lr: float = 1e-3, seed: int = 0,
                 threads: int | None = None, epoch_samples: int | None = EPOCH_SAMPLES) -> dict:
    """Train on the successful episodes in `demos_path`; save to `out_path`.

    `on_epoch(epoch, loss)` is called after every epoch (epochs count from 1). An epoch is a
    pass over a fresh random sample of at most `epoch_samples` frames (None: all of them), which
    bounds training time for long programs: neighbouring 30 Hz frames are nearly identical.
    Returns {policy_path, loss_curve: [[epoch, loss]], val_loss, episodes, frames, seconds}.
    """
    t0 = time.time()
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    _set_threads(threads)

    obs, labels, n_eps = _load_demos(demos_path)
    n = len(obs)
    obs_mean = obs.mean(0)
    obs_std = np.maximum(obs.std(0), 1e-3)
    cont = labels[..., :4]
    act_mean = cont.mean(0)
    act_std = np.maximum(cont.std(0), 1e-3)

    x = torch.from_numpy((obs - obs_mean) / obs_std)
    y_cont = torch.from_numpy((cont - act_mean) / act_std)
    y_grip = torch.from_numpy(labels[..., 4])

    perm = rng.permutation(n)
    n_val = max(1, n // 20)
    val_idx, tr_idx = torch.from_numpy(perm[:n_val]), torch.from_numpy(perm[n_val:])

    model = ChunkMLP()
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    per_epoch = len(tr_idx) if not epoch_samples else min(len(tr_idx), int(epoch_samples))
    steps_per_epoch = math.ceil(per_epoch / batch_size)
    total_steps = epochs * steps_per_epoch
    if total_steps >= 3:
        # OneCycleLR divides by (pct_start * total_steps - 1): keep the warm-up at least 2 steps so
        # tiny runs (8 demos x 2 epochs of a one-task program is 10 steps) do not divide by zero.
        sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=total_steps,
                                                    pct_start=max(0.1, 2.0 / total_steps))
    else:
        sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda _: 1.0)
    # Near-future steps matter most; later ones regularise.
    w = torch.exp(-0.15 * torch.arange(CHUNK, dtype=torch.float32))[None, :, None]
    bce = nn.BCEWithLogitsLoss(reduction="none")

    def loss_fn(xb, yc, yg):
        out = model(xb)
        lc = (nn.functional.smooth_l1_loss(out[..., :4], yc, reduction="none") * w).mean()
        lg = (bce(out[..., 4], yg) * w[..., 0]).mean()
        return lc + 0.5 * lg

    curve = []
    for epoch in range(1, epochs + 1):
        model.train()
        order = tr_idx[torch.randperm(len(tr_idx))[:per_epoch]]
        total, count = 0.0, 0
        for b in range(steps_per_epoch):
            bi = order[b * batch_size:(b + 1) * batch_size]
            loss = loss_fn(x[bi], y_cont[bi], y_grip[bi])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            sched.step()
            total += loss.item() * len(bi)
            count += len(bi)
        train_loss = total / count
        curve.append([epoch, round(train_loss, 6)])
        if on_epoch:
            on_epoch(epoch, train_loss)
    model.eval()
    with torch.no_grad():
        val_loss = float(loss_fn(x[val_idx], y_cont[val_idx], y_grip[val_idx]))

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    meta_path = Path(demos_path) / "meta.json" if Path(demos_path).is_dir() else None
    program = json.loads(meta_path.read_text())["program"] if meta_path and meta_path.exists() else None
    torch.save({
        "format": FORMAT,
        "state_dict": model.state_dict(),
        "obs_mean": obs_mean, "obs_std": obs_std,
        "act_mean": act_mean, "act_std": act_std,
        "config": {"obs_dim": OBS_DIM, "chunk": CHUNK, "act_dim": ACT_DIM, "hidden": 512, "layers": 3},
        "program": program,
        "trained_on": {"episodes": n_eps, "frames": n, "epochs": epochs},
        "loss_curve": curve,
        "val_loss": val_loss,
    }, out_path)
    return {"policy_path": str(out_path), "loss_curve": curve, "val_loss": round(val_loss, 6),
            "episodes": n_eps, "frames": n, "seconds": round(time.time() - t0, 2)}


def policy_info(policy_path: str | os.PathLike) -> dict:
    """What a policy file was trained on: {program, trained_on, loss_curve, val_loss, format}."""
    ck = torch.load(policy_path, map_location="cpu", weights_only=False)
    if ck.get("format") not in FORMATS:
        raise ValueError(f"{policy_path}: not a {FORMAT} checkpoint")
    return {k: ck.get(k) for k in ("format", "program", "trained_on", "loss_curve", "val_loss")}


class ProgramMismatch(ValueError):
    """The policy was trained on a different program than the one it is asked to run."""


def check_program(policy_path: str | os.PathLike, program) -> None:
    """Raise ProgramMismatch unless `program` has the same tasks as the policy's training program.

    A behaviour-cloning policy only knows the tasks it was shown: run on another program it
    fails every trial (e.g. it was trained with places into a tray, and the program now says
    pick and put back down). Failing loudly here beats a silent 0%.
    """
    from .program import parse_program

    trained = policy_info(policy_path).get("program")
    if trained is None:
        return

    def tasks(p):
        return [(t.object.lower(), (t.target or "").lower()) for t in parse_program(p).tasks]

    if tasks(trained) != tasks(program):
        def fmt(p):
            return ", ".join(f"{o} -> {t or 'put back'}" for o, t in tasks(p)) or "nothing"
        raise ProgramMismatch(f"this policy was trained on [{fmt(trained)}] but the program is "
                              f"[{fmt(program)}]; train the policy again for this program")


class PolicyController:
    """Runs a trained policy in a SimEnv: one query per control step, temporally ensembled."""

    def __init__(self, policy_path: str | os.PathLike, ensemble: float = 0.25, observer=None):
        _set_threads(None)
        # The observation model (tt_robotics_sim.observe.Observer, reset per episode); None: privileged.
        self.observer = observer
        ck = torch.load(policy_path, map_location="cpu", weights_only=False)
        if ck.get("format") not in FORMATS:
            raise ValueError(f"{policy_path}: not a {FORMAT} checkpoint")
        cfg = ck["config"]
        self.model = ChunkMLP(cfg["obs_dim"], cfg["chunk"], cfg["act_dim"], cfg["hidden"], cfg["layers"])
        self.model.load_state_dict(ck["state_dict"])
        self.model.eval()
        self.obs_mean, self.obs_std = ck["obs_mean"], ck["obs_std"]
        self.act_mean, self.act_std = ck["act_mean"], ck["act_std"]
        self.chunk = cfg["chunk"]
        self.program = ck.get("program")
        # ACT-style temporal ensembling: weight exp(-ensemble * age) over the overlapping chunks
        # that predicted the current step (0 disables it).
        self.ensemble = ensemble
        self.reset()

    def reset(self) -> None:
        self.history: list[tuple[int, np.ndarray, np.ndarray]] = []   # (step, abs targets, grips)
        self.step = 0

    @torch.no_grad()
    def predict(self, obs: np.ndarray) -> np.ndarray:
        x = torch.from_numpy(((obs - self.obs_mean) / self.obs_std).astype(np.float32))[None]
        out = self.model(x)[0].numpy()
        cont = out[:, :4] * self.act_std + self.act_mean
        grip = 1.0 / (1.0 + np.exp(-out[:, 4]))
        return np.concatenate([cont, grip[:, None]], axis=1)

    def act(self, env: SimEnv) -> tuple[np.ndarray, float, float]:
        """Return (tcp target, yaw goal, grip) for this step."""
        obs = self.observer(env) if self.observer is not None else observe(env)
        return self.act_from(obs, env.tcp_pos(), env.gripper_yaw())

    def act_from(self, obs: np.ndarray, tcp: np.ndarray, yaw: float) -> tuple[np.ndarray, float, float]:
        """`act` from an observation and the TCP and yaw it was taken at (a remote environment's state)."""
        chunk = self.predict(obs)
        targets = np.concatenate([tcp + chunk[:, :3], (yaw + chunk[:, 3])[:, None]], axis=1)
        if self.ensemble <= 0:
            pos, ygoal, grip = targets[0, :3], targets[0, 3], chunk[0, 4]
        else:
            self.history.append((self.step, targets, chunk[:, 4]))
            self.history = [h for h in self.history if self.step - h[0] < self.chunk]
            ws, ps, gs = [], [], []
            for s, tg, gr in self.history:
                k = self.step - s
                ws.append(math.exp(-self.ensemble * (len(self.history) - 1 - len(ws))))
                ps.append(tg[k])
                gs.append(gr[k])
            ws = np.array(ws) / np.sum(ws)
            ps = np.array(ps)
            pos = (ws[:, None] * ps[:, :3]).sum(0)
            # Yaw goals are angles mod pi: average the offsets to the newest one.
            ref = ps[-1, 3]
            ygoal = ref + float((ws * (((ps[:, 3] - ref) + np.pi / 2) % np.pi - np.pi / 2)).sum())
            grip = float((ws * np.array(gs)).sum())
        self.step += 1
        return pos, float(ygoal), 1.0 if grip > 0.5 else 0.0
