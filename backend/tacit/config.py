"""Paths, ports and model endpoints (from deploy/stack.yaml, overridable by env).

Read-only assets (the built web UI, the recipes, the vision build context) come from the installed
package (`tacit/_web`, `_recipes`, `_vision`), falling back to the repository layout in a source
checkout. Writable state lives under `TACIT_HOME`: the repository root in a checkout (so data stays
in `data/`), `~/.tacit` when installed. `TACIT_DATA` still moves the data directory alone. Nothing
here touches the disk at import: the app calls `ensure_dirs()` when it starts."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

import yaml

from . import __version__

PKG = Path(__file__).resolve().parent


def _checkout_root() -> Path | None:
    """The repository root when running from a source checkout (or an editable install), else None."""
    if os.environ.get("TACIT_ROOT"):
        return Path(os.environ["TACIT_ROOT"]).expanduser()
    repo = PKG.parents[1]
    if PKG.parent.name == "backend" and (repo / "sim" / "tacit_sim").is_dir():
        return repo
    return None


ROOT = _checkout_root()
INSTALLED = ROOT is None
HOME = Path(os.environ.get("TACIT_HOME") or ROOT or Path.home() / ".tacit").expanduser()
DATA = Path(os.environ.get("TACIT_DATA") or HOME / "data").expanduser()
MEDIA = DATA / "media"
SKILLS = DATA / "skills"
SAMPLES = DATA / "samples"
MODELS_DIR = DATA / "models"
DB_PATH = DATA / "tacit.db"
RUN_DIR = HOME / "run"            # app.json, state.json: what `tacit up` started
LOGS_DIR = HOME / "logs"
BUILD_DIR = HOME / "build"        # the local vision group's image context and manifest


def _asset(packaged: str, in_checkout: str) -> Path:
    p = PKG / packaged
    if p.exists() or ROOT is None:
        return p
    return ROOT / in_checkout


WEB_DIST = Path(os.environ["TACIT_WEB_DIST"]) if os.environ.get("TACIT_WEB_DIST") else _asset("_web", "web/dist")
WEB_PUBLIC = ROOT / "web" / "public" if ROOT else WEB_DIST
RECIPES_DIR = _asset("_recipes", "backend/tacit/recipes")
VISION_DIR = _asset("_vision", "models/cohost-vision")
ASSETS_LOCK = _asset("_assets.lock.json", "assets.lock.json")
STACK_FILE = ROOT / "deploy" / "stack.yaml" if ROOT else None   # installed: built-in defaults (recipes in v2)

# The simulator's Franka Panda: vendored in sim/third_party in a checkout, tacit/_menagerie in the wheel.
if (PKG / "_menagerie" / "franka_emika_panda").is_dir():
    os.environ.setdefault("TACIT_SIM_PANDA_DIR", str(PKG / "_menagerie" / "franka_emika_panda"))

VERSION = __version__


def recipe_name() -> str:
    """The recipe `tacit up` last started (`run/state.json`), else the default one."""
    try:
        return json.loads((RUN_DIR / "state.json").read_text()).get("recipe") or "default"
    except (OSError, ValueError):
        return "default"


def ensure_dirs() -> None:
    """Create the writable directories the app uses (called at app start, never at import)."""
    for d in (DATA, MEDIA, SKILLS, SAMPLES, MODELS_DIR, MEDIA / "tts", MEDIA / "skills", MEDIA / "samples", MEDIA / "certs"):
        d.mkdir(parents=True, exist_ok=True)


@dataclass(frozen=True)
class Endpoint:
    name: str        # display name
    key: str         # stable key used in code and env overrides
    role: str        # what it does, for the Box page
    chip: int
    url: str
    health: str
    group: str


def _stack() -> dict:
    if STACK_FILE is None:
        return {}
    try:
        return yaml.safe_load(STACK_FILE.read_text()) or {}
    except FileNotFoundError:
        return {}


def endpoints() -> dict[str, Endpoint]:
    """Every model endpoint the backend talks to, keyed by `Endpoint.key`."""
    st = _stack()
    host = st.get("host", "127.0.0.1")
    g = st.get("groups", {})

    def port(group: str, member: str | None, default: int) -> int:
        grp = g.get(group, {})
        if member:
            return int(grp.get("members", {}).get(member, {}).get("port", default))
        return int(grp.get("port", default))

    vision_group = "tacit-vision" if st.get("vision_layout") == "cohost" else "vision (standalone)"
    rows = [
        ("HaMeR", "hamer", "3D hands", 0, port("vision-cohost", "hamer", 21000), "/health", vision_group),
        ("Gaze-LLE", "gaze", "gaze target", 0, port("vision-cohost", "gaze", 21001), "/health", vision_group),
        ("RF-DETR", "rfdetr", "parts and objects", 0, port("vision-cohost", "rfdetr", 21002), "/health", vision_group),
        ("VGGT-1B", "vggt", "3D rebuild, verification", 0, port("vision-cohost", "vggt", 21003), "/health", vision_group),
        ("Whisper large-v3", "whisper", "speech to text", 1, port("speech", "whisper", 21010), "/health", "cohost-speech"),
        ("S2 Pro", "tts", "text to speech", 1, port("speech", "s2pro", 21011), "/v1/models", "cohost-speech"),
        ("MiniMax Music 3", "music", "lesson music", 1, port("speech", "music3", 21012), "/v1/models", "cohost-speech"),
        ("gpt-oss-20b", "llm", "coach, writer, tutor", 2, port("llm", None, 21020), "/v1/models", "gpt-oss-20b-fast"),
        ("GR00T N1.7", "gr00t", "robot foundation policy", 3, port("gr00t", None, 21030), "/health", "gr00t"),
    ]
    out: dict[str, Endpoint] = {}
    for name, key, role, chip, p, health, group in rows:
        url = os.environ.get(f"TACIT_{key.upper()}_URL", f"http://{host}:{p}")
        out[key] = Endpoint(name, key, role, chip, url, health, group)
    return out


def llm_model_id() -> str:
    return os.environ.get("TACIT_LLM_MODEL", _stack().get("groups", {}).get("llm", {}).get("model_id", "openai/gpt-oss-20b"))


def cohost_status_ports() -> dict[int, int]:
    """chip -> cohost status port, for the device memory numbers on the Box page."""
    g = _stack().get("groups", {})
    out = {}
    if _stack().get("vision_layout") == "cohost":
        out[0] = int(g.get("vision-cohost", {}).get("status_port", 21004))
    out[1] = int(g.get("speech", {}).get("status_port", 21013))
    return out


def backend_bind() -> tuple[str, int]:
    b = _stack().get("backend", {})
    return os.environ.get("TACIT_HOST", b.get("host", "127.0.0.1")), int(os.environ.get("TACIT_PORT", b.get("port", 8710)))
