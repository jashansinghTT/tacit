# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""What each recipe group is doing on this box (ttcli.md D9), from docker and the models themselves.

A group is ours and running when a container named `tt-model-<manifest_name>-<profile>` (or, served by
`tt-model deploy up` from the stack file, `tt-model-<manifest_name>-<profile>.<instance>`) holds exactly the group's
chips; it is recognised by that name, never by the bundle's `.repo` label or the manifest path it was served from. Its state is one of:

- `ready`: every member answers its health URL (and the co-host status says every member is ready);
- `booting`: our container runs but is not ready yet (wait for it; not a conflict);
- `absent`: no container of ours, the chips are free and no port answers;
- `blocked`: something else holds one of its chips (another container, or the same bundle on another
  chip), or a member port answers with no container of ours behind it. `blocked_by` says what, and `held_by`
  names what another container serves when one holds the chip.

Everything that touches the world goes through `Box` (docker, HTTP, ports, processes, the disk), so tests pass a
fake one. Probes time out after 2 s.
"""
from __future__ import annotations

import json
import os
import shutil
import signal
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

PROBE_TIMEOUT = 2.0


@dataclass
class Container:
    name: str
    running: bool
    chips: list[int]
    labels: dict = field(default_factory=dict)
    image: str = ""
    started_at: str = ""   # docker's State.StartedAt: tells a fresh start from the same container still running
    ports: list[int] = field(default_factory=list)   # host ports it publishes (a co-host publishes one per member)
    user: str = ""         # docker's Config.User: tt-model runs a model as `uid:gid` of whoever served it

    @property
    def serves(self) -> str:
        """What it serves, for messages: the tt-model name, else the image."""
        return self.labels.get("org.tenstorrent.tt-model") or self.image or self.name


class DockerUnavailable(RuntimeError):
    pass


class Box:
    """The real box. Tests replace it with a fake that has the same methods."""

    def containers(self) -> list[Container]:
        try:
            ids = subprocess.run(["docker", "ps", "-q", "--no-trunc"], capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise DockerUnavailable(str(e)) from e
        if ids.returncode != 0:
            raise DockerUnavailable(ids.stderr.strip() or "docker ps failed")
        if not ids.stdout.split():
            return []
        out = subprocess.run(["docker", "inspect", *ids.stdout.split()], capture_output=True, text=True, timeout=20)
        if out.returncode != 0:
            raise DockerUnavailable(out.stderr.strip() or "docker inspect failed")
        return [_container(c) for c in json.loads(out.stdout or "[]")]

    def get(self, url: str, timeout: float = PROBE_TIMEOUT) -> tuple[int, Any]:
        """(HTTP status, JSON body or None); status 0 when nothing answered."""
        try:
            r = httpx.get(url, timeout=timeout)
        except httpx.HTTPError:
            return 0, None
        try:
            return r.status_code, r.json()
        except ValueError:
            return r.status_code, None

    def port_open(self, host: str, port: int) -> bool:
        try:
            with socket.create_connection((host, port), timeout=0.3):
                return True
        except OSError:
            return False

    def run(self, argv: list[str], log: Path, env: dict | None = None) -> int:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a") as f:
            f.write(f"\n$ {' '.join(argv)}\n")
            f.flush()
            return subprocess.run(argv, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env).returncode

    def spawn(self, argv: list[str], log: Path, env: dict | None = None) -> int:
        """Start a detached process (its own session, output to `log`); returns its pid."""
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a") as f:
            p = subprocess.Popen(argv, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env,
                                 start_new_session=True)
        return p.pid

    def cmdline(self, pid: int) -> str:
        try:
            return Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace").strip()
        except OSError:
            return ""

    def kill(self, pid: int, sig: int = signal.SIGTERM) -> bool:
        try:
            os.kill(pid, sig)
            return True
        except (ProcessLookupError, PermissionError):
            return False

    def alive(self, pid: int) -> bool:
        return self.kill(pid, 0) and bool(self.cmdline(pid))

    # what `demo up` reads before it downloads anything (disk.plan) ------------------------------------------
    def tt_model_state(self, tt_model: str, repos: list[str]) -> dict | None:
        """Which of `repos` tt-model has pulled, and its cache directories (`cli.tt_model.local_state`)."""
        from .cli import tt_model as ttm
        return ttm.local_state(tt_model, repos)

    def has_image(self, tag: str) -> bool:
        try:
            return subprocess.run(["docker", "image", "inspect", tag], capture_output=True, timeout=30,
                                  check=False).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return False

    def docker_root(self) -> str:
        """Where docker keeps its images (`docker info`), else its default."""
        try:
            out = subprocess.run(["docker", "info", "--format", "{{.DockerRootDir}}"], capture_output=True, text=True,
                                 timeout=30, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return "/var/lib/docker"
        return out.stdout.strip() if out.returncode == 0 and out.stdout.strip().startswith("/") else "/var/lib/docker"

    def disk(self, path: str) -> tuple[str, int]:
        """(mount point, free bytes) of the filesystem that holds `path`, or would: its nearest existing parent."""
        p = Path(path).expanduser()
        while not p.exists() and p != p.parent:
            p = p.parent
        mount = p.resolve()
        while not os.path.ismount(mount) and mount != mount.parent:
            mount = mount.parent
        return str(mount), shutil.disk_usage(p).free

    def dir_bytes(self, path: str) -> int:
        """Bytes on disk under `path`, each file once, counted where a link points (0 when it is missing): a Hugging
        Face repo directory holds links into a blob store, its own `blobs/` or the `hub/blobs/` that newer
        huggingface_hub releases share between repos."""
        total, seen = 0, set()
        for root, _dirs, files in os.walk(path):
            for f in files:
                try:
                    st = os.stat(os.path.join(root, f))   # through a link; a broken one is skipped
                except OSError:
                    continue
                if (st.st_dev, st.st_ino) not in seen:
                    seen.add((st.st_dev, st.st_ino))
                    total += st.st_blocks * 512
        return total

    def processes(self) -> list[dict]:
        """This user's processes: pid, command line, and the state directory their environment names
        (`TT_ROBOTICS_HOME`, else the old `TACIT_HOME`; "" when neither). Nothing else of the environment is kept."""
        out, uid = [], os.getuid()
        for d in Path("/proc").iterdir():
            if not d.name.isdigit():
                continue
            try:
                if d.stat().st_uid != uid:
                    continue
                cmd = (d / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace").strip()
                env = (d / "environ").read_bytes().split(b"\0")
            except OSError:
                continue
            homes = {k: v for k, _, v in (e.decode(errors="replace").partition("=") for e in env)
                     if k in ("TT_ROBOTICS_HOME", "TACIT_HOME")}
            out.append({"pid": int(d.name), "cmd": cmd, "home": homes.get("TT_ROBOTICS_HOME") or homes.get("TACIT_HOME") or ""})
        return out


def _container(c: dict) -> Container:
    devices = (c.get("HostConfig") or {}).get("Devices") or []
    chips = sorted({int(d["PathOnHost"].rsplit("/", 1)[1]) for d in devices
                    if str(d.get("PathOnHost", "")).startswith("/dev/tenstorrent/") and d["PathOnHost"].rsplit("/", 1)[1].isdigit()})
    labels = (c.get("Config") or {}).get("Labels") or {}
    if not chips and labels.get("org.tenstorrent.tt-model.devices"):
        chips = [int(x) for x in labels["org.tenstorrent.tt-model.devices"].split(",") if x.strip().isdigit()]
    return Container(name=(c.get("Name") or "").lstrip("/"), running=bool((c.get("State") or {}).get("Running")),
                     chips=chips, labels=labels, image=(c.get("Config") or {}).get("Image", ""),
                     started_at=(c.get("State") or {}).get("StartedAt") or "",
                     ports=sorted({int(b["HostPort"]) for v in ((c.get("NetworkSettings") or {}).get("Ports") or {}).values()
                                   for b in (v or []) if str(b.get("HostPort", "")).isdigit()}),
                     user=str((c.get("Config") or {}).get("User") or ""))


def member_url(host: str, m: dict) -> str:
    return f"http://{host}:{m['port']}{m.get('api', '')}"


def _probe_group(group: dict, host: str, box: Box) -> list[dict]:
    """Every member's readiness: its health URL answers 200, and the co-host status (if any) says ready."""
    urls = [f"http://{host}:{m['port']}{m['health']}" for m in group["members"]]
    status_url = f"http://{host}:{group['status_port']}/" if group.get("status_port") else None
    with ThreadPoolExecutor(max_workers=len(urls) + 1) as pool:
        healths = list(pool.map(lambda u: box.get(u)[0] == 200, urls))
        status = box.get(status_url) if status_url else (0, None)
    st_members = (status[1] or {}).get("members") if isinstance(status[1], dict) else None
    out = []
    for m, ok in zip(group["members"], healths):
        ready = ok
        if status_url:
            info = (st_members or {}).get(m["name"]) if isinstance(st_members, dict) else None
            ready = ok and bool(info.get("ready") if isinstance(info, dict) else info)
        out.append({"name": m["name"], "key": m.get("key", m["name"]), "model": m.get("model", m["name"]),
                    "url": member_url(host, m), "ready": ready})
    return out


