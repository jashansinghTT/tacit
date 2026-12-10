# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Paths, ports and model endpoints (from the active recipe, overridable by env).

Read-only assets (the built web UI, the recipes, the vision build context) come from the installed
package (`tt_robotics/_web`, `_recipes`, `_vision`), falling back to the repository layout in a source
checkout. Writable state lives under `TT_ROBOTICS_HOME`: the repository root in a checkout (so data stays
in `data/`), `~/.tt-robotics` when installed. `TT_ROBOTICS_DATA` still moves the data directory alone. Nothing
here touches the disk at import: the app calls `ensure_dirs()` when it starts."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path


from . import __version__, _legacy

PKG = Path(__file__).resolve().parent


def _checkout_root() -> Path | None:
    """The repository root when running from a source checkout (or an editable install), else None."""
    if os.environ.get("TT_ROBOTICS_ROOT"):
        return Path(os.environ["TT_ROBOTICS_ROOT"]).expanduser()
    repo = PKG.parents[1]
    if PKG.parent.name == "backend" and (repo / "sim" / "tt_robotics_sim").is_dir():
        return repo
    return None


ROOT = _checkout_root()
INSTALLED = ROOT is None
HOME = Path(os.environ.get("TT_ROBOTICS_HOME") or ROOT or _legacy.default_home()).expanduser()
DATA = Path(os.environ.get("TT_ROBOTICS_DATA") or HOME / "data").expanduser()
MEDIA = DATA / "media"
SKILLS = DATA / "skills"
SAMPLES = DATA / "samples"
MODELS_DIR = DATA / "models"
DB_PATH = DATA / _legacy.db_name(DATA)
RUN_DIR = HOME / "run"            # app.json, state.json: what `tt-robotics up` started
LOGS_DIR = HOME / "logs"
BUILD_DIR = HOME / "build"        # the local vision group's image context and manifest


def _asset(packaged: str, in_checkout: str) -> Path:
    p = PKG / packaged
    if p.exists() or ROOT is None:
        return p
    return ROOT / in_checkout


WEB_DIST = Path(os.environ["TT_ROBOTICS_WEB_DIST"]) if os.environ.get("TT_ROBOTICS_WEB_DIST") else _asset("_web", "web/dist")
WEB_PUBLIC = ROOT / "web" / "public" if ROOT else WEB_DIST
RECIPES_DIR = _asset("_recipes", "backend/tt_robotics/recipes")
STACKS_DIR = _asset("_stacks", "stacks")   # tt-model deployment files: the reference stack and examples
VISION_DIR = _asset("_vision", "models/cohost-vision")
ASSETS_LOCK = _asset("_assets.lock.json", "assets.lock.json")

# The simulator's Franka Panda: vendored in sim/third_party in a checkout, tt_robotics/_menagerie in the wheel.
if (PKG / "_menagerie" / "franka_emika_panda").is_dir():
    os.environ.setdefault("TT_ROBOTICS_SIM_PANDA_DIR", str(PKG / "_menagerie" / "franka_emika_panda"))

VERSION = __version__


def recipe_name() -> str:
    """The recipe `tt-robotics up` last started (`run/state.json`), else the default one."""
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


_recipe_cache: dict = {"key": None, "data": None}


def active_recipe() -> dict | None:
    """The recipe `tt-robotics up` runs (`run/state.json`), else the default one; re-read only when a file changes.
    Model URLs, chips and ports come from it, so a recipe with another layout needs no code change."""
    state = RUN_DIR / "state.json"
    try:
        skey = state.stat().st_mtime_ns
    except OSError:
        skey = None
    path = RECIPES_DIR / "default.toml"
    if skey is not None:
        try:
            p = json.loads(state.read_text()).get("recipe_path")
            if p and Path(p).is_file():
                path = Path(p)
        except (OSError, ValueError):
            pass
    try:
        key = (skey, str(path), path.stat().st_mtime_ns)
    except OSError:
        key = (skey, str(path), None)
    if _recipe_cache["key"] != key:
        from . import recipes
        try:
            data = recipes.load(str(path))
        except (OSError, ValueError, KeyError):
            data = None
        _recipe_cache.update(key=key, data=data)
    return _recipe_cache["data"]


# Without a readable recipe: the default layout (the same as recipes/default.toml).
_FALLBACK = [
    ("HaMeR", "hamer", "3D hands", 0, 21000, "/health", "tt-robotics-vision"),
    ("Gaze-LLE", "gaze", "gaze target", 0, 21001, "/health", "tt-robotics-vision"),
    ("RF-DETR", "rfdetr", "parts and objects", 0, 21002, "/health", "tt-robotics-vision"),
    ("VGGT-1B", "vggt", "3D rebuild, verification", 0, 21003, "/health", "tt-robotics-vision"),
    ("Whisper large-v3", "whisper", "speech to text", 1, 21010, "/health", "cohost-speech"),
    ("S2 Pro", "tts", "text to speech", 1, 21011, "/v1/models", "cohost-speech"),
    ("MiniMax Music 3", "music", "lesson music", 1, 21012, "/v1/models", "cohost-speech"),
    ("gpt-oss-20b", "llm", "coach, writer, tutor", 2, 21020, "/v1/models", "gpt-oss-20b-fast"),
    ("GR00T N1.7", "gr00t", "robot foundation policy", 3, 21030, "/health", "gr00t"),
]


def endpoints() -> dict[str, Endpoint]:
    """Every model endpoint the backend talks to, keyed by `Endpoint.key`, from the active recipe;
    `TT_ROBOTICS_<KEY>_URL` overrides one."""
    r = active_recipe()
    host = (r or {}).get("host", "127.0.0.1")
    rows = [(m.get("model", m["name"]), m.get("key", m["name"]), m.get("role", ""), g["chip_list"][0], m["port"], m["health"],
             g.get("label", g["name"])) for g in (r or {}).get("groups", []) for m in g["members"]] or _FALLBACK
    out: dict[str, Endpoint] = {}
    for name, key, role, chip, p, health, group in rows:
        url = os.environ.get(f"TT_ROBOTICS_{key.upper()}_URL", f"http://{host}:{p}")
        out[key] = Endpoint(name, key, role, chip, url, health, group)
    return out


def model_label(key: str) -> str:
    """`HaMeR@0`: a model and the chip the active recipe puts it on, for stage and job labels."""
    ep = endpoints()[key]
    return f"{ep.name}@{ep.chip}"


def llm_model_id() -> str:
    r = active_recipe() or {}
    mid = next((m.get("model_id") for g in r.get("groups", []) for m in g["members"] if m.get("key") == "llm" and m.get("model_id")), None)
    return os.environ.get("TT_ROBOTICS_LLM_MODEL", mid or "openai/gpt-oss-20b")


def cohost_status_ports() -> dict[int, int]:
    """chip -> co-host status port, for the device memory numbers on the Box page."""
    r = active_recipe()
    if r is None:
        return {0: 21004, 1: 21013}
    return {g["chip_list"][0]: int(g["status_port"]) for g in r.get("groups", []) if g.get("status_port")}


def backend_bind() -> tuple[str, int]:
    r = active_recipe() or {}
    return os.environ.get("TT_ROBOTICS_HOST", r.get("host", "127.0.0.1")), int(os.environ.get("TT_ROBOTICS_PORT", r.get("app_port", 8710)))
