# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Play a trained tt_rsl_rl checkpoint in the task's own simulator, measure it and film it. Executed by the tool
environment's interpreter (like train/driver.py), never by TT-Robotics' own:

    <tools/tt_rsl_rl/venv>/bin/python -I player.py '<spec as JSON>'

The checkpoint (upstream rsl_rl format, from a CPU or a chip run alike) is loaded into the unmodified
`OnPolicyRunner` and its policy is run deterministically (the distribution's mean) with torch on the CPU:

  cartpole, pendulum, tracking12  tt_rsl_rl's batched test environments; `episodes` environments for one full episode
                                  each; the video draws environment 0 (these environments have no renderer)
  g1                              tt_rsl_rl's MuJoCo G1 and its own evaluation and rendering (rsl_rl_tt/demos/g1_render.py):
                                  velocity tracking error over its command schedule, and a video of one robot (EGL)

With `"mode": "bridge"` it checks an environment served over tt_rsl_rl's env bridge instead (`check_bridge`).

Output: JSON lines on stdout (`start`, `measured`, `video`, `done` with the result, or `error`); the libraries' output
goes to stderr. This file imports nothing from tt_robotics."""
from __future__ import annotations

import json
import math
import os
import sys
import time
import traceback
from pathlib import Path

_events = None


def emit(event: str, **data) -> None:
    _events.write(json.dumps({"event": event, "t": round(time.time(), 3), **data}) + "\n")
    _events.flush()


# ------------------------------------------------------------------------------------------- the small test tasks
STEPS = {"cartpole": 500, "pendulum": 200, "tracking12": 300}       # one full episode of each (their time-outs)


def _runner(env_name: str, env, checkpoint: str):
    from rsl_rl.runners import OnPolicyRunner
    from rsl_rl_tt.testing.reference import make_train_cfg

    runner = OnPolicyRunner(env, make_train_cfg(env_name, logger=None), log_dir=None, device="cpu")
    runner.load(checkpoint, load_cfg={"actor": True, "critic": False, "optimizer": False, "iteration": False, "rnd": False},
                map_location="cpu")
    return runner.get_inference_policy(device="cpu")


def _draw(env_name: str, env, step: int, ret: float, label: str, size=(480, 320)):
    """One frame of environment 0, drawn from its state."""
    import numpy as np
    from PIL import Image, ImageDraw

    w, h = size
    img = Image.new("RGB", size, (250, 250, 248))
    d = ImageDraw.Draw(img)
    if env_name == "cartpole":
        x, _, th, _ = (float(v) for v in env._s[0])
        ground = int(h * 0.72)
        d.line([(0, ground), (w, ground)], fill=(120, 120, 120), width=2)
        for lim in (-2.4, 2.4):
            px = int(w / 2 + lim * w / 5.6)
            d.line([(px, ground - 8), (px, ground + 8)], fill=(200, 60, 60), width=2)
        cx = w / 2 + x * w / 5.6
        d.rectangle([cx - 28, ground - 18, cx + 28, ground], fill=(60, 90, 150))
        length = 1.0 * w / 5.6                               # the pole is 1 m long (half-length 0.5)
        tip = (cx + length * math.sin(th), ground - 18 - length * math.cos(th))
        d.line([(cx, ground - 18), tip], fill=(200, 130, 40), width=6)
    elif env_name == "pendulum":
        th = float(env._s[0, 0])
        c = (w / 2, h * 0.52)
        r = h * 0.36
        tip = (c[0] + r * math.sin(th), c[1] - r * math.cos(th))   # theta 0 is upright
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=(225, 225, 225))
        d.line([c, tip], fill=(200, 130, 40), width=8)
        d.ellipse([c[0] - 6, c[1] - 6, c[0] + 6, c[1] + 6], fill=(60, 60, 60))
    else:                                                    # tracking12: 12 joints, position (bar) and command (line)
        q, cmd = env.q[0].numpy(), env.q_cmd[0].numpy()
        top, bottom = 60, h - 30
        mid = (top + bottom) / 2
        scale = (bottom - top) / 2 / 1.5
        d.line([(10, mid), (w - 10, mid)], fill=(210, 210, 210))
        slot = (w - 20) / 12
        for i in range(12):
            x0 = 10 + i * slot + slot * 0.2
            x1 = 10 + (i + 1) * slot - slot * 0.2
            yq = mid - float(np.clip(q[i], -1.5, 1.5)) * scale
            d.rectangle([x0, min(mid, yq), x1, max(mid, yq)], fill=(60, 90, 150))
            yc = mid - float(np.clip(cmd[i], -1.5, 1.5)) * scale
            d.line([(x0 - 3, yc), (x1 + 3, yc)], fill=(200, 60, 60), width=3)
    d.text((10, 8), f"{env_name} · {label}", fill=(30, 30, 30))
    d.text((10, 24), f"step {step} · return {ret + 0.0:.1f} · policy on the CPU, deterministic", fill=(90, 90, 90))   # + 0.0: no "-0.0"
    if env_name == "tracking12":
        d.text((10, h - 18), "bars: joint positions · red: commanded positions", fill=(90, 90, 90))
    return np.asarray(img)


def _write_mp4(frames, path: str, fps: float) -> None:
    import imageio_ffmpeg

    h, w = frames[0].shape[:2]
    gen = imageio_ffmpeg.write_frames(path, (w, h), fps=fps, codec="libx264", pix_fmt_out="yuv420p", macro_block_size=16,
                                      output_params=["-crf", "24", "-movflags", "+faststart"])
    gen.send(None)
    for f in frames:
        gen.send(f.tobytes())
    gen.close()


def play_test_task(spec: dict) -> dict:
    import torch
    from rsl_rl_tt.testing.envs import make_env

    env_name, n, seed = spec["env"], spec["episodes"], spec["seed"]
    steps = STEPS[env_name]
    env = make_env(env_name, n, seed=seed)
    policy = _runner(env_name, env, spec["checkpoint"])
    obs = env.get_observations()
    returns = torch.zeros(n)
    finished = torch.zeros(n, dtype=torch.bool)
    failed = torch.zeros(n, dtype=torch.bool)
    lengths = torch.zeros(n)
    frames = []
    film = spec.get("video") is not None
    with torch.inference_mode():
        for t in range(steps):
            obs, rew, dones, extras = env.step(policy(obs))
            live = ~finished
            returns += torch.where(live, rew, torch.zeros_like(rew))
            lengths += live.float()
            done = dones.bool()
            failed |= live & done & ~extras["time_outs"].bool()
            if film and not bool(finished[0]):
                if bool(done[0]):
                    film = False                      # environment 0's episode ended (its state is already the next one's)
                else:
                    frames.append(_draw(env_name, env, t + 1, float(returns[0]), spec["label"]))
            finished |= done
    result = {"episodes": n, "steps_per_episode": steps, "mean_return": round(float(returns.mean()), 2),
              "min_return": round(float(returns.min()), 2), "max_return": round(float(returns.max()), 2),
              "mean_length": round(float(lengths.mean()), 1), "failed": int(failed.sum())}
    if env_name == "cartpole":
        result["check"] = {"rule": "the pole stays up for the whole 500-step episode", "passed": int((~failed).sum()), "of": n}
    emit("measured", metrics=result)
    if spec.get("video") is not None and frames:
        fps = 1.0 / getattr(env, "step_dt", 0.02)
        _write_mp4(frames, spec["video"], fps)
        emit("video", path=spec["video"], frames=len(frames), fps=fps)
    return result


# ------------------------------------------------------------------------------------------- an environment over the bridge
def check_bridge(spec: dict) -> dict:
    """Connect to an environment served by tt_rsl_rl's isaac_env_server.py (Isaac Lab on a GPU host, or its loopback
    test environments), say what it serves and check `steps` random steps: shapes, dtypes, finite values, the round trip.
    The server is left running (a training run uses it next)."""
    import numpy as np
    import torch
    from rsl_rl_tt.bridge.client import RemoteVecEnv

    env = RemoteVecEnv(spec["endpoint"], timeout_s=spec.get("timeout_s", 30.0))
    cfg = env.agent_cfg or {}
    n, na = env.num_envs, env.num_actions
    mel = env.max_episode_length
    problems: list[str] = []

    def look(obs, where: str) -> None:
        for g, t in obs.items():
            if tuple(t.shape) != (n, *env.obs_shapes[g]):
                problems.append(f"{where}: observation group {g!r} has shape {tuple(t.shape)}, expected {(n, *env.obs_shapes[g])}")
            if t.dtype != torch.float32:
                problems.append(f"{where}: observation group {g!r} is {t.dtype}, expected float32")
            if not bool(torch.isfinite(t).all()):
                problems.append(f"{where}: observation group {g!r} has values that are not finite")

    look(env.get_observations(), "start")
    gen = torch.Generator().manual_seed(spec["seed"])
    with torch.inference_mode():
        for i in range(spec["steps"]):
            obs, rew, dones, extras = env.step(torch.rand(n, na, generator=gen) * 2 - 1)
            look(obs, f"step {i + 1}")
            if tuple(rew.shape) != (n,) or not bool(torch.isfinite(rew).all()):
                problems.append(f"step {i + 1}: rewards have shape {tuple(rew.shape)} or values that are not finite")
            if dones.dtype != torch.long:
                problems.append(f"step {i + 1}: dones are {dones.dtype}, expected int64 (rsl_rl's convention)")
            if len(problems) > 10:
                break
    rtt = np.asarray(env.stats.step_rtt_s) * 1000
    steps = max(1, env.stats.calls.get("step", 0))
    return {"endpoint": spec["endpoint"], "num_envs": n, "num_actions": na,
            "obs_shapes": {g: list(v) for g, v in env.obs_shapes.items()},
            "max_episode_length": int(mel) if not hasattr(mel, "shape") or getattr(mel, "ndim", 0) == 0 else [int(x) for x in mel[:4]],
            "agent_cfg": bool(cfg), "agent_cfg_rsl_rl_5": all(k in cfg for k in ("actor", "critic", "obs_groups", "algorithm")),
            "steps": int(env.stats.calls.get("step", 0)),
            "round_trip_ms": ({"median": round(float(np.median(rtt)), 2), "p95": round(float(np.percentile(rtt, 95)), 2)}
                              if rtt.size else None),
            "bytes_per_step": int((env.stats.sent_bytes + env.stats.received_bytes) / steps),
            "problems": problems[:10], "ok": not problems}


# ------------------------------------------------------------------------------------------------------------- G1
def play_g1(spec: dict) -> dict:
    os.environ.setdefault("MUJOCO_GL", "egl")
    from rsl_rl_tt.demos import g1_render as g

    policy = g.load_policy(spec["checkpoint"])
    err = g.tracking_error(policy, envs=spec["episodes"], seed=spec["seed"])
    result = {"robots": err["robots"], "seconds": err["seconds"], "lin_vel_error_m_s": round(err["lin_vel_error"], 3),
              "yaw_rate_error_rad_s": round(err["yaw_rate_error"], 3), "falls_per_robot_minute": round(err["fell_per_robot_minute"], 2),
              "commands": [{"vx": c[0], "vy": c[1], "yaw_rate": c[2], "seconds": s} for c, s in g.SCHEDULE]}
    emit("measured", metrics=result)
    if spec.get("video") is not None:
        fps = 25
        skip = max(1, round(1.0 / (0.02 * fps)))
        # tt_rsl_rl's own label ("iteration 30") fits its 352-pixel panel; the run id is in the result and the file name
        frames = g.render_panel(policy, g.SCHEDULE, skip, (480, 352), spec["seed"], g.label_of(spec["checkpoint"]))
        g.write_video(frames, spec["video"], fps)
        emit("video", path=spec["video"], frames=len(frames), fps=fps)
    return result


def main() -> int:
    global _events
    spec = json.loads(sys.argv[1])
    _events = os.fdopen(os.dup(1), "w", buffering=1)
    os.dup2(2, 1)
    t0 = time.time()
    try:
        import torch

        torch.set_num_threads(spec.get("threads") or min(8, os.cpu_count() or 1))
        torch.manual_seed(spec["seed"])
        if spec.get("mode") == "bridge":
            emit("start", endpoint=spec["endpoint"], steps=spec["steps"])
            metrics = check_bridge(spec)
            emit("done", metrics=metrics, video=None, elapsed_s=round(time.time() - t0, 2))
            return 0
        emit("start", task=spec["task"], env=spec["env"], checkpoint=spec["checkpoint"], episodes=spec["episodes"])
        metrics = play_g1(spec) if spec["env"] == "g1" else play_test_task(spec)
        emit("done", metrics=metrics, video=spec.get("video") if spec.get("video") and Path(spec["video"]).exists() else None,
             elapsed_s=round(time.time() - t0, 2))
        return 0
    except BaseException as e:  # noqa: BLE001
        traceback.print_exc()
        emit("error", type=type(e).__name__, message=str(e)[:2000], elapsed_s=round(time.time() - t0, 2))
        return 130 if isinstance(e, KeyboardInterrupt) else 1


if __name__ == "__main__":
    sys.exit(main())
