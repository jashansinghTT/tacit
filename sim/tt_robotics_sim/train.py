# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Step-based behaviour-cloning trainer with real validation.

    train(dataset_dir, out_dir, TrainConfig(steps=20000, seeds=3), on_event=cb, stop=fn)

What makes the numbers honest:
- **Episode-level validation.** 10% of the dataset's successful episodes are held out (the same
  ones for every seed); validation loss is computed on them, never on frames from training
  episodes. v1 held out random frames, whose 30 Hz neighbours were in the training set.
- **Simulated validation for selection.** Every `sim_val_every` steps (and at the last step) the
  EMA weights are saved and run closed-loop on the task's `val` split; the best checkpoint is the
  one with the most successes (ties: lower validation loss). Test splits are never used here.
- **Seeds.** Each seed trains in its own process (spawn, niced, `threads` torch threads); the best
  seed's best checkpoint becomes `best.pt`, and every seed's curve is kept.

The schedule is AdamW with linear warm-up then cosine decay, gradient clipping and an EMA of the
weights (evaluation uses the EMA). Runs are deterministic per seed for a fixed thread count and
resume exactly from `seed_N/last.pt`.

Output in `out_dir`: `config.json`, `metrics.csv` (seed, step, loss, val_loss, lr, sim_val_k,
sim_val_n, samples_per_s), `seed_N/checkpoints/step_*.pt`, `seed_N/last.pt`, `best.pt` (a
`tt-robotics-bc-chunk-mlp/1` policy that `PolicyController` and `evaluate` load), `summary.json` and
`model_card.md`.
"""

from __future__ import annotations

import copy
import csv
import json
import math
import multiprocessing as mp
import os
import queue as queue_mod
import shutil
import subprocess
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import torch
from torch import nn

from . import stats
from .control import Cancelled, Unsupported
from .features import ACT_DIM, CHUNK, OBS_DIM, chunk_labels
from .policy import FORMAT, ChunkMLP

POLICIES = ("bc-mlp", "bc-mlp-noisy")
OBSERVATION_FOR = {"bc-mlp": "privileged", "bc-mlp-noisy": "noisy_state"}
METRIC_FIELDS = ("seed", "step", "loss", "val_loss", "lr", "sim_val_k", "sim_val_n", "samples_per_s")
VAL_SPLIT_SEED = 12345          # which episodes are held out: fixed per dataset, not per seed
VAL_FRAMES_MAX = 20_000         # validation-loss subset (fixed): enough for a stable number


@dataclass(frozen=True)
class TrainConfig:
    policy: str | None = None          # None: the one that matches the dataset's observation model
    steps: int = 20_000
    batch: int = 512
    lr: float = 1e-3
    weight_decay: float = 1e-4
    warmup: int = 500
    clip: float = 1.0
    ema: float = 0.999
    val_frac: float = 0.1
    val_every: int = 1000
    sim_val_every: int = 5000
    sim_val_episodes: int = 50
    sim_val_workers: int = 2
    seeds: tuple = (0, 1, 2)
    threads: int = 2
    log_every: int = 100
    hidden: int = 512
    layers: int = 3
    device: str = "cpu"
    init: str | None = None            # fine-tune from this policy file (its weights and normalisation)
    dagger: int = 0                    # DAgger rounds after training (dagger.py)
    dagger_episodes: int = 200
    dagger_steps: int = 5000
    extra: dict = field(default_factory=dict)

    def checked(self) -> "TrainConfig":
        if self.device != "cpu":
            raise Unsupported(f"training on {self.device} is not available yet",
                              "train on the CPU (--device cpu); TT training is an experiment that needs "
                              "a free chip and a measured parity table first")
        if self.policy == "gr00t":
            raise Unsupported("GR00T fine-tuning does not run on this box (no GPU; no TT training path)",
                              "export the dataset for GR00T (tt tacit export <dataset> --format gr00t) "
                              "and fine-tune on a GPU host with Isaac-GR00T's examples/finetune.sh")
        if self.policy in ("act", "diffusion"):
            raise Unsupported(f"{self.policy} needs camera datasets and the lerobot extra",
                              "train bc-mlp-noisy on the state dataset, or use a GPU host")
        if self.policy is not None and self.policy not in POLICIES:
            raise ValueError(f"policy must be one of {', '.join(POLICIES)}, got {self.policy!r}")
        if self.steps < 1 or self.batch < 1 or self.lr <= 0:
            raise ValueError("steps, batch and lr must be positive")
        if not 0.0 < self.val_frac < 0.5:
            raise ValueError("val_frac must be in (0, 0.5)")
        if not self.seeds:
            raise ValueError("at least one seed")
        if not 0 <= self.dagger <= 10 or self.dagger_episodes < 2 or self.dagger_steps < 1:
            raise ValueError("dagger rounds must be 0-10, with at least 2 episodes and 1 step each")
        return self

    def to_json(self) -> dict:
        d = asdict(self)
        d["seeds"] = list(self.seeds)
        return d


# ---------------------------------------------------------------------------------------- data

def load_dataset(dataset_dir) -> dict:
    """Successful episodes from `episodes.npz`, split by episode into train and validation."""
    d = Path(dataset_dir)
    npz = d / "episodes.npz" if d.is_dir() else d
    z = np.load(npz)
    # Which episodes to learn from: successful demonstrations, plus every DAgger rollout (`use`).
    keep = (z["use"] if "use" in z.files else z["success"]).astype(bool)
    starts, ends = z["starts"][keep], z["ends"][keep]
    if len(starts) < 2:
        raise ValueError(f"{npz}: need at least 2 successful episodes (have {len(starts)})")
    lengths = ends - starts
    new_ends = np.cumsum(lengths)
    new_starts = new_ends - lengths
    idx = np.concatenate([np.arange(s, e) for s, e in zip(starts, ends)])
    take = {k: z[k][idx] for k in ("obs", "tcp", "yaw", "tgt_pos", "tgt_yaw", "grip")}
    if "chunk" in z.files:       # precomputed chunk labels (DAgger: the expert's lookahead from each state)
        labels = z["chunk"][idx].astype(np.float32)
    else:
        labels = chunk_labels(take["tcp"], take["yaw"], take["tgt_pos"], take["tgt_yaw"], take["grip"],
                              new_starts, new_ends)
    meta_path = (npz.parent / "meta.json")
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    return {"obs": take["obs"].astype(np.float32), "labels": labels, "starts": new_starts, "ends": new_ends,
            "seeds": z["seeds"][keep] if "seeds" in z else np.arange(len(starts)), "meta": meta}


def split_episodes(n_episodes: int, val_frac: float) -> tuple[np.ndarray, np.ndarray]:
    """(train, val) episode indices; the same for every seed of a dataset."""
    perm = np.random.default_rng(VAL_SPLIT_SEED).permutation(n_episodes)
    n_val = min(n_episodes - 1, max(1, round(val_frac * n_episodes)))
    return np.sort(perm[n_val:]), np.sort(perm[:n_val])


def _frames(starts, ends, episodes) -> np.ndarray:
    return np.concatenate([np.arange(starts[i], ends[i]) for i in episodes])


# ---------------------------------------------------------------------------------------- model

def lr_factor(step: int, steps: int, warmup: int) -> float:
    """Linear warm-up for `warmup` steps, then cosine decay to 2% of the peak."""
    warmup = max(1, min(warmup, steps // 10 or 1))
    if step < warmup:
        return (step + 1) / warmup
    t = (step - warmup) / max(1, steps - warmup)
    return 0.02 + 0.98 * 0.5 * (1.0 + math.cos(math.pi * min(1.0, t)))


_W = torch.exp(-0.15 * torch.arange(CHUNK, dtype=torch.float32))[None, :, None]
_BCE = nn.BCEWithLogitsLoss(reduction="none")


def bc_loss(model: nn.Module, xb, yc, yg) -> torch.Tensor:
    """Smooth L1 on the TCP/yaw chunk plus BCE on the gripper, near-future steps weighted most."""
    out = model(xb)
    lc = (nn.functional.smooth_l1_loss(out[..., :4], yc, reduction="none") * _W).mean()
    lg = (_BCE(out[..., 4], yg) * _W[..., 0]).mean()
    return lc + 0.5 * lg


def _git_sha() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short=12", "HEAD"], cwd=Path(__file__).parent,
                              capture_output=True, text=True, timeout=5).stdout.strip() or None
    except Exception:  # noqa: BLE001 - provenance is best effort
        return None


# ---------------------------------------------------------------------------------------- one seed

def train_seed(dataset_dir, run_dir, cfg: TrainConfig, seed: int, spec: dict, emit, stop=None,
               resume: bool = False) -> dict:
    """Train one seed in this process. `emit(event)` gets metric rows and checkpoint events."""
    torch.set_num_threads(max(1, cfg.threads))
    seed_dir = Path(run_dir) / f"seed_{seed}"
    ck_dir = seed_dir / "checkpoints"
    ck_dir.mkdir(parents=True, exist_ok=True)
    data = load_dataset(dataset_dir)
    tr_eps, val_eps = split_episodes(len(data["starts"]), cfg.val_frac)
    tr_idx = _frames(data["starts"], data["ends"], tr_eps)
    val_idx = _frames(data["starts"], data["ends"], val_eps)
    if len(val_idx) > VAL_FRAMES_MAX:
        val_idx = np.sort(np.random.default_rng(VAL_SPLIT_SEED).choice(val_idx, VAL_FRAMES_MAX, replace=False))
    obs, labels = data["obs"], data["labels"]
    cont = labels[..., :4]
    init = torch.load(cfg.init, map_location="cpu", weights_only=False) if cfg.init else None
    if init is not None:
        # Fine-tuning keeps the normalisation the weights were trained with.
        obs_mean, obs_std, act_mean, act_std = (np.asarray(init[k], dtype=np.float32)
                                                for k in ("obs_mean", "obs_std", "act_mean", "act_std"))
    else:
        # Normalisation from training episodes only.
        obs_mean = obs[tr_idx].mean(0)
        obs_std = np.maximum(obs[tr_idx].std(0), 1e-3)
        act_mean = cont[tr_idx].mean(0)
        act_std = np.maximum(cont[tr_idx].std(0), 1e-3)
    x = torch.from_numpy((obs - obs_mean) / obs_std)
    y_cont = torch.from_numpy((cont - act_mean) / act_std)
    y_grip = torch.from_numpy(np.ascontiguousarray(labels[..., 4]))
    tr_t = torch.from_numpy(tr_idx)
    val_t = torch.from_numpy(val_idx)

    torch.manual_seed(seed)
    model = ChunkMLP(OBS_DIM, CHUNK, ACT_DIM, cfg.hidden, cfg.layers)
    if init is not None:
        model.load_state_dict(init["state_dict"])
    ema = copy.deepcopy(model)
    for p in ema.parameters():
        p.requires_grad_(False)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: lr_factor(s, cfg.steps, cfg.warmup))
    gen = torch.Generator().manual_seed(seed)
    order = torch.randperm(len(tr_t), generator=gen)
    pos = 0
    step = 0
    rows: list[dict] = []
    checkpoints: list[dict] = []
    acc_loss, acc_n = 0.0, 0
    last = seed_dir / "last.pt"
    if resume and last.exists():
        st = torch.load(last, map_location="cpu", weights_only=False)
        if st.get("config") != cfg.to_json():
            raise ValueError(f"{last}: was trained with a different config; start a new run instead")
        model.load_state_dict(st["model"])
        ema.load_state_dict(st["ema"])
        opt.load_state_dict(st["opt"])
        sched.load_state_dict(st["sched"])
        gen.set_state(st["gen"])
        order, pos, step = st["order"], st["pos"], st["step"]
        rows, checkpoints = st["rows"], st["checkpoints"]
        acc_loss, acc_n = st["acc"]

    def save_state() -> None:
        tmp = last.with_suffix(".part")
        torch.save({"model": model.state_dict(), "ema": ema.state_dict(), "opt": opt.state_dict(),
                    "sched": sched.state_dict(), "gen": gen.get_state(), "order": order, "pos": pos,
                    "step": step, "rows": rows, "checkpoints": checkpoints, "acc": (acc_loss, acc_n),
                    "config": cfg.to_json()}, tmp)
        tmp.replace(last)

    @torch.no_grad()
    def val_loss() -> float:
        ema.eval()
        total = 0.0
        for i in range(0, len(val_t), 8192):
            bi = val_t[i:i + 8192]
            total += float(bc_loss(ema, x[bi], y_cont[bi], y_grip[bi])) * len(bi)
        return total / len(val_t)

    def policy_ckpt(path: Path, vl: float) -> None:
        torch.save({
            "format": FORMAT, "state_dict": ema.state_dict(),
            "obs_mean": obs_mean, "obs_std": obs_std, "act_mean": act_mean, "act_std": act_std,
            "config": {"obs_dim": OBS_DIM, "chunk": CHUNK, "act_dim": ACT_DIM, "hidden": cfg.hidden,
                       "layers": cfg.layers},
            "program": spec["program"],
            "observation": spec["observation"]["mode"],
            "policy": cfg.policy,
            "task_hash": spec.get("_hash"),
            "trained_on": {"episodes": int(len(tr_eps)), "val_episodes": int(len(val_eps)),
                           "frames": int(len(tr_idx)), "steps": step, "seed": seed},
            "loss_curve": [[r["step"], r["loss"]] for r in rows if r["seed"] == seed],
            "val_loss": vl,
        }, path)

    sim_every = cfg.sim_val_every if (cfg.sim_val_every > 0 and cfg.sim_val_episodes > 0) else 0
    ck_every = sim_every or cfg.steps
    t_train = 0.0
    n_mark = step
    model.train()
    while step < cfg.steps:
        if stop is not None and step % 50 == 0 and stop():
            save_state()
            raise Cancelled(f"training seed {seed} cancelled at step {step}")
        t0 = time.perf_counter()
        if pos + cfg.batch > len(order):
            order = torch.randperm(len(tr_t), generator=gen)
            pos = 0
        bi = tr_t[order[pos:pos + cfg.batch]]
        pos += cfg.batch
        loss = bc_loss(model, x[bi], y_cont[bi], y_grip[bi])
        opt.zero_grad(set_to_none=True)
        loss.backward()
        if cfg.clip > 0:
            nn.utils.clip_grad_norm_(model.parameters(), cfg.clip)
        opt.step()
        sched.step()
        step += 1
        decay = min(cfg.ema, (1 + step) / (10 + step))
        with torch.no_grad():
            for pe, pm in zip(ema.parameters(), model.parameters()):
                pe.mul_(decay).add_(pm.detach(), alpha=1 - decay)
        acc_loss += loss.item()
        acc_n += 1
        t_train += time.perf_counter() - t0

        at_val = step % cfg.val_every == 0 or step == cfg.steps
        at_ck = step % ck_every == 0 or step == cfg.steps
        if step % cfg.log_every == 0 or at_val or at_ck:
            row = {"seed": seed, "step": step, "loss": round(acc_loss / max(1, acc_n), 6), "val_loss": None,
                   "lr": round(opt.param_groups[0]["lr"], 8), "sim_val_k": None, "sim_val_n": None,
                   "samples_per_s": round(cfg.batch * (step - n_mark) / max(1e-9, t_train), 1)}
            acc_loss, acc_n = 0.0, 0
            if at_val or at_ck:
                row["val_loss"] = round(val_loss(), 6)
            if at_ck:
                path = ck_dir / f"step_{step:06d}.pt"
                policy_ckpt(path, row["val_loss"])
                ck = {"seed": seed, "step": step, "path": str(path), "val_loss": row["val_loss"], "sim_val": None}
                if sim_every:
                    from .evaluate import evaluate
                    ev = evaluate(spec, str(path), splits=["val"], episodes=cfg.sim_val_episodes,
                                  workers=cfg.sim_val_workers, stop=stop)
                    s = ev["splits"][0]
                    row["sim_val_k"], row["sim_val_n"] = s["k"], s["n"]
                    ck["sim_val"] = stats.rate(s["k"], s["n"])
                checkpoints.append(ck)
                emit({"type": "checkpoint", **ck})
            rows.append(row)
            emit({"type": "metrics", **row})
            t_train, n_mark = 0.0, step
            model.train()
            if at_ck:
                save_state()
    best = max(checkpoints, key=_ck_key)
    return {"seed": seed, "rows": rows, "checkpoints": checkpoints, "best": best,
            "train_episodes": int(len(tr_eps)), "val_episodes": int(len(val_eps)), "frames": int(len(tr_idx))}


def _ck_key(ck: dict):
    sv = ck.get("sim_val")
    k = sv["k"] if sv else 0
    vl = ck.get("val_loss")
    return (k, -(vl if vl is not None else math.inf), ck["step"])


# ---------------------------------------------------------------------------------------- seeds

def _seed_main(dataset_dir, run_dir, cfg_json, seed, spec, q, stop_event, resume, nice):
    try:
        os.setpriority(os.PRIO_PROCESS, 0, max(nice, os.getpriority(os.PRIO_PROCESS, 0)))
    except OSError:
        pass
    cfg = TrainConfig(**{**cfg_json, "seeds": tuple(cfg_json["seeds"])})
    try:
        res = train_seed(dataset_dir, run_dir, cfg, seed, spec, q.put, stop=stop_event.is_set, resume=resume)
        q.put({"type": "seed_done", "seed": seed, "result": res})
    except Cancelled as e:
        q.put({"type": "seed_cancelled", "seed": seed, "error": str(e)})
    except BaseException as e:  # noqa: BLE001 - reported to the parent
        q.put({"type": "seed_failed", "seed": seed, "error": f"{type(e).__name__}: {e}"})


def train(dataset_dir, out_dir, cfg: TrainConfig | None = None, spec: dict | None = None, on_event=None,
          stop=None, resume: bool = False, parallel: bool = True, nice: int = 10) -> dict:
    """Train every seed of `cfg` on `dataset_dir`; write the run to `out_dir`. Returns the summary."""
    from dataclasses import replace

    from .task import task_hash, v1_spec, validate

    cfg = (cfg or TrainConfig()).checked()
    t0 = time.time()
    dataset_dir = Path(dataset_dir)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    if spec is None:
        tp = dataset_dir / "task.json"
        if tp.exists():
            spec = validate(json.loads(tp.read_text()))
        else:                    # a v1 dataset (generate_demos): privileged, nominal scene
            meta = json.loads((dataset_dir / "meta.json").read_text())
            spec = v1_spec(meta["program"])
    spec = {**validate(spec)}
    spec["_hash"] = task_hash({k: v for k, v in spec.items() if k != "_hash"})
    data_obs = spec["observation"]["mode"]
    if cfg.policy is None:
        cfg = replace(cfg, policy=next(p for p, o in OBSERVATION_FOR.items() if o == data_obs))
    if OBSERVATION_FOR[cfg.policy] != data_obs:
        raise ValueError(f"{cfg.policy} learns from {OBSERVATION_FOR[cfg.policy]} observations but this "
                         f"dataset records {data_obs}; use --policy "
                         f"{next(p for p, o in OBSERVATION_FOR.items() if o == data_obs)}")
    manifest = {}
    if (dataset_dir / "manifest.json").exists():
        manifest = json.loads((dataset_dir / "manifest.json").read_text())
    config = {"config": cfg.to_json(), "dataset": str(dataset_dir), "dataset_id": manifest.get("id"),
              "task_hash": spec["_hash"], "device": cfg.device, "git": _git_sha(),
              "torch": torch.__version__, "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    (out / "config.json").write_text(json.dumps(config, indent=1) + "\n")
    emit = on_event or (lambda e: None)
    results: dict[int, dict] = {}
    if not parallel or len(cfg.seeds) == 1:
        for seed in cfg.seeds:
            results[seed] = train_seed(dataset_dir, out, cfg, seed, spec, emit, stop=stop, resume=resume)
    else:
        results = _train_parallel(dataset_dir, out, cfg, spec, emit, stop, resume, nice)

    summary = _finish(out, cfg, spec, results, config, time.time() - t0)
    if cfg.dagger:
        from .dagger import run_rounds

        d = run_rounds(spec, dataset_dir, out, summary["best"], cfg, cfg.dagger, cfg.dagger_episodes,
                       cfg.dagger_steps, stop=stop, on_event=emit)
        if Path(d["best"]["path"]) != out / "best.pt":
            shutil.copyfile(d["best"]["path"], out / "best.pt")
        summary["dagger"] = d["rounds"]
        summary["best"] = {**d["best"], "path": str(out / "best.pt")}
        summary["seconds"] = round(time.time() - t0, 1)
        (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
        (out / "model_card.md").write_text(model_card(summary, config))
    emit({"type": "done", "summary": summary})
    return summary


def _train_parallel(dataset_dir, out, cfg, spec, emit, stop, resume, nice) -> dict[int, dict]:
    ctx = mp.get_context("spawn")
    q = ctx.Queue()
    stop_event = ctx.Event()
    procs = {seed: ctx.Process(target=_seed_main, name=f"tt-robotics-train-seed{seed}",
                               args=(str(dataset_dir), str(out), cfg.to_json(), seed, spec, q, stop_event,
                                     resume, nice))       # not daemonic: simulated validation starts its own pool
             for seed in cfg.seeds}
    for p in procs.values():
        p.start()
    results: dict[int, dict] = {}
    failed: dict[int, str] = {}
    gone: dict[int, float] = {}       # seed -> when its process was first seen dead without a result
    cancelled = False
    try:
        while len(results) + len(failed) < len(procs):
            if stop is not None and stop():
                stop_event.set()
            try:
                ev = q.get(timeout=0.5)
            except queue_mod.Empty:
                for s, p in procs.items():
                    if s in results or s in failed or p.is_alive():
                        continue
                    # A result may still be in flight right after exit; give it a few seconds.
                    if time.time() - gone.setdefault(s, time.time()) > 5.0:
                        failed[s] = f"seed {s} exited with code {p.exitcode} without a result"
                        stop_event.set()
                continue
            t = ev.get("type")
            if t == "seed_done":
                results[ev["seed"]] = ev["result"]
            elif t == "seed_cancelled":
                failed[ev["seed"]] = ev["error"]
                cancelled = True
            elif t == "seed_failed":
                failed[ev["seed"]] = ev["error"]
                stop_event.set()        # one seed failing fails the run: stop the others
            else:
                emit(ev)
    finally:
        if failed or len(results) < len(procs):
            stop_event.set()
        for p in procs.values():
            p.join(timeout=30)
            if p.is_alive():
                p.terminate()
                p.join(timeout=5)
    if cancelled or (stop is not None and stop()):
        raise Cancelled("training cancelled")
    if failed:
        raise RuntimeError("; ".join(f"seed {s}: {e}" for s, e in sorted(failed.items())))
    return results


def _finish(out: Path, cfg: TrainConfig, spec: dict, results: dict[int, dict], config: dict, seconds: float) -> dict:
    rows = [r for s in sorted(results) for r in results[s]["rows"]]
    with (out / "metrics.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=METRIC_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r[k]) for k in METRIC_FIELDS})
    best_seed = max(results, key=lambda s: _ck_key(results[s]["best"]))
    best = results[best_seed]["best"]
    shutil.copyfile(best["path"], out / "best.pt")
    any_res = next(iter(results.values()))
    seeds = []
    for s in sorted(results):
        r = results[s]
        last_rows = [x for x in r["rows"] if x["val_loss"] is not None]
        seeds.append({"seed": s, "best_step": r["best"]["step"], "best_sim_val": r["best"]["sim_val"],
                      "best_val_loss": r["best"]["val_loss"], "final_loss": r["rows"][-1]["loss"],
                      "final_val_loss": last_rows[-1]["val_loss"] if last_rows else None,
                      "checkpoints": [{"step": c["step"], "sim_val": c["sim_val"], "val_loss": c["val_loss"]}
                                      for c in r["checkpoints"]]})
    summary = {
        "policy": cfg.policy, "device": cfg.device, "task_hash": spec["_hash"],
        "observation": spec["observation"]["mode"],
        "best": {"seed": best_seed, "step": best["step"], "sim_val": best["sim_val"], "val_loss": best["val_loss"],
                 "path": str(out / "best.pt")},
        "seeds": seeds,
        "data": {"train_episodes": any_res["train_episodes"], "val_episodes": any_res["val_episodes"],
                 "train_frames": any_res["frames"]},
        "params": sum(p.numel() for p in ChunkMLP(OBS_DIM, CHUNK, ACT_DIM, cfg.hidden, cfg.layers).parameters()),
        "steps": cfg.steps, "seconds": round(seconds, 1),
        "files": sorted(str(p.relative_to(out)) for p in out.iterdir() if p.is_file()) + ["model_card.md"],
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    (out / "model_card.md").write_text(model_card(summary, config))
    return summary


def model_card(summary: dict, config: dict) -> str:
    b = summary["best"]
    sv = stats.fmt_rate(b["sim_val"]) if b["sim_val"] else "not run"
    lines = [
        f"# Policy card: {summary['policy']}",
        "",
        "Behaviour-cloning MLP (3 x 512, LayerNorm, GELU) that maps the robot's observation to a chunk of",
        f"{CHUNK} TCP/yaw/gripper commands. Trained and validated in simulation only (MuJoCo Franka Panda);",
        "not tested on a real robot.",
        "",
        "| | |",
        "|---|---|",
        f"| Task hash | `{summary['task_hash']}` |",
        f"| Observation | {summary['observation']} |",
        f"| Dataset | {config.get('dataset_id') or config.get('dataset')} ({summary['data']['train_episodes']} train / "
        f"{summary['data']['val_episodes']} validation episodes, split by episode) |",
        f"| Parameters | {summary['params']:,} |",
        f"| Steps | {summary['steps']:,} x {len(summary['seeds'])} seeds, batch {config['config']['batch']}, "
        f"AdamW lr {config['config']['lr']}, warm-up + cosine, EMA {config['config']['ema']} |",
        f"| Device | {summary['device']} (torch {config.get('torch')}) |",
        f"| Selected | seed {b['seed']} at step {b['step']}"
        + (f" after DAgger round {b['round']}" if b.get("round") else "") + f": simulated validation {sv} |",
        f"| Code | {config.get('git') or 'unknown'} |",
    ] + ([f"| DAgger | {len(summary['dagger'])} rounds; student success on its rollouts: "
          + ", ".join(stats.fmt_rate(r['student_rollouts']) for r in summary["dagger"]) + " |"]
         if summary.get("dagger") else []) + [
        "",
        "Validation success selects the checkpoint; it is not a test result. Report the test-id and",
        "test-ood evaluation (`tt tacit eval`) instead.",
        "",
    ]
    return "\n".join(lines)
