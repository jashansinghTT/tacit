# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt robotics list`: the robotics models tt can serve on this box (v3 D5, CONTRACT 2).

Every row comes from tt's own catalog (`tt model list --include-unverified --json`), so `tt robotics list` and
`tt model list` cannot disagree. Robot policies are the rows whose Hub `pipeline_tag` is `robotics` (v3 D18); only
when tt reports no `pipeline_tag` at all (an older tt) are they the rows whose id is one of KNOWN_POLICIES, and the
listing says so. The perception models the reference stack uses (HaMeR,
Gaze-LLE, RF-DETR, VGGT, Whisper) come from this repository's recipe and are marked `role: perception`. tt lists
an installed bundle once per source (Hub and local); here it is one row (cached if either copy is).

tt detects the device by running tt-smi, which can hang for minutes while the chips are busy (it sat in
uninterruptible sleep here on 2026-12-10), so `device_config` reads the boards from sysfs and passes `--hw`, which
filters exactly as detection would (v3 D17). The listing is kept for CACHE_TTL_S under `$TT_ROBOTICS_HOME/run/cache`
(`run/` is ignored in a checkout, where the home is the repository); when tt fails or times out, an older copy is
used and marked stale. A kept copy is read again sooner when what it says may have changed (tacit#7: a bundle that
had just been served showed CACHED no until the copy expired): when tt-model's install index changed after it was
read (any `tt model pull`, or a serve that pulled), and after a `serve` here (`invalidate`).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from .. import commands, config, recipes
from . import tools

CACHE_TTL_S = 600.0
TT_TIMEOUT_S = 180.0
ROLE_FETCH_S = 20.0   # status reads tt's catalog itself only when no copy exists, and not for longer than this
SYSFS = Path("/sys/class/tenstorrent")
#: The robotics bundles tt's catalog had on 2026-12-10, used only with a tt that reports no pipeline_tag.
KNOWN_POLICIES = ("changh95/GR00T-N1.5-3B-p150", "changh95/GR00T-N1.6-3B-p150", "changh95/GR00T-N1.7-3B-p150",
                  "changh95/RLDX-1-PT-IMG-p150", "changh95/RLDX-1-PT-p150", "changh95/xvla-base-p150")
#: The robot policy that hints and examples name: verified, and it serves end to end on a QuietBox 2 (from nothing in
#: about 2 minutes, then spec, check and bench; tacit#6).
EXAMPLE_POLICY = "changh95/xvla-base-p150"
#: Bundles that never become ready on a device config, with what happens, by config: `list` marks them "never ready"
#: there, `serve` says so before it starts one, and no hint or example names them there (tacit#6). The GR00T bundles
#: on QuietBox 2s, 2026-12-10 and again 2026-12-16: image and weights come down, then the server stops logging while
#: one CPU thread spins, for as long as anyone waited (12 minutes).
KNOWN_ISSUES = {"p300x2": {m: "stalls while loading and never reports ready" for m in (
    "changh95/GR00T-N1.5-3B-p150", "changh95/GR00T-N1.6-3B-p150", "changh95/GR00T-N1.7-3B-p150")}}
#: Whether `spec`, `check` and `bench` can talk to each robot policy tt's catalog verifies, from its server at the
#: revision tests/fixtures/policy/<bundle>/source.json names (RLDX-1: its server code and Nate's QB2 test of tt-cli#163,
#: 2026-12-17): "yes" it follows the policy-server contract, "adapter" it is read through `policy/adapter.py`
#: (contract: reduced), "no" it does not (spec may read it; check and bench refuse it in one card). Data about bundles,
#: not code per model: `list` shows it so a user picks a policy the commands can test. Any other policy: "unknown".
CONTRACT = {"changh95/GR00T-N1.5-3B-p150": "yes", "changh95/GR00T-N1.6-3B-p150": "yes",
            "changh95/GR00T-N1.7-3B-p150": "yes", "changh95/xvla-base-p150": "adapter",
            "changh95/RLDX-1-PT-p150": "no", "changh95/RLDX-1-PT-IMG-p150": "no"}
#: Recipe member roles that make a model a perception model.
PERCEPTION_ROLES = frozenset({"hands", "gaze", "objects", "geometry", "stt"})
# tt's device configs by (board family, number of boards), as tt maps a tt-smi snapshot (inference_server.py).
_BOARDS = {("e150", 1): "e150", ("n150", 1): "n150", ("n150", 4): "n150x4", ("n300", 1): "n300", ("n300", 4): "t3k",
           ("p100", 1): "p100", ("p150", 1): "p150", ("p150", 4): "p150x4", ("p150", 8): "p150x8", ("p300", 1): "p300",
           ("p300", 2): "p300x2"}
