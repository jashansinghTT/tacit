# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""A fake `OnPolicyRunner` with upstream's shape: `learn` logs every iteration through `logger.log(it=…)`, saves
`model_<it>.pt` every `save_interval` iterations and at the end, and lets exceptions through.
FAKE_RSL_RL_DELAY (seconds per iteration) and FAKE_RSL_RL_FAIL_AT (an iteration that raises) steer it."""
from __future__ import annotations

import json
import os
import time
from collections import deque


class _Logger:
    def __init__(self, log_dir):
        self.log_dir = log_dir
        self.rewbuffer: deque = deque(maxlen=100)
        self.lenbuffer: deque = deque(maxlen=100)

    def log(self, **kw) -> None:
        print(f"fake rsl_rl: iteration {kw['it']}", flush=True)   # upstream prints a table here; it must reach the log


class OnPolicyRunner:
    def __init__(self, env, cfg, log_dir=None, device="cpu"):
        self.env, self.cfg, self.device = env, cfg, device
        self.logger = _Logger(log_dir)
        self.current_learning_iteration = 0
        self.alg = object()
        if "TTPPO" in cfg["algorithm"]["class_name"]:      # TTPPO opens its mesh when it is built
            from rsl_rl_tt import device

            self.mesh = device.acquire_tray_mesh(tuple(cfg["algorithm"]["tt_cfg"]["mesh_shape"]))

    def learn(self, num_learning_iterations: int, init_at_random_ep_len: bool = False) -> None:
        delay = float(os.environ.get("FAKE_RSL_RL_DELAY", "0"))
        fail_at = os.environ.get("FAKE_RSL_RL_FAIL_AT")
        start = self.current_learning_iteration
        for it in range(start, start + num_learning_iterations):
            time.sleep(delay)
            if fail_at is not None and it == int(fail_at):
                raise RuntimeError(f"fake failure at iteration {it}\ninfo:\nwhat went wrong\nbacktrace:\n --- libtt_metal.so(+0x1)")
            self.logger.rewbuffer.append(10.0 * (it + 1))
            self.logger.lenbuffer.append(5.0)
            self.current_learning_iteration = it
            self.logger.log(it=it, start_it=start, total_it=start + num_learning_iterations, collect_time=0.01, learn_time=0.02,
                            loss_dict={}, learning_rate=1e-3, action_std=None, rnd_weight=None)
            if it % self.cfg["save_interval"] == 0:
                self.save(os.path.join(self.logger.log_dir, f"model_{it}.pt"))
        self.save(os.path.join(self.logger.log_dir, f"model_{self.current_learning_iteration}.pt"))

    def save(self, path, infos=None) -> None:
        tt_env = {k: os.environ.get(k) for k in ("TT_VISIBLE_DEVICES", "TT_TRAY_CHIPS", "TT_TRAY_ID", "RSL_RL_TT_LOCK_HELD")}
        with open(path, "w") as f:
            json.dump({"iter": self.current_learning_iteration, "algorithm": self.cfg["algorithm"], "tt_env": tt_env,
                       "groupings": os.environ.get("TT_METAL_PHYSICAL_GROUPING_DESCRIPTOR_PATH")}, f)
