# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Round 2 (v3 D37-D45, ACCEPTANCE U1-U5): the flow a new user meets. One home and the app it finds (U1), the first
screen (U4), the serve preflight (U3), the short reference-app verbs (U5). Read-only: serve checks are dry runs or
refusals of an unverified bundle that is not on the box (--offline), and `ui` runs only when an app already answers,
so it starts nothing."""
from __future__ import annotations

import re
import subprocess
import time

import pytest

import qa3

# Documentation addresses (RFC 5737), never this box's: the first screen must take the server's from SSH_CONNECTION.
SSH = "192.0.2.10 51000 198.51.100.20 22"
FIRST_KEYS = {"version", "commit", "running", "free_chips", "error", "app", "ssh", "try", "newcomer", "commands"}
PREFLIGHT_KEYS = {"model", "ok", "picked", "chips", "port", "need", "summary", "holders", "reason", "error", "adds",
                  "command"}


def _no_ssh() -> dict:
    return {"SSH_CONNECTION": "", "SSH_CLIENT": ""}


def _app_ports() -> set[int]:
    out = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
    return {int(m) for m in re.findall(r"127\.0\.0\.1:(87[12]\d)\s", out)}


@pytest.fixture(scope="module")
def first() -> dict:
    r = qa3.run(["--json"], env=_no_ssh())
    if r.code == 0 and r.out.lstrip().startswith("{") and "running" in r.out:
        return r.doc
    qa3.not_landed("the first screen (`tt robotics --json`)")


# ---------------------------------------------------------------------------------------------------------- U4
@pytest.mark.row("U4")
def test_the_first_screen_orients_a_newcomer(rec):
    t0 = time.monotonic()
    r = qa3.run([], rec=rec, env=_no_ssh())
    took = time.monotonic() - t0
    assert r.code == 0, r.text[-1500:]
    for part in ("Running on this box", "Web app", "Try", "tt robotics --help"):
        assert part in r.out, f"no {part!r} on the first screen"
    assert "ssh -L" not in r.out, "an ssh -L line without SSH_CONNECTION"
    tries = [ln for ln in r.out.split("Try", 1)[1].splitlines() if ln.strip().startswith("tt robotics ")]
    assert len(tries) == 3, tries
    assert took < 5, f"the first screen took {took:.1f} s"


@pytest.mark.row("U4")
def test_over_ssh_the_first_screen_says_how_to_reach_the_app(first, rec):
    r = qa3.run([], rec=rec, env={"SSH_CONNECTION": SSH})
    assert r.code == 0
    if not first["app"]["running"]:
        pytest.skip("no app answers, so there is no address to forward")
    port = int(first["app"]["url"].rsplit(":", 1)[1])
    assert re.search(rf"ssh -L {port}:127\.0\.0\.1:{port} \S+@198\.51\.100\.20\b", r.out), r.out


@pytest.mark.row("U4")
def test_the_first_screen_json_is_the_contract(first, rec):
    rec.note(str({k: first[k] for k in ("app", "free_chips", "newcomer")}))
    assert FIRST_KEYS <= set(first)
    assert len(first["try"]) == 3 and all(t["command"].startswith("tt robotics ") for t in first["try"])
    assert {"running", "url", "version", "home", "command"} <= set(first["app"])
    for row in first["running"]:
        assert {"name", "models", "chips", "role", "stack"} <= set(row)
        assert "health" not in row, "the first screen probes nothing (D45)"


@pytest.mark.row("U4")
def test_help_is_still_the_full_help(rec):
    r = qa3.run(["--help"], rec=rec)
    assert r.code == 0 and "Usage:" in r.out and "╭─ Run" in r.out and "Running on this box" not in r.out


# ---------------------------------------------------------------------------------------------------------- U1
@pytest.mark.row("U1")
def test_status_names_the_app_a_person_reaches(rec):
    r = qa3.run(["status", "--json"], rec=rec)
    assert r.code == 0
    app = r.doc["app"]
    rec.note(str(app))
    assert {"running", "url", "version", "home", "this_home", "command"} <= set(app)
    if app["running"] and not app["this_home"]:
        assert app["command"] == "tt robotics ui --replace"
        assert app["home"] and app["version"]
    assert "old state directory" not in r.err


@pytest.mark.row("U1")
def test_home_says_which_home_and_which_app(rec):
    r = qa3.run(["home", "--json"], rec=rec)
    if r.code == 2 and "No such command" in r.text:
        qa3.not_landed("`tt robotics home`")
    assert r.code == 0, r.text[-800:]
    d = r.doc
    assert {"home", "data", "legacy", "apps"} <= set(d)
    for a in d["apps"]:
        assert {"url", "port", "version", "home", "pid", "this_home"} <= set(a)
        assert 8710 <= a["port"] <= 8729
    if d["legacy"] is None:
        s = qa3.run(["status"])
        assert "home migrate" not in s.err and "old state directory" not in s.err


@pytest.mark.row("U1")
def test_ui_starts_nothing_when_an_app_answers(rec):
    h = qa3.run(["home", "--json"])
    if h.code != 0 or not h.doc["apps"]:
        pytest.skip("no TT-Robotics app answers on 8710-8729: `ui` would start one")
    before = _app_ports()
    r = qa3.run(["ui", "--json"], rec=rec, env=_no_ssh())   # no live SSH address in the record
    assert r.code == 0, r.text[-800:]
    d = r.doc
    assert d["started"] is False and d["url"] in {a["url"] for a in h.doc["apps"]}
    assert _app_ports() == before, "ui started a second app"


# ---------------------------------------------------------------------------------------------------------- U3
@pytest.fixture(scope="module")
def held(status) -> dict:
    rows = [m for m in status["models"] if m["chips"] and m["bundle"] and m["role"] == "policy"]
    if not rows:
        qa3.unavailable("no served policy to aim the preflight at")
    return rows[0]


# Bundles that are not on the box (the first is unverified): aimed at the held chip. The held policy's own bundle is
# not, since serving what already serves is reported as such before any chip is looked at (tt-cli#176).
NOT_SERVING = ("changh95/meteor-p150", "changh95/RLDX-1-PT-p150")


@pytest.fixture(scope="module")
def other(status) -> str:
    """A bundle that does not serve here, to aim at a held chip."""
    serving = {(m["bundle"] or m["model"]).lower() for m in status["models"]}
    found = next((b for b in NOT_SERVING if b.lower() not in serving), None)
    if found is None:
        qa3.unavailable(f"all of {', '.join(NOT_SERVING)} serve here: none to aim at a held chip")
    return found


@pytest.mark.row("U3")
def test_serve_onto_a_held_chip_is_refused_before_anything_starts(held, other, rec):
    before = qa3.docker_names()
    chip = str(held["chips"][0])
    r = qa3.run(["serve", other, "--device-id", chip, "--dry-run"], rec=rec)
    assert r.code == 1, r.text[-1500:]
    assert f"Chip {chip} is held by {held['name']}" in r.text
    assert f"tt robotics stop {held['name']}" in r.text and "Nothing was started" in r.text
    r = qa3.run(["serve", other, "--device-id", chip, "--dry-run", "--json"], rec=rec)
    pf = r.doc.get("preflight") or r.doc["error"]["detail"]
    assert PREFLIGHT_KEYS <= set(pf) and pf["ok"] is False and pf["reason"] == "chip_taken"
    assert qa3.docker_names() == before


@pytest.mark.row("U3")
def test_serving_what_already_serves_says_where_and_starts_nothing(held, rec):
    """tt-cli#176 / Nate #12: a second serve of the served policy says where it serves (exit 0), with no green tick
    and no tt serve that fails later."""
    before = qa3.docker_names()
    name = held["group"] or held["name"]
    r = qa3.run(["serve", held["bundle"], "--dry-run"], rec=rec)
    assert r.code == 0, r.text[-1500:]
    said = " ".join(r.text.split())
    assert f"{name} is already serving on chip" in said and held["endpoint"] in said, r.text[-1500:]
    assert "Nothing was started" in said and "✓ preflight" not in said
    r = qa3.run(["serve", held["bundle"], "--dry-run", "--json"], rec=rec)
    assert r.code == 0, r.text[-1500:]
    d = r.doc
    assert d["already_serving"] is True and d["chips"] == held["chips"] and d["preflight"]["reason"] == "already_serving"
    assert qa3.docker_names() == before


@pytest.mark.row("U3")
def test_with_nothing_asked_it_picks_a_free_chip_or_lists_every_holder(status, rec):
    before = qa3.docker_names()
    r = qa3.run(["serve", "changh95/GR00T-N1.6-3B-p150", "--dry-run", "--json"], rec=rec)
    pf = r.doc.get("preflight") or r.doc["error"]["detail"]
    if status["free_chips"]:
        assert pf["ok"] and pf["picked"] and pf["chips"][0] in status["free_chips"], pf
    else:
        assert r.code == 1 and pf["reason"] == "no_free_chip"
        held_chips = {c for m in status["models"] for c in m["chips"]}
        assert {h["chip"] for h in pf["holders"]} == held_chips
        assert all(h["stop"] and h["stop"].startswith("tt robotics stop ") for h in pf["holders"] if h["kind"] == "model")
    assert qa3.docker_names() == before


@pytest.mark.row("U3")
def test_the_api_preflight_and_post_serve_say_the_same(api, held, other, rec):
    r = api.get("/api/robotics/serve/preflight", params={"model": other, "chips": held["chips"][0]})
    if r.status_code == 404:
        qa3.not_landed("GET /api/robotics/serve/preflight")
    d = r.json()
    rec.note(f"GET /serve/preflight -> {r.status_code} {d.get('reason')} {d.get('summary')}")
    assert PREFLIGHT_KEYS <= set(d) and d["ok"] is False and d["reason"] == "chip_taken"
    # a bundle that is not on the box, confirmed and offline: only the preflight can refuse it
    before = qa3.docker_names()
    r = api.post("/api/robotics/serve", json={"model": other, "yes": True, "offline": True,
                                               "device_id": held["chips"][0]})
    rec.note(f"POST /serve (chip {held['chips'][0]}) -> {r.status_code} {r.text[:300]}")
    assert r.status_code == 409 and r.json()["error"]["code"] == "preflight"
    assert r.json()["error"]["detail"]["reason"] == "chip_taken"
    assert qa3.docker_names() == before
    # the served policy's own bundle: where it serves, as the CLI says (tt-cli#176)
    r = api.get("/api/robotics/serve/preflight", params={"model": held["bundle"]})
    d = r.json()
    rec.note(f"GET /serve/preflight ({held['bundle']}) -> {r.status_code} {d.get('reason')} {d.get('summary')}")
    assert d["ok"] is False and d["reason"] == "already_serving" and d["serving"]["chips"] == held["chips"]


# ---------------------------------------------------------------------------------------------------------- U5
@pytest.mark.row("U5")
@pytest.mark.parametrize("verb", [["demo", "ingest"], ["demo", "run"], ["demo", "skill", "ingest"]])
def test_the_short_verbs_and_the_long_form_exist(verb, rec):
    r = qa3.run([*verb, "--help"], rec=rec, env={"COLUMNS": "200"})
    assert r.code == 0, r.text[-800:]
    assert f"Usage: {' '.join(qa3.CLI)} {' '.join(verb)}" in r.out or f"Usage: tt robotics {' '.join(verb)}" in r.out


@pytest.mark.row("U5")
def test_the_demo_help_lists_the_short_verbs(rec):
    r = qa3.run(["demo", "--help"], rec=rec, env={"COLUMNS": "200"})
    names = re.findall(r"^│ (\w+)\s{2,}", r.out, flags=re.M)
    assert "ingest" in names and "run" in names, names