_HW_SUFFIX = re.compile(r"-(?:[pne]\d{3}c?|blackhole|wormhole)(?:x\d+)?$", re.IGNORECASE)


class CatalogError(RuntimeError):
    """tt's catalog could not be read and no earlier copy exists."""

    def __init__(self, message: str, argv: list[str], evidence: str = ""):
        super().__init__(message)
        self.argv, self.evidence = argv, evidence


@dataclass
class ModelRow:
    id: str                      # what `tt serve` takes
    name: str
    role: str                    # policy | perception
    hardware: list[str]
    runs_here: bool | None       # None: this box's device is not known
    cached: bool                 # its weights (or its installed bundle) are on this box
    verified: bool               # tt's catalog says Tenstorrent verified it
    source: str                  # tt's source: HuggingFace, local, tt-inference-server, or "recipe"
    size_gb: float | None
    command: str                 # how to serve it
    known_issue: str | None = None   # why it does not serve on this box today (KNOWN_ISSUES), else None
    contract: str | None = None  # a policy: yes | adapter | no | unknown (CONTRACT); None for a perception model

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Listing:
    models: list[ModelRow]
    device: str | None           # the device config the rows are for (None with --all)
    argv: list[str]              # the tt command the rows came from
    fetched_at: float
    stale: bool = False          # tt failed now; these rows are from fetched_at
    error: str | None = None
    by_id: bool = False          # tt reports no pipeline_tag: policies were matched by KNOWN_POLICIES

    def to_dict(self) -> dict:
        return {"models": [m.to_dict() for m in self.models],
                "catalog": {"device": self.device, "command": " ".join(["tt", *self.argv[1:]]), "fetched_at": self.fetched_at,
                            "age_s": round(max(0.0, time.time() - self.fetched_at), 1), "stale": self.stale,
                            "error": self.error, "filter": "known ids" if self.by_id else "pipeline_tag"}}


# ------------------------------------------------------------------------------------------- device
def device_config(root: Path | None = None) -> str | None:
    """This box's device config (`p300x2` for two p300c boards), from sysfs; `TT_ROBOTICS_HW` overrides it.
    None when there are no boards, mixed families, or a count tt does not name."""
    if os.environ.get("TT_ROBOTICS_HW"):
        return os.environ["TT_ROBOTICS_HW"].strip().lower()
    families, boards = set(), set()
    for d in sorted((root or SYSFS).glob("tenstorrent!*")):
        try:
            card = (d / "tt_card_type").read_text().strip().lower()
            serial = (d / "tt_serial").read_text().strip()
        except OSError:
            return None
        m = re.match(r"^([a-z]+\d+)", card)
        if m is None:
            return None
        families.add(m.group(1))
        boards.add(serial or d.name)
    if len(families) != 1:
        return None
    return _BOARDS.get((families.pop(), len(boards)))


def known_issue(model_id: str, device: str | None = None) -> str | None:
    """Why a bundle does not serve on this box's device config (KNOWN_ISSUES), or None."""
    return KNOWN_ISSUES.get(device if device is not None else device_config() or "", {}).get(model_id)


def example_policy(device: str | None = None) -> str:
    """The robot policy to name in a hint on this box: EXAMPLE_POLICY, else the first known one with no known issue
    here."""
    return next((m for m in (EXAMPLE_POLICY, *KNOWN_POLICIES) if known_issue(m, device) is None), EXAMPLE_POLICY)


# -------------------------------------------------------------------------------------------- tt
def _cache_dir() -> Path:
    return config.RUN_DIR / "cache"


def _cache_file(argv: list[str]) -> Path:
    key = re.sub(r"[^a-z0-9]+", "-", " ".join(argv[3:]).lower()).strip("-") or "default"
    return _cache_dir() / f"tt-model-list-{key}.json"


def tt_model_index() -> Path:
    """tt-model's install index, which every `tt model pull` and every serve that pulls a bundle writes:
    `$XDG_CACHE_HOME/tt-model/installed.json`, or the pre-rename `tt-kernel` directory's when only that one exists
    (tt-model's own `compat.data_dir`, which tt reads too)."""
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    current, legacy = base / "tt-model", base / "tt-kernel"
    return (legacy if not current.exists() and legacy.exists() else current) / "installed.json"


def _fresh(kept: dict) -> bool:
    """A kept copy is used while it is young, nothing marked it to be read again, and tt-model installed or removed
    nothing since tt was asked for it (what tt says is CACHED comes from that index and the weights cache)."""
    if kept.get("dirty") or time.time() - kept["fetched_at"] >= CACHE_TTL_S:
        return False
    try:
        changed = tt_model_index().stat().st_mtime
    except OSError:
        return True
    return changed < kept.get("asked_at", kept["fetched_at"])


