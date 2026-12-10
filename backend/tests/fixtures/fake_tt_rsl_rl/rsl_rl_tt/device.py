# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""A fake of tt_rsl_rl's device guard entry `load_expected_env`: source a tray description in a clean bash and return
the guarded variables (None = must be unset), the way the real one does."""
from __future__ import annotations

import subprocess
from pathlib import Path

GUARDED_ENV = ("TT_TRAY_ID", "TT_TRAY_NODE_BDFS", "TT_ALLOWED_DEV_NODES", "TT_TRAY_CHIPS", "TT_VISIBLE_DEVICES", "TT_MESH_ID",
               "TT_MESH_HOST_RANK", "TT_MESH_GRAPH_DESC_PATH", "TT_METAL_VISIBLE_DEVICES", "TT_METAL_MOCK_CLUSTER_DESC_PATH")
TRAY_ENV = Path(__file__).resolve().parents[1] / "scripts" / "tray_env.sh"   # the real one: tt_rsl_rl's tray 3; never read in tests


class TrayGuardError(RuntimeError):
    pass


def load_expected_env(chips: str | None = None, tray_env: Path = TRAY_ENV) -> dict:
    script = ('source "$1" || exit 3; shift; '
              'for v in "$@"; do if [ -n "${!v+x}" ]; then printf "%s=%s\\0" "$v" "${!v}"; else printf "!%s\\0" "$v"; fi; done')
    env = {"PATH": "/usr/bin:/bin"}
    if chips is not None:
        env["TT_TRAY_CHIPS"] = chips
    p = subprocess.run(["/bin/bash", "--noprofile", "--norc", "-c", script, "_", str(tray_env), *GUARDED_ENV], env=env,
                       capture_output=True, check=False)
    if p.returncode != 0:
        raise TrayGuardError(p.stderr.decode().strip())
    out: dict = {}
    for item in p.stdout.split(b"\0"):
        if item:
            t = item.decode()
            if t.startswith("!"):
                out[t[1:]] = None
            else:
                k, _, v = t.partition("=")
                out[k] = v
    return out


def open_tray_mesh(mesh_shape, **kw):
    """Opens nothing; FAKE_TT_OPEN_DELAY makes it take that long (a blocked open in the kernel driver, v3 D17)."""
    import os
    import time

    time.sleep(float(os.environ.get("FAKE_TT_OPEN_DELAY", "0")))
    return {"mesh_shape": tuple(mesh_shape), "visible": os.environ.get("TT_VISIBLE_DEVICES")}


def acquire_tray_mesh(mesh_shape, **kw):
    return open_tray_mesh(mesh_shape, **kw)   # looked up at call time, like the real module
