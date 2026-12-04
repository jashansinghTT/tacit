# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Every export format, validated, behind one call (used by `tt-robotics-sim export` and the app's export job).

    export(source_dir, fmt, out_dir) -> {format, path, files, validation: {ok, detail}, topics?}

| Format | Source | Writes | Validation |
|---|---|---|---|
| `lerobot` | dataset | LeRobot v3.0 | layout validator (LeRobot itself in the tests) |
| `lerobot-v21` | dataset | LeRobot v2.1 | layout validator |
| `npz` | dataset | `episodes.npz`, `meta.json`, `task.json` (every episode, the TCP-chunk labels) | copied |
| `mcap` | dataset | ROS 2 MCAP, one file per successful episode | every message of every file decoded back |
| `onnx` | run | `policy.onnx` (normalisation inside) + `policy.onnx.json` | ONNX Runtime against torch on 8 recorded observations |

`gr00t` (v2.1 plus `modality.json`) comes with the GR00T baseline.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from .control import Unsupported, check

FORMATS = ("lerobot", "lerobot-v21", "npz", "mcap", "onnx")
RUN_FORMATS = ("onnx",)


def export(source, fmt: str, out, stop=None, on_progress=None) -> dict:
    src, out = Path(source), Path(out)
    if fmt == "gr00t":
        raise Unsupported("--format gr00t is not available yet", "export lerobot-v21; GR00T's modality.json comes "
                                                                  "with the GR00T baseline")
    if fmt not in FORMATS:
        raise ValueError(f"format must be one of {', '.join(FORMATS)}, got {fmt!r}")
    is_run = (src / "best.pt").exists()
    if (fmt in RUN_FORMATS) != is_run:
        need = "a training run (with best.pt)" if fmt in RUN_FORMATS else "a dataset (with episodes.npz)"
        raise ValueError(f"--format {fmt} exports {need}; {src} is not one")
    out.mkdir(parents=True, exist_ok=True)
    res: dict = {"format": fmt, "path": str(out)}
    if fmt == "npz":
        for name in ("episodes.npz", "meta.json", "task.json"):
            shutil.copyfile(src / name, out / name)
        res["validation"] = {"ok": True, "detail": "episodes.npz with every episode and the TCP-chunk labels"}
    elif fmt in ("lerobot", "lerobot-v21"):
        from .dataset import lerobot_episodes
        from .datasets import lerobot as lr

        schema, eps = lerobot_episodes(src)
        (lr.write_v3 if fmt == "lerobot" else lr.write_v21)(out, schema, eps)
        v = lr.validate(out)
        res["validation"] = {"ok": v["ok"], "detail": v}
    elif fmt == "mcap":
        from .datasets import ros2

        written = ros2.write_dataset(src, out, stop=stop)
        bad, counts = [], {}
        for i, f in enumerate(written["files"]):
            check(stop)
            rb = ros2.read_back(f["path"])
            if not rb["ok"]:
                bad.append({"file": Path(f["path"]).name, "errors": rb["errors"][:3]})
            for t, n in rb["counts"].items():
                counts[t] = counts.get(t, 0) + n
            if on_progress:
                on_progress(i + 1, len(written["files"]))
        res["topics"] = [{"topic": t, "type": typ, "messages": counts.get(t, 0)} for t, typ in ros2.TOPICS.items()]
        res["validation"] = {"ok": not bad and bool(written["files"]),
                             "detail": {"episodes": written["episodes"], "files_read_back": len(written["files"]),
                                        "failed": bad}}
    else:  # onnx
        from .serve import PARITY_TOL, export_onnx, onnx_unavailable

        try:
            side = export_onnx(src / "best.pt", out / "policy.onnx")
        except Exception as e:  # noqa: BLE001
            if onnx_unavailable(e):
                raise Unsupported(f"ONNX export needs the onnx package ({e})",
                                  "install the serve extra (onnx, onnxruntime), or export lerobot / mcap") from e
            raise
        err = side["parity"]["max_abs_err"]
        res["validation"] = {"ok": err is not None and err <= PARITY_TOL,
                             "detail": {"max_abs_err": err, "tolerance": PARITY_TOL, "samples": len(side["parity"]["obs"]),
                                        "runtime": "onnxruntime" if err is not None else "not installed"}}
    res["files"] = sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file())
    return res