def invalidate() -> None:
    """Have the next `list` read tt's catalog again (after a serve, which may have downloaded a bundle and its
    weights). The copies stay on disk for `roles`, which reads them at any age."""
    for f in _cache_dir().glob("tt-model-list-*.json"):
        try:
            kept = json.loads(f.read_text())
            if not isinstance(kept, dict) or kept.get("dirty"):
                continue
            tmp = f.with_suffix(".part")
            tmp.write_text(json.dumps({**kept, "dirty": True}))
            tmp.replace(f)
        except (OSError, ValueError):
            continue


def tt_models(all_: bool = False, refresh: bool = False, timeout: float = TT_TIMEOUT_S) -> tuple[dict, list[str], float, str | None]:
    """tt's catalog rows for this box (or every device): `(payload, argv, fetched_at, error)`. `error` is set when tt
    failed and an older copy was used. Raises CatalogError when tt failed and there is no copy."""
    device = None if all_ else device_config()
    argv = [tools.tt(), "model", "list", "--include-unverified", "--json"] + (["--all"] if all_ else ["--hw", device] if device else [])
    path = _cache_file(argv)
    try:
        kept = json.loads(path.read_text())
    except (OSError, ValueError):
        kept = None
    if kept and not refresh and _fresh(kept):
        return kept["payload"], argv, kept["fetched_at"], None
    asked = time.time()
    try:
        out = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL, check=False)
        if out.returncode != 0:
            tail = [ln for ln in out.stderr.splitlines() if ln.strip()]
            raise CatalogError(f"tt model list exited {out.returncode}", argv, tail[-1][:300] if tail else "")
        payload = json.loads(out.stdout)
        if not isinstance(payload, dict) or not isinstance(payload.get("models"), list):
            raise CatalogError("tt model list printed no model list", argv, out.stdout[:200])
    except (OSError, subprocess.TimeoutExpired, ValueError, CatalogError) as e:
        err = e if isinstance(e, CatalogError) else CatalogError(
            f"tt model list did not answer in {timeout:.0f} s" if isinstance(e, subprocess.TimeoutExpired)
            else f"tt model list failed: {e}", argv)
        if kept:
            return kept["payload"], argv, kept["fetched_at"], f"{err}" + (f": {err.evidence}" if err.evidence else "")
        raise err from None
    now = time.time()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    tmp.write_text(json.dumps({"fetched_at": now, "asked_at": asked, "argv": argv, "payload": payload}))
    tmp.replace(path)
    return payload, argv, now, None


# -------------------------------------------------------------------------------------------- rows
def display_name(model_id: str) -> str:
    """`changh95/GR00T-N1.6-3B-p150` -> `GR00T N1.6 3B`."""
    return _HW_SUFFIX.sub("", model_id.rsplit("/", 1)[-1]).replace("-", " ").replace("_", " ")


def perception_models(recipe: dict | None = None) -> list[tuple[str, str]]:
    """(bundle id, name) of every perception model in the recipe: a local co-host's pinned member bundles one by
    one (each serves alone with `tt serve`), a Hub co-host as its bundle (named by its perception members)."""
    r = recipe or recipes.load("default")
    out: list[tuple[str, str]] = []
    for g in r.get("groups", []):
        members = [m for m in g["members"] if set(m.get("roles", [])) & PERCEPTION_ROLES]
        if not members:
            continue
        if g.get("source") == "local":
            images = {i["name"]: i["bundle"] for i in (g.get("build") or {}).get("images", [])}
            out += [(images[m["name"]], m["model"]) for m in members if m["name"] in images]
        else:
            names = ", ".join(m["model"] for m in members)
            out.append((g["bundle"], f"{names} ({g.get('title', g['name'])})" if len(g["members"]) > len(members) else names))
    return out


def _merge(rows: list[dict]) -> dict:
    """tt's rows for one id (one per source) as one: the Hub row's fields, cached and verified if any copy is."""
    first = next((r for r in rows if r.get("source") != "local"), rows[0])
    size = next((r.get("cache_size_bytes") or r.get("weights_bytes") for r in rows if r.get("cache_size_bytes") or r.get("weights_bytes")), None)
    return {**first, "cached": any(r.get("cached") for r in rows), "verified": any(r.get("verified") for r in rows), "_size": size}


def _row(r: dict, role: str, name: str, runs_here: bool | None, here: str | None = None) -> ModelRow:
    return ModelRow(id=r["name"], name=name, role=role, hardware=list(r.get("hardware") or []), runs_here=runs_here,
                    cached=bool(r.get("cached")), verified=bool(r.get("verified")), source=str(r.get("source") or ""),
                    size_gb=round(r["_size"] / 1e9, 1) if r.get("_size") else None,
                    command=commands.render_robotics("serve", r["name"])["command"],
                    known_issue=known_issue(r["name"], here or ""),
                    contract=CONTRACT.get(r["name"], "unknown") if role == "policy" else None)