def group_state(group: dict, containers: list[Container] | None, host: str, box: Box, started: dict | None = None) -> dict:
    """The board row for one recipe group. `containers` is None when docker could not be read."""
    chips = group["chip_list"]
    row = {"name": group["name"], "title": group.get("title", group["name"]), "bundle": group["bundle"], "chips": chips,
           "container": group["container"], "optional": bool(group.get("optional")),
           "started_by_tt_robotics": bool((started or {}).get("started_by_tt_robotics")), "members": [], "state": "absent"}
    members = _probe_group(group, host, box)
    row["members"] = members
    all_ready = all(m["ready"] for m in members)
    if containers is None:   # no docker: judge by the models alone
        row["state"] = "ready" if all_ready else ("booting" if any(m["ready"] for m in members) else "absent")
        return row
    names = group.get("containers") or [group["container"]]
    ours = next((c for c in containers if c.running and c.name in names), None)
    if ours is not None and sorted(ours.chips) != sorted(chips):
        row.update(state="blocked", blocked_by=f"{ours.name} runs on chip {','.join(map(str, ours.chips)) or '?'}, "
                                               f"not chip {group['chips']}")
        return row
    if ours is None:
        holder = next((c for c in containers if c.running and set(c.chips) & set(chips)), None)
        if holder is not None:
            row.update(state="blocked", held_by=holder.serves, blocked_by=f"{holder.name} ({holder.serves}) holds chip "
                                                   f"{','.join(str(x) for x in sorted(set(holder.chips) & set(chips)))}")
            return row
        busy = next((m for m in group["members"] if box.port_open(host, m["port"])), None)
        if busy is not None:
            row.update(state="blocked", blocked_by=f"port {busy['port']} answers, but no {group['container']} container runs")
            return row
        return row
    row["container"] = ours.name
    row["state"] = "ready" if all_ready else "booting"
    return row


def read(recipe: dict, box: Box | None = None, state: dict | None = None) -> dict:
    """`{"docker": bool, "groups": [row, ...]}` for every group of `recipe`; `state` is run/state.json."""
    box = box or Box()
    host = recipe.get("host", "127.0.0.1")
    try:
        containers: list[Container] | None = box.containers()
        docker_ok = True
    except DockerUnavailable:
        containers, docker_ok = None, False
    started = (state or {}).get("groups", {})
    groups = recipe.get("groups", [])
    with ThreadPoolExecutor(max_workers=max(1, len(groups))) as pool:
        rows = list(pool.map(lambda g: group_state(g, containers, host, box, started.get(g["name"])), groups))
    return {"docker": docker_ok, "groups": rows}
