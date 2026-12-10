# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""A fake of robotics/sim/player.py with its event protocol: `start`, `measured`, `video` (an empty file), `done`;
FAKE_PLAYER_FAIL=1 makes it fail the way the real one does (an `error` event, exit 1)."""
import json
import os
import sys
from pathlib import Path

spec = json.loads(sys.argv[1])


def emit(event, **data):
    print(json.dumps({"event": event, **data}), flush=True)


if spec.get("mode") == "bridge":
    emit("start", endpoint=spec["endpoint"], steps=spec["steps"])
    bad = bool(os.environ.get("FAKE_BRIDGE_BAD"))
    emit("done", metrics={"endpoint": spec["endpoint"], "num_envs": 2048, "num_actions": 12,
                          "obs_shapes": {"policy": [36], "privileged": [48]}, "agent_cfg": True, "agent_cfg_rsl_rl_5": True,
                          "steps": spec["steps"], "round_trip_ms": {"median": 0.7, "p95": 0.9}, "bytes_per_step": 500000,
                          "problems": ["step 3: rewards have values that are not finite"] if bad else [], "ok": not bad})
    sys.exit(0)
emit("start", task=spec["task"], checkpoint=spec["checkpoint"], episodes=spec["episodes"])
print("fake player: loading", spec["checkpoint"], file=sys.stderr, flush=True)
if os.environ.get("FAKE_PLAYER_FAIL"):
    print("Traceback: RuntimeError: size mismatch for actor", file=sys.stderr, flush=True)
    emit("error", type="RuntimeError", message="size mismatch for actor")
    sys.exit(1)
metrics = {"episodes": spec["episodes"], "steps_per_episode": 500, "mean_return": 500.0, "min_return": 500.0, "max_return": 500.0,
           "mean_length": 500.0, "failed": 0, "check": {"rule": "the pole stays up for the whole 500-step episode",
                                                         "passed": spec["episodes"], "of": spec["episodes"]}}
emit("measured", metrics=metrics)
if spec.get("video"):
    Path(spec["video"]).write_bytes(b"\x00\x00\x00\x18ftypmp42")
    emit("video", path=spec["video"], frames=499, fps=50.0)
emit("done", metrics=metrics, video=spec.get("video"), elapsed_s=0.1)
