# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Who holds each Blackhole chip of this box, and TT-Robotics' claims on chips (CONTRACT 2, DEVSTACK-680.3).

A chip is held when

  * a process has its device node open: the kernel driver lists those processes, for every user, in
    `/proc/driver/tenstorrent/<n>/pids` (a process in a container is named by its container, from its cgroup);
  * a container was given it (`--device /dev/tenstorrent/<n>`, or tt-model's `org.tenstorrent.tt-model.devices`
    label), even before it opens it: a model that is still starting holds its chip;
  * a TT-Robotics run claimed it (`claim`).

Readers that never take a chip (the telemetry server) are watchers, not holders. A container that maps the whole
`/dev/tenstorrent` directory (TT Studio's backend does, to start model containers) holds nothing by that alone: what it
opens shows in the driver's lists. When something cannot be seen (docker does not answer, the driver has no lists),
the chip reads as held by `unknown`: a run never opens a chip it cannot vouch for.

`claim(chips, label)` refuses a held chip and names the holder; while it is held (an flock on a box-wide lock file per
chip) no other TT-Robotics run can claim the chip, and the claim ends with the process that made it, also when the
process is killed."""
from __future__ import annotations

import contextlib
import fcntl
import json
import os
import re
import subprocess
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterator

DEV = Path("/dev/tenstorrent")
KMD = Path("/proc/driver/tenstorrent")
PROC = Path("/proc")
LOCKS = Path(os.environ.get("TT_ROBOTICS_CHIP_LOCKS", "/tmp"))   # box-wide: every TT-Robotics home shares the chips
WATCHERS = ("tt_telemetry_server", "tt_telemetry_se")             # executables that read telemetry and never take a chip
MODEL_LABEL = "org.tenstorrent.tt-model"
DEVICES_LABEL = "org.tenstorrent.tt-model.devices"


@dataclass
class Holder:
    chip: int
    kind: str                  # "model" (a tt-model container) | "container" | "process" | "claim" | "unknown"
    name: str                  # container name, process command, the claim's label, or why it is unknown
    pid: int | None = None
    since: str | None = None   # ISO 8601, UTC
    ours: bool = False         # a TT-Robotics claim
    model: str | None = None   # the tt-model label of a model container

    def to_dict(self) -> dict:
        return asdict(self)

    def describe(self) -> str:
        """`tt-model-gr00t-… (model gr00t-n1.7-3b-p150)`, for messages."""
        what = {"model": f"model {self.model}" if self.model else "a model container", "container": "a container",
                "process": f"pid {self.pid}", "claim": f"a TT-Robotics run, pid {self.pid}", "unknown": "cannot tell"}[self.kind]
        return f"{self.name} ({what})"


class ChipBusy(Exception):
    def __init__(self, busy: dict[int, Holder]):
        self.busy = busy
        super().__init__(", ".join(f"chip {c}: {h.describe()}" for c, h in sorted(busy.items())))


class NoSuchChip(Exception):
    def __init__(self, missing: list[int], present: list[int]):
        self.missing, self.present = missing, present
        super().__init__(f"no chip {', '.join(map(str, missing))} (this box has {', '.join(map(str, present)) or 'none'})")


def chip_ids() -> list[int]:
    """The chips of this box: the numbered nodes of /dev/tenstorrent (a listing; nothing is opened)."""
    try:
        return sorted(int(p.name) for p in DEV.iterdir() if p.name.isdigit())
    except OSError:
        return []


# ----------------------------------------------------------------------------------------------- what can be seen
def _iso(ts: float | None) -> str | None:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts)) if ts else None


def _boot_time() -> float:
    with contextlib.suppress(OSError, ValueError):
        for line in (PROC / "stat").read_text().splitlines():
            if line.startswith("btime "):
                return float(line.split()[1])
    return 0.0


def _process(pid: int) -> dict:
    """What /proc shows of a process to anyone: its command, start time and container (from its cgroup)."""
    base = PROC / str(pid)
    info: dict = {"pid": pid, "cmd": None, "exe": None, "since": None, "container": None}
    with contextlib.suppress(OSError):
        argv = (base / "cmdline").read_bytes().split(b"\0")
        info["cmd"] = " ".join(a.decode(errors="replace") for a in argv if a)[:200] or None
        info["exe"] = Path(argv[0].decode(errors="replace")).name if argv and argv[0] else None
    if not info["exe"]:
        with contextlib.suppress(OSError):
            info["exe"] = (base / "comm").read_text().strip()
    with contextlib.suppress(OSError, ValueError, IndexError):
        fields = (base / "stat").read_text().rsplit(")", 1)[1].split()
        info["since"] = _iso(_boot_time() + int(fields[19]) / os.sysconf("SC_CLK_TCK"))
    with contextlib.suppress(OSError):
        m = re.search(r"(?:docker-|/docker/)([0-9a-f]{64})", (base / "cgroup").read_text())
        info["container"] = m.group(1) if m else None
    return info


def _kmd_pids() -> dict[int, list[int]] | None:
    """chip -> pids holding it open, from the kernel driver; None when the driver publishes no lists."""
    if not KMD.is_dir():
        return None
    out: dict[int, list[int]] = {}
    for d in KMD.iterdir():
        if not d.name.isdigit():
            continue
        try:
            pids = {int(x) for x in (d / "pids").read_text().split() if x.isdigit()}
        except OSError:
            return None
        out[int(d.name)] = sorted(pids)
    return out


def _containers() -> list[dict] | None:
    """Running containers (`docker inspect` of `docker ps`), or None when docker does not answer."""
    try:
        ids = subprocess.run(["docker", "ps", "-q", "--no-trunc"], capture_output=True, text=True, timeout=10)
        if ids.returncode != 0:
            return None
        if not ids.stdout.split():
            return []
        r = subprocess.run(["docker", "inspect", *ids.stdout.split()], capture_output=True, text=True, timeout=20)
        if r.returncode != 0:
            return None
        return json.loads(r.stdout)
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None


def _container_chips(c: dict) -> set[int]:
    """The chips a container was given: tt-model's devices label, else its `--device /dev/tenstorrent/<n>`."""
    labels = (c.get("Config") or {}).get("Labels") or {}
    chips = {int(x) for x in re.split(r"[,\s]+", labels.get(DEVICES_LABEL) or "") if x.isdigit()}
    for d in (c.get("HostConfig") or {}).get("Devices") or []:
        m = re.fullmatch(r"/dev/tenstorrent/(\d+)", d.get("PathOnHost") or "")
        if m:
            chips.add(int(m.group(1)))
    return chips


def _container_holder(chip: int, c: dict, pid: int | None = None) -> Holder:
    labels = (c.get("Config") or {}).get("Labels") or {}
    model = labels.get(MODEL_LABEL)
    started = ((c.get("State") or {}).get("StartedAt") or "")[:19]
    return Holder(chip, "model" if model else "container", (c.get("Name") or c.get("Id", "")[:12]).lstrip("/"), pid,
                  started + "Z" if started else None, False, model)


def _claims() -> dict[int, Holder]:
    out = {}
    for chip in chip_ids():
        info = _claim_info(chip)
        if info:
            out[chip] = Holder(chip, "claim", info.get("label") or "tt-robotics", info.get("pid"), info.get("since"), True)
    return out


def _lock_path(chip: int) -> Path:
    return LOCKS / f"tt-robotics-chip-{chip}.lock"


def _claim_info(chip: int) -> dict | None:
    """The claim on `chip` if a live process holds its lock (a lock file nobody flocks is no claim)."""
    path = _lock_path(chip)
    try:
        f = path.open("r")
    except OSError:
        return None
    with f:
        try:
            fcntl.flock(f, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            with contextlib.suppress(ValueError):
                return json.loads(f.read() or "{}") or {"label": "tt-robotics"}
            return {"label": "tt-robotics"}
        fcntl.flock(f, fcntl.LOCK_UN)
    return None


def holders(*, watchers: dict[int, list[str]] | None = None, include_claims: bool = True) -> dict[int, Holder | None]:
    """chip -> who holds it (None: free); a TT-Robotics claim is shown before the container its run started. Pass a
    dict as `watchers` to also get the readers that are not holders."""
    chips = chip_ids()
    found: dict[int, Holder] = {}
    containers = _containers()
    by_id = {c.get("Id"): c for c in containers or []}
    for chip, h in (_claims() if include_claims else {}).items():
        found.setdefault(chip, h)
    kmd = _kmd_pids()
    for chip, pids in sorted((kmd or {}).items()):
        for pid in pids:
            info = _process(pid)
            if info["exe"] in WATCHERS:
                if watchers is not None:
                    watchers.setdefault(chip, []).append(info["exe"])
                continue
            if info["container"] and info["container"] in by_id:
                found.setdefault(chip, _container_holder(chip, by_id[info["container"]], pid))
            elif info["container"]:
                found.setdefault(chip, Holder(chip, "container", info["container"][:12], pid, info["since"]))
            else:
                found.setdefault(chip, Holder(chip, "process", info["cmd"] or info["exe"] or f"pid {pid}", pid, info["since"]))
    for c in containers or []:
        for chip in sorted(_container_chips(c)):
            found.setdefault(chip, _container_holder(chip, c))
    out: dict[int, Holder | None] = {}
    for chip in chips:
        if chip in found:
            out[chip] = found[chip]
        elif containers is None:
            out[chip] = Holder(chip, "unknown", "docker did not answer: the containers given this chip cannot be seen")
        elif kmd is None:
            out[chip] = Holder(chip, "unknown", "the tenstorrent driver lists no processes (/proc/driver/tenstorrent): "
                                                "who has the chip open cannot be seen")
        else:
            out[chip] = None
    return out


def free() -> list[int]:
    return [c for c, h in holders().items() if h is None]


SYSFS = Path("/sys/class/tenstorrent")


def facts(chip: int) -> dict:
    """What sysfs says of a chip without opening it: card type, ASIC temperature and power (hwmon), firmware."""
    base = SYSFS / f"tenstorrent!{chip}"

    def read(p: Path) -> str | None:
        with contextlib.suppress(OSError):
            return p.read_text().strip() or None
        return None

    out: dict = {"card": read(base / "tt_card_type"), "firmware": read(base / "tt_fw_bundle_ver"), "temp_c": None, "power_w": None}
    with contextlib.suppress(OSError):
        for hw in sorted((base / "device" / "hwmon").iterdir()):
            t, w = read(hw / "temp1_input"), read(hw / "power1_input")
            if t and t.lstrip("-").isdigit():
                out["temp_c"] = round(int(t) / 1000, 1)
            if w and w.isdigit():
                out["power_w"] = round(int(w) / 1_000_000, 1)
            break
    return out


def board() -> list[dict]:
    """Every chip with its holder (None: free), the readers watching it, and its sysfs facts: GET /api/robotics/chips."""
    watchers: dict[int, list[str]] = {}
    held = holders(watchers=watchers)
    return [{"id": c, "free": h is None, "holder": h.to_dict() if h else None, "watchers": sorted(set(watchers.get(c, []))),
             **facts(c)} for c, h in held.items()]


# ------------------------------------------------------------------------------------------------------- claims
@dataclass
class Claim:
    chips: list[int]
    label: str
    pid: int = field(default_factory=os.getpid)
    since: str = field(default_factory=lambda: _iso(time.time()))
    _files: list = field(default_factory=list, repr=False)

    def release(self) -> None:
        for f in self._files:
            with contextlib.suppress(OSError):
                fcntl.flock(f, fcntl.LOCK_UN)
                f.close()
        self._files.clear()

    def __enter__(self) -> "Claim":
        return self

    def __exit__(self, *exc) -> None:
        self.release()


def claim(chips: list[int], label: str, *, allow: set[int] | frozenset = frozenset()) -> Claim:
    """Claim `chips` for this process (use as a context manager). Refuses chips that do not exist or are held
    (`ChipBusy` names every holder), except those in `allow` (chips the caller itself freed, `--take-chips`)."""
    present = chip_ids()
    missing = [c for c in chips if c not in present]
    if missing:
        raise NoSuchChip(missing, present)
    c = Claim(sorted(set(chips)), label)
    try:
        for chip in c.chips:                      # the lock first, then the look: two runs cannot both pass
            path = _lock_path(chip)
            f = path.open("a+")
            with contextlib.suppress(OSError):
                path.chmod(0o666)
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                f.close()
                h = _claims().get(chip) or Holder(chip, "claim", "tt-robotics", ours=True)
                raise ChipBusy({chip: h}) from None
            c._files.append(f)
            f.seek(0)
            f.truncate()
            f.write(json.dumps({"pid": c.pid, "label": label, "since": c.since, "chips": c.chips}))
            f.flush()
        held = {chip: h for chip, h in holders(include_claims=False).items() if chip in c.chips and h is not None and chip not in allow}
        own = {chip: h for chip, h in _claims().items() if chip in c.chips and h.pid != c.pid}
        if held or own:
            raise ChipBusy({**own, **held})
    except BaseException:
        c.release()
        raise
    return c
