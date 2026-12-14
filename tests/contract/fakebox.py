# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""A fake box for `tt_robotics.board.Box`: containers, health URLs, open ports, processes, and what
`tt-model serve` / `tt-model stop` do to them. Nothing touches docker, the network or a chip."""
from __future__ import annotations

import signal
from pathlib import Path

from tt_robotics import board, config, recipes


class FakeBox(board.Box):
    def __init__(self, recipe: dict | None = None):
        self.recipe = recipe or recipes.load()
        self.host = self.recipe.get("host", "127.0.0.1")
        self.items: list[board.Container] = []
        self.health: dict[str, tuple[int, object]] = {}
        self.ports: set[int] = set()
        self.runs: list[list[str]] = []
        self.behaviour: dict[str, str] = {}     # group -> ready (default) | boot | fail
        self.procs: dict[int, dict] = {}
        self.next_pid = 40000
        self.docker_down = False

    # what the board reads ------------------------------------------------------
    def containers(self):
        if self.docker_down:
            raise board.DockerUnavailable("permission denied")
        return list(self.items)

    def get(self, url, timeout=board.PROBE_TIMEOUT):
        return self.health.get(url, (0, None))

    def port_open(self, host, port):
        return port in self.ports

    # set the scene -------------------------------------------------------------
    def group(self, name: str) -> dict:
        return next(g for g in self.recipe["groups"] if g["name"] == name)

    def container(self, name: str, chips: list[int], labels: dict | None = None) -> None:
        self.items.append(board.Container(name=name, running=True, chips=chips, labels=labels or {}))

    def answer(self, name: str, ready: bool = True, not_ready: tuple = ()) -> None:
        g = self.group(name)
        for m in g["members"]:
            self.health[f"http://{self.host}:{m['port']}{m['health']}"] = (200, {}) if ready else (0, None)
            self.ports.add(m["port"])
        if g.get("status_port"):
            self.health[f"http://{self.host}:{g['status_port']}/"] = (200, {"members": {
                m["name"]: {"ready": ready and m["name"] not in not_ready} for m in g["members"]}})

    def running(self, name: str, state: str = "ready", **kw) -> None:
        g = self.group(name)
        self.container(g["container"], g["chip_list"], kw.get("labels"))
        if state == "ready":
            self.answer(name)

    def silence(self, name: str) -> None:
        g = self.group(name)
        for m in g["members"]:
            self.health.pop(f"http://{self.host}:{m['port']}{m['health']}", None)
            self.ports.discard(m["port"])
        if g.get("status_port"):
            self.health.pop(f"http://{self.host}:{g['status_port']}/", None)

    # what tt-robotics does -------------------------------------------------------------
    def run(self, argv, log: Path, env=None):
        self.runs.append(list(argv))
        if argv[1] == "deploy":
            return self._deploy(argv[2], Path(argv[3]), log)
        verb, target = argv[1], argv[2]
        g = next((g for g in self.recipe["groups"] if recipes.serve_target(g) == target), None)
        if verb == "serve" and g is not None:
            how = self.behaviour.get(g["name"], "ready")
            if how == "fail":
                return 1
            if how == "crash":   # serve fails but leaves a container behind
                self.running(g["name"], "boot")
                return 1
            self.running(g["name"], "ready" if how == "ready" else "boot")
            return 0
        if verb == "stop" and g is not None:
            self.items = [c for c in self.items if c.name != g["container"]]
            self.silence(g["name"])
            return 0
        return 2

    def _deploy(self, action: str, file: Path, log: Path) -> int:
        """`tt-model deploy up|down FILE`, as tt-model does it: up starts every instance in the file and, when one
        fails, stops all it started; down stops the file's instances."""
        import yaml
        groups = [self.group(i["name"]) for i in yaml.safe_load(file.read_text())["instances"]]
        if action == "down":
            for g in groups:
                self.items = [c for c in self.items if c.name not in g["containers"]]
                self.silence(g["name"])
            return 0
        ok, bad = [], []
        for g in groups:
            how = self.behaviour.get(g["name"], "ready")
            if how in ("fail", "crash"):
                bad.append(g["name"])
                continue
            ok.append(g["name"])
            self.running(g["name"], "ready" if how == "ready" else "boot")
        if bad:
            for n in ok:
                self.items = [c for c in self.items if c.name not in self.group(n)["containers"]]
                self.silence(n)
            log.parent.mkdir(parents=True, exist_ok=True)
            with log.open("a") as f:
                f.write("".join(f"  ✗ {n}: boot failed\n" for n in bad))
                f.write(f"error: reference: {', '.join(bad)} did not come up; stopped the deployment\n")
            return 1
        return 0

    def app_up(self, port: int, home: str | None = None, pid: int | None = None) -> int:
        pid = pid or self.next_pid
        self.next_pid += 1
        url = f"http://{self.host}:{port}"
        self.procs[pid] = {"cmd": f"/venv/bin/python -m tt_robotics.cli serve --port {port}", "url": url,
                           "home": home or str(config.HOME)}
        self.health[f"{url}/api/health"] = (200, {"ok": True, "home": home or str(config.HOME), "pid": pid, "version": "2.1.0b1"})
        self.ports.add(port)
        return pid

    def spawn(self, argv, log: Path, env=None):
        port = int(argv[argv.index("--port") + 1])
        pid = self.app_up(port)
        import json
        config.RUN_DIR.mkdir(parents=True, exist_ok=True)
        (config.RUN_DIR / "app.json").write_text(json.dumps({"pid": pid, "port": port, "url": f"http://{self.host}:{port}",
                                                            "home": str(config.HOME)}))
        return pid

    def cmdline(self, pid):
        return self.procs.get(pid, {}).get("cmd", "")

    def kill(self, pid, sig=signal.SIGTERM):
        if pid not in self.procs:
            return False
        if sig != 0:
            p = self.procs.pop(pid)
            self.health.pop(f"{p['url']}/api/health", None)
            self.ports.discard(int(p["url"].rsplit(":", 1)[1]))
            (config.RUN_DIR / "app.json").unlink(missing_ok=True)
        return True

    def alive(self, pid):
        return pid in self.procs

    def processes(self):
        return [{"pid": pid, "cmd": p["cmd"], "home": p.get("home", "")} for pid, p in self.procs.items()]

    # assertions ------------------------------------------------------------------
    def served(self) -> list[list[str]]:
        return [a for a in self.runs if a[1] == "serve"]

    def deployed(self) -> list[tuple[str, list[str]]]:
        """Each `tt-model deploy up|down` run: (up | down, the instance names in its file)."""
        import yaml
        return [(a[2], [i["name"] for i in yaml.safe_load(Path(a[3]).read_text())["instances"]])
                for a in self.runs if a[1] == "deploy"]

    def stopped(self) -> list[str]:
        return [a[2] for a in self.runs if a[1] == "stop"]
