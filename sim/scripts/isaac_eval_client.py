# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Evaluate a deployed TT-Robotics policy on the task in Isaac Lab, optionally paired with TT-Robotics' own MuJoCo sim.

NOT RUN: there is no GPU on the box this was written on, so the Isaac half has never executed (see
`isaac_env_server.py` for what to check on a first run). The episode loop and the statistics are TT-Robotics': the
loop is tested on TT-Robotics' MuJoCo sim (sim/tests/test_external.py), the numbers are a Wilson interval per
simulator and, with --paired, the paired difference on the same seeds (Newcombe's interval, exact McNemar p):
the sim-to-sim gap of the policy.

    tt tacit deploy <run>                                       # on the TT-Robotics box: the policy server, port 21031
    python sim/scripts/isaac_eval_client.py --task task.json --policy-url http://<tt-robotics-box>:21031 \\
        --split test_id --episodes 50 --paired

The policy server answers `POST /predict` with an action chunk; `RemoteController` ensembles the chunks exactly as
in TT-Robotics' own evaluation and holds the last command if the server is slow.
"""

from __future__ import annotations

import argparse
import json
import sys
import time

import numpy as np


def episode(env, client, seed: int, split: str) -> dict:
    """One episode of `env` (a `tt_robotics_sim.bridge.env.EpisodeEnv`) driven by the policy server behind `client`."""
    from tt_robotics_sim.client import RemoteController

    obs, _ = env.reset(seed, split)
    last = {"obs": obs}
    ctrl = RemoteController(client, observer=lambda _env: last["obs"])     # the episode's own (noisy) observation
    while True:
        pos, yaw, grip = ctrl.act(env.env)
        last["obs"], _, done, info = env.step(np.array([*pos, yaw, grip], dtype=np.float32))
        if done:
            return {"seed": seed, "split": split, **info, **ctrl.counters()}


def evaluate(spec: dict, client, split: str, episodes: int, envs: dict, on_episode=None) -> dict:
    """Each of `envs` ({name: EpisodeEnv}) on the same seeds: per-simulator Rate, and the paired difference of the
    first against the second when there are two."""
    from tt_robotics_sim import stats
    from tt_robotics_sim.task import split_seeds

    rows = {name: [] for name in envs}
    for seed in split_seeds(spec, split, episodes):
        for name, env in envs.items():
            rows[name].append(episode(env, client, seed, split))
            if on_episode:
                on_episode(name, rows[name][-1])
    out = {"split": split, "episodes": episodes, "task_hash": next(iter(envs.values())).info()["task_hash"],
           "simulators": {name: stats.rate(sum(r["success"] for r in rs), len(rs)) for name, rs in rows.items()},
           "rows": rows}
    if len(envs) == 2:
        a, b = (rows[n] for n in envs)
        p = stats.paired_diff([r["success"] for r in a], [r["success"] for r in b])
        out["paired"] = {"diff": round(p["diff"], 6), "ci": [round(v, 6) for v in p["ci"]],
                         "mcnemar_p": round(p["mcnemar_p"], 6), "table": p["table"], "order": list(envs)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Evaluate a deployed TT-Robotics policy in Isaac Lab (NOT RUN: written "
                                             "without a GPU).")
    ap.add_argument("--task", required=True, help="task.json (tt tacit task init <skill> --out task.json)")
    ap.add_argument("--policy-url", required=True, help="the policy server, e.g. http://tt-robotics-box:21031")
    ap.add_argument("--split", default="test_id")
    ap.add_argument("--episodes", type=int, default=50)
    ap.add_argument("--paired", action="store_true", help="also run every seed in TT-Robotics' MuJoCo sim and compare")
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--timeout", type=float, default=0.25, help="seconds per policy query before holding")
    args = ap.parse_args(argv)

    from isaaclab.app import AppLauncher  # must start before any other Isaac import

    app = AppLauncher(headless=True).app
    from isaac_env_server import IsaacLabBackend

    from tt_robotics_sim.bridge.env import EpisodeEnv
    from tt_robotics_sim.bridge.external import external
    from tt_robotics_sim.client import PolicyClient
    from tt_robotics_sim.task import load

    spec = load(args.task)
    backend = IsaacLabBackend(args.device)
    envs = {"isaaclab": EpisodeEnv(spec, make_env=external(lambda *_: backend))}
    if args.paired:
        envs["mujoco"] = EpisodeEnv(spec)
    client = PolicyClient(args.policy_url, timeout_s=args.timeout)
    t0 = time.time()
    try:
        res = evaluate(spec, client, args.split, args.episodes, envs,
                       on_episode=lambda name, r: print(json.dumps({"simulator": name, **r}), file=sys.stderr))
    finally:
        client.close()
        app.close()
    print(json.dumps({**{k: v for k, v in res.items() if k != "rows"}, "seconds": round(time.time() - t0, 1)},
                     indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
