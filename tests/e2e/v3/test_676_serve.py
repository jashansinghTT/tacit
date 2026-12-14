# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""DEVSTACK-676: `tt robotics serve MODEL` is `tt serve` with the same flags (v3 D6): an unverified bundle asks first,
`--dry-run` runs nothing. Every check here is refused or planned before anything starts, and uses a bundle whose
weights are not on this box with --offline, so even a regression could not start it."""
from __future__ import annotations

import shlex

import pytest

import qa3


@pytest.fixture(scope="module")
def unverified() -> str:
    """An unverified robotics bundle that is not cached here (so --offline cannot start it)."""
    r = qa3.run(["list", "--json"], timeout=180)
    assert r.code == 0
    rows = [m for m in r.doc["models"] if not m["verified"] and not m["cached"] and m["runs_here"]]
    if not rows:
        pytest.skip("no unverified, uncached bundle in `list` to try the confirmation on")
    return rows[0]["id"]


def _preflight_first(args: list[str], rec) -> None:
    """With no free chip the serve preflight refuses before tt plans or asks (v3 D39): check that, then skip the rest."""
    s = qa3.run(["status", "--json"], timeout=120).doc
    if s["free_chips"]:
        return
    before = qa3.docker_names()
    r = qa3.run(args, rec=rec)
    assert r.code == 1 and "Nothing was started" in r.text, r.text[-1500:]
    assert qa3.docker_names() == before
    pytest.skip("no free chip: the preflight refuses before tt plans or asks (D39); checked when a chip is free")


@pytest.mark.row("676.4")
def test_dry_run_shows_tt_s_plan_and_starts_nothing(unverified, rec):
    _preflight_first(["serve", unverified, "--dry-run", "--offline", "--yes"], rec)
    before = qa3.docker_names()
    r = qa3.run(["serve", unverified, "--dry-run", "--offline", "--yes"], rec=rec)
    assert r.code == 0, r.text[-1500:]
    assert f"tt serve {unverified}" in r.text and "--dry-run" in r.text
    assert "dry run" in r.text
    assert qa3.docker_names() == before


@pytest.mark.row("676.3")
def test_unverified_without_a_terminal_is_refused_with_exit_2(unverified, rec):
    _preflight_first(["serve", unverified, "--offline"], rec)
    before = qa3.docker_names()
    r = qa3.run(["serve", unverified, "--offline"], rec=rec)
    assert r.code == 2, r.text[-1500:]
    assert "not a verified" in r.text and "--yes" in r.text
    r = qa3.run(["serve", unverified, "--offline", "--json"], rec=rec)
    assert r.code == 2
    doc = r.doc
    assert doc["ok"] is False and "confirmation" in doc["error"]["cause"]
    assert qa3.docker_names() == before


@pytest.mark.row("676.3")
def test_answering_no_in_a_terminal_serves_nothing(unverified, rec):
    _preflight_first(["serve", unverified, "--offline"], rec)
    before = qa3.docker_names()
    r = qa3.run_tty(shlex.join([*qa3.CLI, "serve", unverified, "--offline"]), "n\n", rec=rec)
    assert "[y/N]" in r.out, r.out[-1500:]
    assert "Nothing was served" in r.out
    assert r.code == 0
    assert qa3.docker_names() == before


@pytest.mark.row("676.UI")
def test_the_api_asks_before_an_unverified_bundle(api, unverified, rec):
    r = api.post("/api/robotics/serve", json={"model": unverified, "offline": True})
    rec.note(f"POST /api/robotics/serve {unverified} -> {r.status_code} {r.text[:600]}")
    assert r.status_code == 409
    err = r.json()["error"]
    assert err["code"] == "confirm_required"
    assert err["detail"]["next_step"] == f"tt robotics serve {unverified} --yes"
    assert len(err["detail"]["risks"]) == 2


@pytest.mark.row("676.UI")
def test_the_api_refuses_what_it_cannot_serve(api, rec):
    r = api.post("/api/robotics/serve", json={})
    rec.note(f"POST /api/robotics/serve {{}} -> {r.status_code} {r.text[:300]}")
    assert r.status_code == 400
    r = api.post("/api/robotics/serve", json={"model": "qa/not-a-robotics-model", "offline": True})
    rec.note(f"POST /api/robotics/serve qa/not-a-robotics-model -> {r.status_code} {r.text[:300]}")
    assert r.status_code == 404
