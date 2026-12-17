# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""DEVSTACK-675: `tt robotics list` reads tt's catalog (robotics pipeline_tag) plus the reference stack's perception
models, marks verified bundles, and agrees with `tt model list` (v3 D5, D18)."""
from __future__ import annotations

import re

import pytest

import qa3

POLICIES_HERE = {"changh95/GR00T-N1.5-3B-p150", "changh95/GR00T-N1.6-3B-p150", "changh95/GR00T-N1.7-3B-p150",
                 "changh95/xvla-base-p150"}
MODEL_KEYS = qa3.MODEL_ROW


@pytest.fixture(scope="module")
def listing() -> dict:
    r = qa3.run(["list", "--json"], timeout=180)
    assert r.code == 0, r.text[-2000:]
    return r.doc


@pytest.fixture(scope="module")
def tt_rows(listing) -> dict[str, list[dict]]:
    dev = listing["catalog"]["device"]
    r = qa3.run(["model", "list", "--include-unverified", "--json", *(["--hw", dev] if dev else [])], base=qa3.TT,
                timeout=180)
    assert r.code == 0, r.text[-2000:]
    by: dict[str, list[dict]] = {}
    for row in r.doc["models"]:
        by.setdefault(row["name"], []).append(row)
    return by


@pytest.mark.row("675.2")
def test_the_list_has_the_policies_and_only_robotics_models(listing, tt_rows, rec):
    rows = listing["models"]
    rec.note("\n".join(f"{m['id']}  {m['role']}  verified={m['verified']}" for m in rows))
    for m in rows:
        assert MODEL_KEYS <= set(m), f"{m['id']}: missing {MODEL_KEYS - set(m)}"
        assert m["role"] in ("policy", "perception")
        assert m["command"] == f"tt robotics serve {m['id']}"
    ids = {m["id"] for m in rows}
    assert POLICIES_HERE <= ids, f"missing {POLICIES_HERE - ids}"
    cat = listing["catalog"]
    assert cat["error"] is None and cat["stale"] is False, cat
    if cat["filter"] != "pipeline_tag":
        pytest.fail(f"tt under test has no pipeline_tag (filter {cat['filter']!r}); v3 D18 wants the strict filter")
    for m in rows:
        tags = {r.get("pipeline_tag") for r in tt_rows.get(m["id"], [])}
        if m["role"] == "policy":
            assert "robotics" in tags, f"{m['id']} is listed as a policy but tt tags it {tags}"
    tagged = {name for name, rs in tt_rows.items() if any(r.get("pipeline_tag") == "robotics" for r in rs)}
    assert tagged <= ids, f"tt tags these robotics but list leaves them out: {tagged - ids}"



@pytest.mark.row("675.3")
def test_verified_and_unverified_look_different(listing, rec):
    r = qa3.run(["list"], rec=rec, timeout=180)
    assert r.code == 0
    by_id = {m["id"]: m for m in listing["models"]}
    seen = 0
    for line in r.out.splitlines():
        first = line.split()[0] if line.split() else ""
        if first in by_id:
            seen += 1
            m = by_id[first]
            # a bundle that never becomes ready on this kind of box says so in VERIFIED (tacit#6)
            want = "! never ready" if m.get("known_issue") else "✓ verified" if m["verified"] else "unverified"
            assert line.rstrip().endswith(want), f"{first}: {line!r} should end with {want!r}"
    assert seen == len(by_id), f"the table shows {seen} of {len(by_id)} rows"
    if any(m.get("known_issue") for m in listing["models"]):   # and under the table, a policy to serve instead
        said = re.search(r"! never ready: .*? A policy that does: tt robotics serve (\S+)", " ".join(r.text.split()))
        assert said, f"no line under the table names a policy to serve instead:\n{r.text}"
        instead = by_id.get(said.group(1))
        assert instead and not instead.get("known_issue"), f"it names {said.group(1)}: {instead}"
    assert any(not m["verified"] for m in listing["models"]), "no unverified row to tell apart today"


@pytest.mark.row("675.4")
def test_list_and_tt_model_list_agree(listing, tt_rows, rec):
    diffs = []
    for m in listing["models"]:
        rows = tt_rows.get(m["id"])
        if not rows:
            diffs.append(f"{m['id']}: not in tt model list")
            continue
        tt_v = any(r.get("verified") for r in rows)
        tt_c = any(r.get("cached") for r in rows)
        tt_h = sorted({h for r in rows for h in (r.get("hardware") or [])})
        if (tt_v, tt_c) != (m["verified"], m["cached"]) or sorted(m["hardware"]) != tt_h:
            diffs.append(f"{m['id']}: list {(m['verified'], m['cached'], m['hardware'])} vs tt {(tt_v, tt_c, tt_h)}")
    rec.note(f"compared {len(listing['models'])} models; different: {diffs or 'none'}")
    assert not diffs


@pytest.mark.row("675.UI")
def test_the_api_lists_the_same_rows(listing, api, rec):
    r = api.get("/api/robotics/models")
    assert r.status_code == 200, r.text[:500]
    doc = r.json()
    rec.note(f"GET /api/robotics/models -> {len(doc['models'])} rows")
    assert [(m["id"], m["verified"], m["role"]) for m in doc["models"]] == \
        [(m["id"], m["verified"], m["role"]) for m in listing["models"]]
    assert doc["catalog"]["command"].startswith("tt model list")