def _by_id(models: list) -> dict[str, list[dict]]:
    by_id: dict[str, list[dict]] = {}
    for r in models:
        if isinstance(r, dict) and r.get("name"):
            by_id.setdefault(r["name"], []).append(r)
    return by_id


def _policy_ids(by_id: dict[str, list[dict]]) -> tuple[list[str], bool]:
    """The robot policies among tt's rows (v3 D18), and whether tt reported pipeline_tag at all."""
    tagged = any("pipeline_tag" in r for g in by_id.values() for r in g)
    return [i for i, group in by_id.items()
            if (any(r.get("pipeline_tag") == "robotics" for r in group) if tagged else i in KNOWN_POLICIES)], tagged


def ids(model_id: str | None = None) -> set[str] | None:
    """Every id tt's catalog lists for this box, any role (what `tt serve` finds in a catalog). Read from the copies
    `list` keeps, at any age (the ids rarely change); when `model_id` is not among them, tt is asked once now (at most
    ROLE_FETCH_S). None when there is no copy and tt cannot be read."""
    out: set[str] = set()
    for f in sorted(_cache_dir().glob("tt-model-list-*.json")):
        try:
            out |= set(_by_id(json.loads(f.read_text())["payload"]["models"]))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    if model_id is not None and model_id.lower() in {i.lower() for i in out}:
        return out
    try:
        out |= set(_by_id(tt_models(timeout=ROLE_FETCH_S)[0]["models"]))
    except CatalogError:
        return out or None
    return out


def verified_ids() -> set[str] | None:
    """The ids (lowercased) tt's catalog marks verified, from a copy no older than `list` would use; None when tt cannot
    be read, and then nothing counts as verified (tt fails closed the same way)."""
    try:
        payload = tt_models(timeout=ROLE_FETCH_S)[0]
    except CatalogError:
        return None
    return {i.lower() for i, group in _by_id(payload.get("models") or []).items() if any(r.get("verified") for r in group)}


def roles(fetch: bool = True) -> dict[str, str]:
    """`{model id: "policy" | "perception"}`, the same whatever copy of the catalog is on disk: perception models from
    the recipe (always here); robot policies from tt's catalog, the copy `list` keeps at any age, read once now (at
    most ROLE_FETCH_S) when there is none, else the ids known without one (KNOWN_POLICIES)."""
    out: dict[str, str] = {}
    copies = sorted(_cache_dir().glob("tt-model-list-*.json"))
    policies: set[str] = set()
    for f in copies:
        try:
            policies |= set(_policy_ids(_by_id(json.loads(f.read_text())["payload"]["models"]))[0])
        except (OSError, ValueError, KeyError, TypeError):
            continue
    if not copies and fetch:
        try:
            policies = set(_policy_ids(_by_id(tt_models(timeout=ROLE_FETCH_S)[0]["models"]))[0])
        except CatalogError:
            policies = set()
    out.update({i: "policy" for i in (policies or set(KNOWN_POLICIES))})
    try:
        out.update({i: "perception" for i, _ in perception_models()})
    except (OSError, KeyError, ValueError):
        pass
    return out


def list_models(all: bool = False, cached: bool = False, refresh: bool = False) -> Listing:   # `all`: CONTRACT 2's name
    """The robotics rows of tt's catalog: policies first, then perception. `all`: every device (as `tt model list
    --all`), with `runs_here` from this box's listing; `cached`: only models whose weights are here."""
    payload, argv, fetched_at, error = tt_models(all_=all, refresh=refresh)
    by_id = _by_id(payload["models"])
    here: set[str] | None = None
    if all:
        try:
            here = {r["name"] for r in tt_models(all_=False)[0]["models"] if isinstance(r, dict)}
        except CatalogError:
            here = None
    runs = (lambda i: True) if not all else (lambda i: (i in here) if here is not None else None)
    box = device_config()   # what does not serve on this box is marked, with --all too
    policies, tagged = _policy_ids(by_id)
    rows = [_row(_merge(by_id[i]), "policy", display_name(i), runs(i), box) for i in policies]
    rows.sort(key=lambda m: m.id.lower())
    try:
        perception = perception_models()
    except (OSError, KeyError, ValueError):
        perception = []
    for model_id, name in perception:
        group = by_id.get(model_id)
        if group:
            rows.append(_row(_merge(group), "perception", name, runs(model_id), box))
    if cached:
        rows = [m for m in rows if m.cached]
    return Listing(models=rows, device=payload.get("device"), argv=argv, fetched_at=fetched_at, stale=error is not None,
                   error=error, by_id=not tagged)
