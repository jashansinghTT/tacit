# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""A chip run in a container that sees only its chips (DEVSTACK-680.3, v3 D9).

UMD's enumeration opens every `/dev/tenstorrent/<n>` it can see, so a run must not see the chips it was not given.
tt_rsl_rl does that with a private user+mount namespace (`scripts/ns_mask_dev.sh`); on a QuietBox 2 with Ubuntu 24.04
unprivileged user namespaces are off (`kernel.apparmor_restrict_unprivileged_userns=1`), so the run goes into a
container given only `--device /dev/tenstorrent/<n>` for its chips, the way tt-model serves models: this user's uid,
`/dev/hugepages-1G` and the host IPC namespace as tt-model gives them. The image is python:3.12-slim (pinned) plus the one
system library the ttnn wheel needs from it (`tool.RUN_IMAGE`, built locally); the container runs the tool's own
interpreter and `driver.py` from read-only mounts and writes only the run directory and the tool's kernel cache.

tt_rsl_rl's device guard (`rsl_rl_tt/device.py`) stays on: it reads a description of the chips it may use (the
contract of its `scripts/tray_env.sh`), which `tray_env()` writes for the run's chips from sysfs (a symlink read; no
device is opened). The guard then refuses to open anything else."""
from __future__ import annotations

import json
import os
from pathlib import Path

from . import tool as _tool

IMAGE = _tool.RUN_IMAGE
LABEL = "org.tenstorrent.tt-robotics.train"
SYSFS = "/sys/class/tenstorrent/tenstorrent!{chip}/device"
HUGEPAGES = Path("/dev/hugepages-1G")
TRAY_ID = "0"


def name(run_id: str) -> str:
    return f"tt-robotics-train-{run_id.removeprefix('tr_')}"


def bdf(chip: int) -> str | None:
    """The PCI address of a chip, from the sysfs symlink (nothing is opened)."""
    path = SYSFS.format(chip=chip)
    return os.path.basename(os.path.realpath(path)) if os.path.exists(path) else None


# tt-metal needs a fabric mesh-graph descriptor when the chips it sees are not a whole board (one chip of a p300c is a
# "CUSTOM" cluster to it), as tt-model's containers set: (card family, chips) -> the descriptor in the ttnn wheel.
MESH_DESCRIPTORS = {("p300", 1): "p150", ("p300", 2): "p300", ("p300", 4): "p300_x2",
                    ("p150", 1): "p150", ("p150", 2): "p150_x2", ("p150", 4): "p150_x4", ("p150", 8): "p150_x8"}
# The mesh (rows x columns) each descriptor declares (its `device_topology`): 4 chips of a QuietBox 2 are 2x2, not 1x4.
MESH_SHAPES = {"p150": (1, 1), "p300": (1, 2), "p300_x2": (2, 2), "p150_x2": (1, 2), "p150_x4": (2, 2), "p150_x8": (2, 4)}


def mesh_shape(card: str | None, n: int) -> tuple[int, int] | None:
    """The mesh `n` chips of a `card` form (the shape their descriptor declares), or None when there is no descriptor."""
    family = next((f for f in ("p300", "p150") if (card or "").startswith(f)), None)
    name = MESH_DESCRIPTORS.get((family, n)) if family else None
    return MESH_SHAPES.get(name) if name else None


def physical_groupings(rows: int, cols: int, bdfs: list[str] | None = None) -> str:
    """tt-metal's physical grouping descriptor for one rows x cols mesh of chips (the format of its
    `default_physical_grouping_descriptor.textproto`). The ttnn wheel does not ship tt-metal's `physical_groupings/`
    directory, and without it a mesh of more than one chip fails in fabric setup ("SAT placement: mesh 'M0' has no
    grouping"); driver.py points `TT_METAL_PHYSICAL_GROUPING_DESCRIPTOR_PATH` at this instead (`spec["groupings"]`).

    tt-metal places a grouping only on chips whose tray it names. On a motherboard it does not know (a QuietBox 2's
    B850M-C) it takes each chip's PCI bus number as its tray, so the chips (`bdfs`, in mesh order) are named by theirs
    when those are trays it has (1-4); otherwise the location stays unspecified."""
    buses = [int(b.split(":")[1], 16) for b in bdfs] if bdfs else []
    trays = buses if len(buses) == rows * cols and all(1 <= b <= 4 for b in buses) else [None] * (rows * cols)
    ids = ",\n".join(f"    {{ id: {i} location {{ {f'tray_id: TRAY_{t} ' if t else ''}asic_location: ASIC_LOCATION_UNSPECIFIED }} }}"
                      for i, t in enumerate(trays))
    return (f'# Written by tt-robotics for one training run: the {rows}x{cols} mesh of its chips.\n'
            f'groupings {{\n  name: "{rows}x{cols}_Mesh"\n  preset_type: MESH\n  instances: [\n{ids}\n  ]\n'
            f'  row_major_mesh {{\n    dims: [{rows}, {cols}]\n  }}\n}}\n')


def mesh_descriptor(tool: _tool.Tool, chips: list[int], card: str | None) -> Path | None:
    """The mesh-graph descriptor for `chips` of a `card` (sysfs tt_card_type, e.g. p300c), from the tool's ttnn wheel."""
    family = next((f for f in ("p300", "p150") if (card or "").startswith(f)), None)
    name = MESH_DESCRIPTORS.get((family, len(chips))) if family else None
    if name is None:
        return None
    for d in tool.venv.glob("lib/python3*/site-packages/ttnn/tt_metal/fabric/mesh_graph_descriptors"):
        path = d / f"{name}_mesh_graph_descriptor.textproto"
        if path.exists():
            return path
    return None


def tray_env(chips: list[int], bdfs: dict[int, str], mesh_desc: Path | None = None) -> str:
    """The chips a run may use, in the shape tt_rsl_rl's guard reads (`source`d by bash in a clean shell), and the
    mesh-graph descriptor tt-metal needs for them (`mesh_descriptor`); the guard then checks that one too."""
    pairs = " ".join(f"{c}={bdfs[c]}" for c in chips)
    nodes = " ".join(f"/dev/tenstorrent/{c}" for c in chips)
    return f"""# shellcheck shell=bash
# Written by tt-robotics for one training run: the chips it claimed (node=PCI address, read from sysfs), in the
# form tt_rsl_rl's device guard reads (its scripts/tray_env.sh contract). Anything else is refused by the guard.
export TT_TRAY_ID={TRAY_ID}
export TT_TRAY_NODE_BDFS="{pairs}"
export TT_ALLOWED_DEV_NODES="{nodes}"
_chips="${{TT_TRAY_CHIPS-{' '.join(map(str, chips))}}}"
_chips="${{_chips//,/ }}"
_visible=""
_seen=" "
for _c in $_chips; do
    _bdf=""
    for _pair in $TT_TRAY_NODE_BDFS; do
        if [ "${{_pair%%=*}}" = "$_c" ]; then _bdf="${{_pair#*=}}"; fi
    done
    if [ -z "$_bdf" ]; then
        echo "tray_env: chip '$_c' was not claimed by this run; refusing" >&2
        return 1 2>/dev/null || exit 1
    fi
    case "$_seen" in *" $_c "*) continue ;; esac
    _seen="$_seen$_c "
    _visible="${{_visible:+$_visible,}}$_bdf"
done
if [ -z "$_visible" ]; then
    echo "tray_env: no chips selected; refusing" >&2
    return 1 2>/dev/null || exit 1
fi
export TT_TRAY_CHIPS="${{_seen# }}"
export TT_TRAY_CHIPS="${{TT_TRAY_CHIPS% }}"
export TT_VISIBLE_DEVICES="$_visible"
unset _chips _visible _seen _c _bdf _pair
unset TT_MESH_ID TT_MESH_HOST_RANK TT_METAL_VISIBLE_DEVICES TT_METAL_MOCK_CLUSTER_DESC_PATH
""" + (f'export TT_MESH_GRAPH_DESC_PATH="{mesh_desc}"\n' if mesh_desc else "unset TT_MESH_GRAPH_DESC_PATH\n")


def python_mounts(tool: _tool.Tool) -> list[tuple[Path, Path]]:
    """(host, container) mounts of the interpreter the tool's venv points at: uv's managed CPython, at its real
    directory and at the version-agnostic link the venv names (`cpython-3.12-…` -> `cpython-3.12.14-…`)."""
    real = Path(os.path.realpath(tool.python)).parents[1]          # <python>/bin/python3.12 -> <python>
    mounts = [(real, real)]
    try:
        cfg = dict(line.split(" = ", 1) for line in (tool.venv / "pyvenv.cfg").read_text().splitlines() if " = " in line)
        named = Path(cfg["home"]).parent
        if named != real:
            mounts.append((real, named))
    except (OSError, KeyError, ValueError):
        pass
    return mounts


def argv(run_id: str, chips: list[int], tool: _tool.Tool, out: Path, driver: Path, spec_json: str, *,
         uid: int | None = None, gid: int | None = None, hugepages: Path = HUGEPAGES) -> list[str]:
    """`docker run` for one chip run: only `chips` as devices; read-only tool, interpreter and driver; writable run
    directory and kernel cache; stdin kept open (`-i`) so the run stops when tt-robotics goes away."""
    uid = os.getuid() if uid is None else uid
    gid = os.getgid() if gid is None else gid
    cache = tool.root / "cache" / ("chips-" + "-".join(map(str, chips)))
    # --network host: a run only connects out (tt_rsl_rl's env bridge to an Isaac Lab host, or to a loopback server);
    # in a network of its own, 127.0.0.1 would be the container itself.
    a = ["docker", "run", "--rm", "-i", "--name", name(run_id), "--label", f"{LABEL}={run_id}",
         "--label", f"{LABEL}.devices={','.join(map(str, chips))}", "--user", f"{uid}:{gid}", "--ipc", "host",
         "--network", "host", "--security-opt", "label=disable"]
    for c in chips:
        a += ["--device", f"/dev/tenstorrent/{c}"]
    if hugepages.exists():
        a += ["-v", f"{hugepages}:{hugepages}"]
    mounts = [(tool.venv, tool.venv, "ro"), (tool.src, tool.src, "ro"), *((h, c, "ro") for h, c in python_mounts(tool)),
              (driver.parent, driver.parent, "ro"), (out, out, "rw"), (cache, cache, "rw")]
    for host, inside, mode in mounts:
        a += ["-v", f"{host}:{inside}:{mode}"]
    # The image knows neither this uid nor git: USER/LOGNAME answer getpass.getuser() (torch asks it on import), and
    # GIT_PYTHON_REFRESH lets rsl_rl import GitPython and then skip its code-state record.
    user = os.environ.get("USER") or os.environ.get("LOGNAME") or f"uid{uid}"
    env = {"HOME": str(out), "USER": user, "LOGNAME": user, "PYTHONDONTWRITEBYTECODE": "1", "GIT_PYTHON_REFRESH": "quiet",
           "TT_METAL_CACHE": str(cache / "tt_metal"),
           "TT_METAL_LOGS_PATH": str(out / "tt_logs"),
           "TTNN_CONFIG_OVERRIDES": json.dumps({"cache_path": str(cache / "ttnn"), "model_cache_path": str(cache / "ttnn" / "models"),
                                                "tmp_dir": str(out / "ttnn_tmp"), "root_report_path": str(out / "ttnn_reports")})}
    for k, v in env.items():
        a += ["-e", f"{k}={v}"]
    a += ["-w", str(out), IMAGE, str(tool.python), "-I", "-u", str(driver), spec_json]
    return a
