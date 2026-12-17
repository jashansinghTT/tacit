# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""What `demo up` downloads and writes before it serves, and whether the disk holds it.

A first `demo up` on a QuietBox 2 downloads about 85 GB (images and Hugging Face weights), and its models write about
60 GB more on their first start, when they convert their weights for the chip into tt-model's cache. Said nowhere, that
filled a 50 GB disk in four minutes (tt-cli#163, finding 1). So before it pulls, builds or serves anything, `demo up`
works out what each group it is about to serve still needs:

- its docker image: a bundle tt-model has not pulled, or the vision co-host's member images docker does not have;
- the Hugging Face weights its servers read (`weights`), less what the Hugging Face cache already holds of them;
- what its first start writes into tt-model's cache for that model (`cache_gb`), less what is there already.

The sizes are the recipe's (`[groups.disk]`, measured on a QuietBox 2); what is here already comes from tt-model, docker
and the disk (`board.Box`). Each part is counted on the filesystem it lands on: docker's, the Hugging Face cache's and
tt-model's cache's.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

GB = 1_000_000_000
ASK_FROM = GB // 2      # below this a run writes too little to ask about


def gb(n: float) -> str:
    """`156 GB`, `8.2 GB`, `0.4 GB`."""
    v = n / GB
    return f"{v:.0f} GB" if v >= 10 else f"{v:.1f} GB"


@dataclass
class Need:
    """What one group still needs before it serves (bytes)."""
    group: str
    what: str                       # the bundle, or the vision co-host's member images
    image: int = 0
    weights: int = 0
    cache: int = 0
    pull: str | None = None         # the command that downloads it by hand; None when nothing is to download
    bundle: str | None = None       # a bundle tt-model has not pulled: `demo up` pulls it (with its weights)
    sized: bool = True              # the recipe states its sizes

    @property
    def download(self) -> int:
        return self.image + self.weights

    @property
    def total(self) -> int:
        return self.download + self.cache

    def line(self) -> str:
        if not self.sized:
            return f"{self.group:<7} {self.what}: size not known" + (" (to pull)" if self.bundle else "")
        if not self.total:
            return f"{self.group:<7} {self.what}: already here"
        parts = [f"{gb(self.download)} to download" if self.download else "downloaded already"]
        if self.cache:
            parts.append(f"{gb(self.cache)} written on its first start")
        return f"{self.group:<7} {self.what}: {', '.join(parts)}"


@dataclass
class Place:
    """A filesystem the run writes to: how much it has free and how much this run needs there."""
    mount: str
    free: int
    need: int = 0
    holds: list[str] = field(default_factory=list)   # "images", "weights", "converted weights"

    @property
    def short(self) -> int:
        return max(0, self.need - self.free)


@dataclass
class Plan:
    needs: list[Need]
    places: list[Place]

    @property
    def download(self) -> int:
        return sum(n.download for n in self.needs)

    @property
    def cache(self) -> int:
        return sum(n.cache for n in self.needs)

    @property
    def total(self) -> int:
        return self.download + self.cache

    @property
    def to_pull(self) -> list[Need]:
        return [n for n in self.needs if n.bundle]

    @property
    def short(self) -> list[Place]:
        return [p for p in self.places if p.short]

    def pull_commands(self) -> list[str]:
        """The commands that download what is missing by hand, one per bundle (or the vision build)."""
        return [n.pull for n in self.needs if n.pull]

    def worth_asking(self) -> bool:
        return self.total >= ASK_FROM or any(n.bundle or (n.pull and not n.sized) for n in self.needs)

    def headline(self) -> str:
        if self.download and self.cache:
            return (f"This run downloads about {gb(self.download)}, and its models write about {gb(self.cache)} more on "
                    "their first start:")
        if self.download:
            return f"This run downloads about {gb(self.download)}:"
        if self.cache:
            return f"Its models write about {gb(self.cache)} on their first start (weights converted for the chip):"
        return "This run downloads:"

    def place_lines(self) -> list[str]:
        return [f"{p.mount} has {gb(p.free)} free and this needs about {gb(p.need)} there ({', '.join(p.holds)})"
                for p in self.places if p.need]

    def question(self, names: list[str]) -> str:
        what = ", ".join(names)
        if self.download:
            return f"Download about {gb(self.download)} and serve {what}?"
        return f"Serve {what} (about {gb(self.cache)} written on the first start)?"

    def to_dict(self) -> dict:
        return {"download_bytes": self.download, "first_start_bytes": self.cache,
                "groups": [{"group": n.group, "what": n.what, "image_bytes": n.image, "weights_bytes": n.weights,
                            "first_start_bytes": n.cache, "pull": n.pull, "sized": n.sized} for n in self.needs],
                "disks": [{"mount": p.mount, "free_bytes": p.free, "need_bytes": p.need, "holds": p.holds}
                          for p in self.places if p.need]}


def _hf_repo_dir(hub_cache: Path, repo: str) -> Path:
    return hub_cache / f"models--{repo.replace('/', '--')}"


def plan(groups: list[dict], box, tt_model: str, *, vision_build: str = "tt robotics demo vision build") -> Plan:
    """What `groups` (the recipe groups this run serves) still need, and the free space where it lands."""
    hub = [g for g in groups if g.get("source") != "local"]
    state = box.tt_model_state(tt_model, [g["bundle"] for g in hub]) or {}
    pulled = state.get("pulled") or {}
    cache_dir = Path(state.get("cache_dir") or Path.home() / ".cache" / "tt-model")
    hub_cache = Path(state.get("hub_cache") or Path.home() / ".cache" / "huggingface" / "hub")
    needs: list[Need] = []
    for g in groups:
        d = g.get("disk") or {}
        sized = bool(d)
        if g.get("source") == "local":
            images = (g.get("build") or {}).get("images") or []
            missing = [i for i in images if not box.has_image(i["image"])]
            image = int(d.get("image_gb", 0) * GB * len(missing) / len(images)) if images else 0
            n = Need(g["name"], f"{len(images)} member images" if missing == images
                     else f"{len(missing)} of {len(images)} member images" if missing else "the vision co-host",
                     image=image, pull=vision_build if missing else None, sized=sized)
        else:
            have = pulled.get(g["bundle"]) is True
            n = Need(g["name"], g["bundle"], image=0 if have else int(d.get("image_gb", 0) * GB),
                     pull=None if have else f"tt model pull {g['bundle']}", bundle=None if have else g["bundle"],
                     sized=sized)
        if sized:
            on_disk = sum(box.dir_bytes(str(_hf_repo_dir(hub_cache, r))) for r in d.get("weights") or [])
            n.weights = max(0, int(d.get("weights_gb", 0) * GB) - on_disk)
            n.cache = max(0, int(d.get("cache_gb", 0) * GB) - box.dir_bytes(str(cache_dir / g["manifest_name"])))
        needs.append(n)
    places: dict[str, Place] = {}
    for path, kind, need in ((box.docker_root(), "images", sum(n.image for n in needs)),
                             (str(hub_cache), "weights", sum(n.weights for n in needs)),
                             (str(cache_dir), "converted weights", sum(n.cache for n in needs))):
        mount, free = box.disk(path)
        p = places.setdefault(mount, Place(mount, free))
        p.need += need
        if need:
            p.holds.append(kind)
    return Plan(needs, list(places.values()))
