# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The training backend, tt_rsl_rl, installed once into its own environment (v3 D9).

tt_rsl_rl (github.com/changh95/tt_rsl_rl, BSD-3-Clause) runs rsl_rl's PPO on Blackhole through TTNN. It is not
vendored: this module checks it out at a pinned commit under `TT_ROBOTICS_HOME/tools/tt_rsl_rl/` and gives it a
Python environment of its own (the ttnn wheel needs numpy < 2 and pins its own runtime, which TT-Robotics' environment
must not inherit). What gets installed depends on the run:

    base  the checkout, a Python 3.12 environment, torch (CPU) and rsl_rl      every run (`--backend cpu` needs no more)
    tt    the ttnn wheel, the sfpi toolchain its JIT compiles kernels with,    runs on the chips
          and the container image a chip run executes in (container.py)
    sim   MuJoCo (gymnasium), the video encoder and pyzmq (tt_rsl_rl's       playback with a video, Isaac Lab over
          env bridge)                                                          the bridge
    g1    the Unitree G1 model of MuJoCo Menagerie (38 MB, GitHub)             the g1-walk task

Every step is one progress line and is skipped when already done, so an interrupted install continues where it
stopped. `install.json` records what is installed and from which pins; a change of pin reinstalls."""
from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import tarfile
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from ... import config
from ...cli.common import prog as _prog
from ...cli.ui import Failure, Ui, tilde

REPO_URL = "https://github.com/changh95/tt_rsl_rl"
COMMIT = "69b06dc8c13a3483ca61c3bb7bdecf2c2236dd8b"   # main, 2026-11-11: phase 8.5 (RNN) done
PYTHON = "3.12"                                        # the ttnn wheel exists for cp310 and cp312
TORCH_INDEX = "https://download.pytorch.org/whl/cpu"
# docs/porting/ENV.md of that commit: torch 2.11.0+cpu, numpy < 2 (tt-metal's bound), ttnn 0.81.1, sfpi 7.89.0.
BASE_PACKAGES = ("torch==2.11.0+cpu", "numpy>=1.24.4,<2")
TTNN_PACKAGE = "ttnn==0.81.1"
SFPI_VERSION = "7.89.0"
SFPI_URL = f"https://github.com/tenstorrent/sfpi/releases/download/{SFPI_VERSION}/sfpi_{SFPI_VERSION}_x86_64_debian.txz"
SFPI_SHA256 = "de16ebb14decfa4930a6f1b75c14655330cd62653bb38d90bd108163b610b954"
# A chip run executes in a small local image (container.py): python:3.12-slim (Debian 12, glibc 2.36; the ttnn wheel
# needs 2.34), pinned by digest, plus the system libraries the slim image lacks: libatomic for the ttnn wheel (which
# vendors hwloc, MPI and numa), and MPC, MPFR and expat for the sfpi compiler that builds the kernels (found with ldd).
# Built here, never pushed; its tag is a hash of its Dockerfile.
BASE_IMAGE = "python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
RUN_PACKAGES = ("libatomic1", "libmpc3", "libmpfr6", "libexpat1")
RUN_DOCKERFILE = (f"FROM {BASE_IMAGE}\n"
                  "RUN apt-get update && apt-get install -y --no-install-recommends " + " ".join(RUN_PACKAGES) +
                  " && rm -rf /var/lib/apt/lists/*\n"
                  "LABEL org.tenstorrent.tt-robotics=train-runner\n")
RUN_IMAGE = "tt-robotics-train-runner:" + hashlib.sha256(RUN_DOCKERFILE.encode()).hexdigest()[:12]
SIM_PACKAGES = ("gymnasium[mujoco]==1.4.0", "imageio-ffmpeg==0.8.1", "pyzmq==26.4.0")   # pyzmq: the env bridge to Isaac Lab
MENAGERIE_COMMIT = "370c43965323c0944b433b202aac5058b5f907a9"   # what the commit's scripts/fetch_g1_model.sh pins

COMPONENTS = ("base", "tt", "sim", "g1")
_PINS = {"commit": COMMIT, "python": PYTHON, "base": BASE_PACKAGES, "tt": [TTNN_PACKAGE, SFPI_SHA256, RUN_IMAGE],
         "sim": list(SIM_PACKAGES), "g1": [MENAGERIE_COMMIT]}


def tool_dir() -> Path:
    return config.HOME / "tools" / "tt_rsl_rl"


def downloads_dir() -> Path:
    """Downloads kept per user, as uv keeps its wheels: a second TT-Robotics home (a checkout, the installed tool) does
    not fetch the 80 MB toolchain again. Each file is checked by its sha256 before use."""
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "tt-robotics" / "downloads"


@dataclass(frozen=True)
class Tool:
    """An installed tt_rsl_rl: where its checkout and its interpreter are."""
    root: Path

    @property
    def src(self) -> Path:
        return self.root / "src"

    @property
    def venv(self) -> Path:
        return self.root / "venv"

    @property
    def python(self) -> Path:
        return self.venv / "bin" / "python"

    @property
    def log(self) -> Path:
        return self.root / "install.log"

    @property
    def manifest_path(self) -> Path:
        return self.root / "install.json"


def short(commit: str = COMMIT) -> str:
    return commit[:7]


def _pins_key(component: str) -> str:
    """A fingerprint of everything that decides what `component` is; a changed pin reinstalls it."""
    pins = {"commit": COMMIT, "python": PYTHON, component: _PINS[component]}
    return hashlib.sha256(json.dumps(pins, sort_keys=True).encode()).hexdigest()[:16]


def read_manifest(tool: Tool | None = None) -> dict:
    tool = tool or Tool(tool_dir())
    try:
        data = json.loads(tool.manifest_path.read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def installed(tool: Tool | None = None) -> set[str]:
    """The components installed from the current pins."""
    m = read_manifest(tool)
    if m.get("commit") != COMMIT:
        return set()
    comps = m.get("components") or {}
    return {c for c in COMPONENTS if (comps.get(c) or {}).get("pins") == _pins_key(c)}


def status() -> dict:
    """What is installed, for `train --list --json` and `GET /api/robotics/train/tasks`."""
    tool = Tool(tool_dir())
    have = installed(tool)
    return {"framework": "tt_rsl_rl", "repo": REPO_URL, "commit": COMMIT, "path": str(tool.root),
            "components": {c: c in have for c in COMPONENTS}}


# ------------------------------------------------------------------------------------------------- the install
class _Installer:
    def __init__(self, tool: Tool, ui: Ui):
        self.tool, self.ui = tool, ui

    def run(self, argv: list[str], what: str, cwd: Path | None = None, env: dict | None = None, stdin_text: str | None = None) -> str:
        """Run one install command, its output appended to install.log; a failure is a card naming the step."""
        with self.tool.log.open("a") as log:
            log.write(f"\n$ {' '.join(map(str, argv))}\n")
            log.flush()
            start = log.tell()
            try:   # straight into the log, so `tail -f install.log` shows a long download as it goes
                p = subprocess.run([str(a) for a in argv], cwd=cwd, env={**os.environ, **(env or {})}, stdout=log,
                                   stderr=subprocess.STDOUT, input=stdin_text.encode() if stdin_text is not None else None)
            except FileNotFoundError as e:
                raise Failure(f"Could not {what}: {Path(argv[0]).name} is not installed", detail=str(e),
                              actions=_missing_tool_actions(Path(argv[0]).name), log_path=str(self.tool.log)) from None
        with self.tool.log.open(errors="replace") as log:
            log.seek(start)
            output = log.read()
        if p.returncode != 0:
            lines = [ln for ln in output.splitlines() if ln.strip()]
            how = f"was stopped by signal {-p.returncode}" if p.returncode < 0 else f"exited with {p.returncode}"
            raise Failure(f"Could not {what}", detail=f"{Path(argv[0]).name} {how}.",
                          evidence=(lines[-1] if lines else "")[:300], consequence="Training did not start.",
                          actions=[f"Check the network, then run `{_prog()} train --setup` again: it continues where it stopped"],
                          log_path=str(self.tool.log))
        return output

    def uv_pip(self, *args: str, what: str) -> None:
        env = {"UV_HTTP_TIMEOUT": os.environ.get("UV_HTTP_TIMEOUT", "300"), "VIRTUAL_ENV": str(self.tool.venv)}
        self.run([_uv(), "pip", "install", "--python", str(self.tool.python), *args], what, env=env)

    # ---- base
    def fetch_source(self) -> None:
        src = self.tool.src
        if _git_head(src) == COMMIT:
            return
        if src.exists():
            shutil.rmtree(src)
        src.mkdir(parents=True)
        git, env = "git", {"GIT_TERMINAL_PROMPT": "0"}
        what = f"fetch tt_rsl_rl {short()}"
        self.run([git, "init", "-q", str(src)], what, env=env)
        self.run([git, "-C", src, "remote", "add", "origin", REPO_URL], what, env=env)
        # Its docs/ hold 16 MB of curves and videos that training never reads.
        self.run([git, "-C", src, "sparse-checkout", "set", "--no-cone", "/*", "!/docs/"], what, env=env)
        self.run([git, "-C", src, "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", COMMIT], what, env=env)
        self.run([git, "-C", src, "checkout", "-q", "FETCH_HEAD"], what, env=env)
        if _git_head(src) != COMMIT:
            raise Failure(f"Could not {what}", detail=f"The checkout is at {_git_head(src)}, not {COMMIT}.",
                          log_path=str(self.tool.log))

    def make_venv(self) -> None:
        if self.tool.python.exists():
            return
        self.run([_uv(), "venv", "-q", "--python", PYTHON, str(self.tool.venv)], f"create a Python {PYTHON} environment")

    def install_base(self) -> None:
        # rsl-rl-lib (editable: the package of the checkout) brings tensordict, onnx, tensorboard and GitPython.
        self.uv_pip("--extra-index-url", TORCH_INDEX, "--index-strategy", "unsafe-best-match", *BASE_PACKAGES,
                    "-e", str(self.tool.src), what="install torch (CPU) and rsl_rl")

    # ---- tt
    def install_ttnn(self) -> None:
        self.uv_pip(TTNN_PACKAGE, "numpy>=1.24.4,<2", what=f"install {TTNN_PACKAGE}")

    def install_sfpi(self) -> None:
        runtime = _ttnn_runtime(self.tool)
        if runtime is None:
            raise Failure("Could not find the ttnn package's runtime directory", detail=f"in {tilde(self.tool.venv)}",
                          actions=[f"Remove {tilde(self.tool.root)} and run `{_prog()} train --setup` again"])
        if _sfpi_version(runtime / "sfpi") == SFPI_VERSION:
            return
        want = _wheel_sfpi_version(runtime)
        if want and want != SFPI_VERSION:
            raise Failure("The ttnn wheel expects another sfpi toolchain", detail=f"wheel: {want}, pinned: {SFPI_VERSION}",
                          consequence="Kernels could not be compiled.")
        archive = downloads_dir() / f"sfpi_{SFPI_VERSION}_x86_64_debian.txz"
        archive.parent.mkdir(parents=True, exist_ok=True)
        what = f"download the sfpi {SFPI_VERSION} toolchain"
        if not (archive.exists() and _sha256(archive) == SFPI_SHA256):
            _download(SFPI_URL, archive, what, self.tool.log)
        got = _sha256(archive)
        if got != SFPI_SHA256:
            archive.unlink(missing_ok=True)
            raise Failure(f"The sfpi {SFPI_VERSION} download does not match its sha256", detail=f"got {got}",
                          evidence=f"expected {SFPI_SHA256}", consequence="It was deleted and not installed.",
                          actions=[f"Run `{_prog()} train --setup` again"])
        # Unpack beside it, then move it into place: an interrupted unpack never looks like an installed toolchain.
        staging = runtime / ".sfpi-unpacking"
        shutil.rmtree(staging, ignore_errors=True)
        staging.mkdir()
        with tarfile.open(archive) as tar:
            tar.extractall(staging, filter="data")
        shutil.rmtree(runtime / "sfpi", ignore_errors=True)
        (staging / "sfpi").rename(runtime / "sfpi")
        shutil.rmtree(staging, ignore_errors=True)
        if _sfpi_version(runtime / "sfpi") != SFPI_VERSION:
            raise Failure(f"The sfpi {SFPI_VERSION} archive did not unpack as expected", detail=f"into {tilde(runtime)}")

    def build_image(self) -> None:
        if not shutil.which("docker"):
            raise Failure("docker is needed to train on the chips",
                          detail="Each chip run executes in a container that sees only its chips.",
                          actions=["Install docker (the same one tt uses to serve models)",
                                   f"Or train on the CPU: {_prog()} train TASK --backend cpu"])
        if subprocess.run(["docker", "image", "inspect", RUN_IMAGE], capture_output=True).returncode == 0:
            return
        if subprocess.run(["docker", "image", "inspect", BASE_IMAGE], capture_output=True).returncode != 0:
            self.run(["docker", "pull", BASE_IMAGE], "pull python:3.12-slim for chip runs")
        self.run(["docker", "build", "--quiet", "-t", RUN_IMAGE, "-"], "build the container image for chip runs",
                 stdin_text=RUN_DOCKERFILE)

    # ---- sim, g1
    def install_sim(self) -> None:
        self.uv_pip(*SIM_PACKAGES, "numpy>=1.24.4,<2", what="install MuJoCo, the video encoder and pyzmq")

    def fetch_g1(self) -> None:
        scene = self.tool.src / ".run" / "assets" / "mujoco_menagerie" / "unitree_g1" / "scene_mjx.xml"
        if scene.exists() and _git_head(scene.parents[1]) == MENAGERIE_COMMIT:
            return
        self.run(["bash", self.tool.src / "scripts" / "fetch_g1_model.sh"], "fetch the Unitree G1 model",
                 env={"GIT_TERMINAL_PROMPT": "0"})



def _missing_tool_actions(name: str) -> list[str]:
    if name == "uv":
        return ["Install uv: curl -LsSf https://astral.sh/uv/install.sh | sh"]
    return [f"Install {name} and run `{_prog()} train --setup` again"]


def _uv() -> str:
    """uv: on PATH, else where its installer and tt put it."""
    for cand in (shutil.which("uv"), Path.home() / ".local" / "bin" / "uv", Path.home() / ".cargo" / "bin" / "uv"):
        if cand and Path(cand).exists():
            return str(cand)
    return "uv"


def _git_head(path: Path) -> str | None:
    if not (path / ".git").exists():
        return None
    p = subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def _ttnn_runtime(tool: Tool) -> Path | None:
    """`ttnn/runtime` of the installed wheel, found without importing ttnn."""
    p = subprocess.run([str(tool.python), "-I", "-c",
                        "import importlib.util as u; s = u.find_spec('ttnn'); print(s.submodule_search_locations[0] if s else '')"],
                       capture_output=True, text=True)
    root = p.stdout.strip()
    return Path(root) / "runtime" if p.returncode == 0 and root and (Path(root) / "runtime").is_dir() else None


def _sfpi_version(sfpi: Path) -> str | None:
    """The version of an unpacked sfpi toolchain, as its compiler says it: `riscv-tt-elf-gcc (tenstorrent/sfpi:7.89.0[…])`."""
    gcc = sfpi / "compiler" / "bin" / "riscv-tt-elf-gcc"
    if not gcc.exists():
        return None
    try:
        p = subprocess.run([str(gcc), "--version"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"sfpi:([0-9][0-9.]*[0-9])", p.stdout)
    return m.group(1) if m else None


def _wheel_sfpi_version(runtime: Path) -> str | None:
    """The sfpi release the ttnn wheel was built against (`sfpi-version`, a shell fragment), if it ships one."""
    for f in (runtime.parent / "tt_metal" / "sfpi-version", runtime / "sfpi-version"):
        with contextlib.suppress(OSError):
            for line in f.read_text().splitlines():
                if line.startswith("sfpi_version="):
                    return line.split("=", 1)[1].strip("'\"")
    return None


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _download(url: str, dest: Path, what: str, log: Path, attempts: int = 5) -> None:
    """Download `url` to `dest` through `dest.part`, continuing a partial download (HTTP Range) after an error or an
    earlier interrupted install: on a slow link an 80 MB archive is then never started over."""
    part = dest.with_name(dest.name + ".part")
    error: Exception | None = None
    for attempt in range(attempts):
        have = part.stat().st_size if part.exists() else 0
        req = urllib.request.Request(url, headers={"Range": f"bytes={have}-"} if have else {})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                resumed = have > 0 and r.status == 206
                with part.open("ab" if resumed else "wb") as f:
                    shutil.copyfileobj(r, f, 1 << 20)
            part.replace(dest)
            return
        except urllib.error.HTTPError as e:
            if e.code == 416 and have:            # nothing left to fetch: the part is the whole file (the sha256 decides)
                part.replace(dest)
                return
            error = e
        except OSError as e:
            error = e
        with log.open("a") as lf:
            lf.write(f"\nGET {url} (attempt {attempt + 1}, from byte {have}): {error}\n")
        time.sleep(min(30, 2 ** attempt))
    raise Failure(f"Could not {what}", detail=url, evidence=str(error)[:300], consequence="Training did not start.",
                  actions=[f"Check the network, then run `{_prog()} train --setup` again: the download continues where it stopped"],
                  log_path=str(log))


@contextlib.contextmanager
def _locked(tool: Tool) -> Iterator[None]:
    """One install at a time (two `train` commands started together share the result)."""
    tool.root.mkdir(parents=True, exist_ok=True)
    with (tool.root / ".lock").open("w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _record(tool: Tool, component: str, seconds: float) -> None:
    m = read_manifest(tool)
    if m.get("commit") != COMMIT:
        m = {"commit": COMMIT, "repo": REPO_URL, "components": {}}
    m.setdefault("components", {})[component] = {"pins": _pins_key(component),
                                                 "installed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                                 "seconds": round(seconds, 1)}
    tmp = tool.manifest_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(m, indent=2) + "\n")
    tmp.replace(tool.manifest_path)


def ensure(components: set[str] | list[str] | tuple[str, ...], ui: Ui) -> Tool:
    """Install whichever of `components` (plus `base`) is missing, one progress line per step; return the tool."""
    want = [c for c in COMPONENTS if c == "base" or c in set(components)]
    tool = Tool(tool_dir())
    if set(want) <= installed(tool):
        return tool
    with _locked(tool):
        have = installed(tool)
        if "base" not in have and read_manifest(tool).get("commit") not in (None, COMMIT):
            # Another pin: start from scratch (the checkout, the environment and every component).
            for p in (tool.src, tool.venv, tool.manifest_path):
                shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)
            have = set()
        inst = _Installer(tool, ui)
        steps = {
            "base": [(f"Fetch tt_rsl_rl {short()}", inst.fetch_source),
                     (f"Create its Python {PYTHON} environment", inst.make_venv),
                     ("Install torch 2.11 (CPU) and rsl_rl", inst.install_base)],
            "tt": [("Install ttnn 0.81.1", inst.install_ttnn),
                   (f"Install the sfpi {SFPI_VERSION} toolchain (sha256 checked)", inst.install_sfpi),
                   ("Build the container image for chip runs (python:3.12-slim + 4 libraries)", inst.build_image)],
            "sim": [("Install MuJoCo, the video encoder and pyzmq", inst.install_sim)],
            "g1": [("Fetch the Unitree G1 model (MuJoCo Menagerie)", inst.fetch_g1)],
        }
        for comp in want:
            if comp in have:
                continue
            if comp == "base" and tool.venv.exists() and "base" not in have:
                shutil.rmtree(tool.venv)   # a half-made environment from an interrupted install
            t0 = time.monotonic()
            for label, fn in steps[comp]:
                with ui.step(label):
                    fn()
            _record(tool, comp, time.monotonic() - t0)
    return tool
