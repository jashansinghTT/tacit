# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""F7: the box, live: which model runs on which chip, whether it answers, how fast, and device memory."""
from __future__ import annotations

import asyncio
import os
import socket
import time
from pathlib import Path

from .config import cohost_status_ports, endpoints
from .db import now
from .models.base import client, health, stats

_cache: dict = {"at": 0.0, "data": None}
BOARDS = {0: "p300c #1", 1: "p300c #1", 2: "p300c #2", 3: "p300c #2"}


async def _cohost(port: int) -> dict | None:
    try:
        r = await client().get(f"http://127.0.0.1:{port}/", timeout=1.5)
        return r.json() if r.status_code == 200 else None
    except Exception:  # noqa: BLE001
        return None


def _gib(v) -> float:
    """A DRAM figure from a co-host status: a number, or a member's {phase: GiB}. A co-host that is still
    loading reports null (`total: null`), which counts as nothing loaded yet."""
    if isinstance(v, dict):
        return sum(_gib(x) for x in v.values())
    try:
        return float(v or 0.0)
    except (TypeError, ValueError):
        return 0.0


async def box_status(max_age: float = 4.0) -> dict:
    if _cache["data"] and time.time() - _cache["at"] < max_age:
        return _cache["data"]
    eps = endpoints()
    keys = list(eps)
    oks = await asyncio.gather(*(health(k) for k in keys))
    co = {chip: await _cohost(port) for chip, port in cohost_status_ports().items()}
    chips = []
    for chip in range(4):
        models = []
        group = None
        for k, ok in zip(keys, oks):
            ep = eps[k]
            if ep.chip != chip:
                continue
            group = ep.group
            st = stats(k)
            models.append({"key": k, "name": ep.name, "role": ep.role, "port": int(ep.url.rsplit(":", 1)[1]), "healthy": ok,
                           "p50_ms": st.p50(), "calls": st.calls, "errors": st.errors, "busy": st.busy, "backend": "tt"})
        mem = None
        if co.get(chip):
            d = co[chip].get("dram_gib_per_chip") or {}
            mem = {"dram_gib": round(_gib(d.get("total")), 2), "dram_total_gib": 32.0,
                   "members": {m: round(_gib(v), 2) for m, v in (d.get("members") or {}).items()},
                   "device_owner": co[chip].get("device_owner")}
        n_ok = sum(1 for m in models if m["healthy"])
        status = "ok" if models and n_ok == len(models) else "degraded" if n_ok else "down"
        chips.append({"id": chip, "board": BOARDS[chip], "group": group, "status": status, "models": models, "memory": mem})
    try:
        by_chip = await served_by()
    except Exception:  # noqa: BLE001 - the box page must answer even if the board cannot be read
        by_chip = {}
    for c in chips:
        c.update(by_chip.get(c["id"], {"served_by": None, "serve_command": None}))
    data = {"host": socket.gethostname(), "updated_at": now(), "chips": chips,
            "totals": {"models": len(keys), "healthy": sum(1 for o in oks if o), "chips": 4},
            "host_load": await asyncio.to_thread(host_load), "devices": await asyncio.to_thread(devices)}
    _cache.update(at=time.time(), data=data)
    return data


SYSFS = Path("/sys/class/tenstorrent")
_cpu_last: dict = {"t": None}


def devices() -> list[dict]:
    """Each Tenstorrent device from sysfs and hwmon: passive reads, no device is opened (`tt device status`
    opens them through tt-smi and can block behind a chip another process holds). A value the firmware
    does not report (0) is null."""
    out = []
    for d in sorted(SYSFS.glob("tenstorrent!*"), key=lambda p: int(p.name.split("!")[1]) if p.name.split("!")[1].isdigit() else 99):
        def read(path: Path) -> str | None:
            try:
                return path.read_text().strip()
            except OSError:
                return None

        hw = next(iter(sorted((d / "device" / "hwmon").glob("hwmon*"))), None)

        def scaled(name: str, div: float) -> float | None:
            v = read(hw / name) if hw else None
            try:
                x = float(v) / div if v is not None else None
            except ValueError:
                return None
            return round(x, 3) if x else None

        aiclk = read(d / "tt_aiclk")
        out.append({"index": int(d.name.split("!")[1]), "board_type": read(d / "tt_card_type") or "unknown",
                    "temperature_c": scaled("temp1_input", 1000), "power_w": scaled("power1_input", 1e6),
                    "aiclk_mhz": int(aiclk) if aiclk and aiclk.isdigit() and int(aiclk) else None,
                    "voltage_v": scaled("in0_input", 1000), "source": "sysfs"})
    return out


def _cpu_times() -> tuple[int, int]:
    f = Path("/proc/stat").read_text().splitlines()[0].split()[1:]
    vals = [int(x) for x in f]
    idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
    return sum(vals), idle


def host_load() -> dict | None:
    """CPU (since the last call, or over 0.1 s) and RAM of the host, from /proc."""
    try:
        total, idle = _cpu_times()
        if _cpu_last["t"] is None:
            time.sleep(0.1)
            _cpu_last["t"] = (total, idle)
            total, idle = _cpu_times()
        t0, i0 = _cpu_last["t"]
        _cpu_last["t"] = (total, idle)
        busy = 100.0 * (1 - (idle - i0) / (total - t0)) if total > t0 else 0.0
        mem = {ln.split(":")[0]: int(ln.split()[1]) for ln in Path("/proc/meminfo").read_text().splitlines() if ln.split()[1:2]}
        tot, avail = mem["MemTotal"], mem.get("MemAvailable", mem.get("MemFree", 0))
        return {"cpu_pct": round(busy, 1), "ram_pct": round(100.0 * (tot - avail) / tot, 1), "ram_gb": round(tot / 1024 ** 2, 1),
                "cpus": os.cpu_count()}
    except (OSError, KeyError, ValueError, IndexError, ZeroDivisionError):
        return None


async def served_by() -> dict[int, dict]:
    """Per chip: which recipe group serves it, its container, whether this TT-Robotics started it, its `tt serve`, and
    whether anyone asked for the group (`requested`: `demo up` or `serve --stack`; one nobody asked for is not down)."""
    from . import commands, recipes, steps
    recipe = recipes.load()
    rows = {g["name"]: g for g in (await steps._board(recipe))["groups"]}
    asked = steps.requested_groups(recipe)
    out = {}
    for g in recipe.get("groups", []):
        row = rows.get(g["name"], {})
        target = recipes.serve_target(g)
        profile = g.get("profile")
        cmd = commands.render_tt("serve", target, device_id=g["chips"], port=g["port"],
                                 profile=profile if profile and profile != "default" else None, detach=True)["command"]
        info = {"served_by": {"bundle": g["bundle"], "container": g["container"] if row.get("state") in ("ready", "booting") else None,
                              "started_by_tt_robotics": bool(row.get("started_by_tt_robotics"))},
                "serve_command": cmd, "recipe_group": g["name"], "optional": bool(g.get("optional")),
                "requested": g["name"] in asked}
        for chip in g["chip_list"]:
            out[chip] = info
    return out


async def wait_healthy(keys: tuple[str, ...], timeout: float = 3600.0, every: float = 15.0) -> bool:
    t0 = time.time()
    while time.time() - t0 < timeout:
        oks = await asyncio.gather(*(health(k) for k in keys))
        if all(oks):
            return True
        await asyncio.sleep(every)
    return False
