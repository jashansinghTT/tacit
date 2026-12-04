# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Done 2: `tt tacit status` and `tt model ps` show every group healthy, with no endless "starting".

"Healthy" is checked three ways that must agree: TT-Robotics' status, tt's `model ps`, and each member's own
health URL (read-only GETs to the running models).
"""
from __future__ import annotations

import json
import os
import re
import time

import httpx
import pytest

import qa

pytestmark = pytest.mark.done(2)


def _status(cli: qa.Cli, rec: qa.Recorder) -> dict:
    p = cli.run(["status", "--json"], timeout=60, require_tt=qa.STRICT)
    rec.save("status.txt", p)
    st = qa.json_stdout(p, f"{cli.via} status --json")
    return st["status"] if isinstance(st.get("status"), dict) else st  # tt nests TT-Robotics' own status


def test_tt_robotics_status_every_group_ready(cli, rec):
    st = _status(cli, rec)
    if "groups" not in st:
        qa.not_landed("status --json with groups (CONTRACT 5 / ttcli.md 4)")
    if all(g.get("state") == "absent" for g in st["groups"]):
        qa.stack_down("every group is absent: the model stack is not up")
    groups = {g["name"]: g for g in st["groups"]}
    assert set(groups) == set(qa.GROUPS), f"the four groups: {sorted(groups)}"
    for name, chip in qa.GROUPS.items():
        g = groups[name]
        assert g["state"] == "ready", f"{name} on chip {chip} is {g['state']} (blocked_by {g.get('blocked_by')})"
        assert g.get("chips") == [chip], f"{name} runs on chip {chip}: {g.get('chips')}"
        for m in g.get("members") or []:
            assert m.get("ready") is True, f"{name} member {m.get('name')} not ready"
    members = sum(len(g.get("members") or []) for g in st["groups"])
    assert members == 9, f"9 models in 4 groups, status lists {members}"
    assert st.get("ready") is True and (st.get("app") or {}).get("healthy") is True, st
    # gr00t is an optional group (DECISIONS 22): "ready" ignores it, so Done 2 also needs "not degraded"
    assert st.get("degraded") is False, f"status is degraded: {[g['name'] for g in st['groups'] if g.get('state') != 'ready']}"


def test_tt_tacit_status_text_names_each_chip(cli, rec):
    """The human output of `tt tacit status` (ttcli.md 3.4): one ready row per chip."""
    p = cli.tt_run(["tacit", "status"], timeout=60)
    rec.save("tt_tacit_status.txt", p)
    if p.returncode != 0 and "No such command" in p.stderr:
        qa.not_landed("`tt tacit status`")
    assert p.returncode == 0, p.stderr[-600:]
    for chip in range(4):
        assert re.search(rf"chip {chip}\b.*\bready\b", p.stdout), f"chip {chip} row says ready:\n{p.stdout}"


def _model_ps(cli: qa.Cli) -> tuple[list[dict] | None, str]:
    p = cli.tt_run(["model", "ps", "--json"], timeout=60)
    if p.returncode == 0:
        try:
            rows = json.loads(p.stdout)
            if isinstance(rows, dict):
                rows = rows.get("served") or rows.get("models") or rows.get("rows") or []
            return rows, p.stdout
        except json.JSONDecodeError:
            pass
    p = cli.tt_run(["model", "ps"], timeout=60)
    assert p.returncode == 0, f"tt model ps exit {p.returncode}: {p.stderr[-600:]}"
    return None, p.stdout


def test_tt_model_ps_has_no_endless_starting(cli, rec):
    """Every group is healthy in `tt model ps`, and stays so: a group whose members all answer must never read
    "starting" (the cohost bug PR C fixes)."""
    rows, text = _model_ps(cli)
    rec.save("model_ps_1.txt", text)
    if rows == [] or (rows is None and "tt-model" not in text and "cohost" not in text):
        qa.stack_down("tt model ps lists nothing: the model stack is not up")
    time.sleep(float(os.environ.get("QA_PS_GAP_S", "15")))
    _, text2 = _model_ps(cli)
    rec.save("model_ps_2.txt", text2)
    if rows is not None:
        # Diagnose each "starting" row: does the model answer (tt misreads it) or not (the model is not up)?
        verdicts = []
        for r in rows:
            if str(r.get("health")).lower() != "starting":
                continue
            port = r.get("port")
            try:
                code = httpx.get(f"http://127.0.0.1:{port}/", timeout=3).status_code
                verdicts.append(f"{r['name']} reads 'starting' but port {port} answers (HTTP {code}): tt misjudges it")
            except httpx.HTTPError as e:
                verdicts.append(f"{r['name']} reads 'starting' and port {port} does not answer ({type(e).__name__}): "
                                f"the model is not up (uptime {r.get('uptime_s')} s)")
        rec.save("starting.json", verdicts)
        assert not verdicts, "every group healthy in tt model ps:\n" + "\n".join(verdicts)
    for t in (text, text2):
        table = "\n".join(ln for ln in t.splitlines() if ln.lstrip().startswith(("│", "{", '"')))  # not the legend
        assert not re.search(r"\bstarting\b", table, re.I), f"a group reads 'starting' while serving:\n{t}"
    if rows is not None:
        assert len(rows) >= 4, f"four groups in tt model ps: {rows}"
        for r in rows:
            state = str(r.get("health") or r.get("status") or r.get("state")).lower()
            assert state in ("healthy", "ready", "serving"), f"{r.get('name')} reads {state!r}: {r}"
        devices = sorted(str(r.get("device") or r.get("devices") or r.get("device_id")) for r in rows)
        rec.note(f"devices in tt model ps: {devices}")
    else:
        for chip in range(4):
            assert re.search(rf"\b{chip}\b", text), f"device {chip} appears in tt model ps:\n{text}"


def test_every_member_answers_its_health_url(cli, rec):
    p = qa.run([cli.tt_robotics, "recipes", "--json"], timeout=60) if cli.tt_robotics else None  # tt does not forward recipes
    if p is None or p.returncode != 0:
        if not cli.tt_robotics:
            qa.not_landed("`tt-robotics recipes --json` (the tt-robotics command on PATH; set QA_TT_ROBOTICS)")
        qa.not_landed(f"`tt-robotics recipes --json` (exit {p.returncode})")
    recipes = qa.json_stdout(p, "tt-robotics recipes --json")
    rec.save("recipes.json", recipes)
    default = next(r for r in recipes if r.get("default"))
    models = default.get("models") or []
    assert len(models) == 9, f"9 models in the default recipe: {[m.get('name') for m in models]}"
    results = {}
    for m in models:
        t0 = time.perf_counter()
        try:
            r = httpx.get(m["health"], timeout=5)
            results[m["name"]] = {"status": r.status_code, "ms": round((time.perf_counter() - t0) * 1000)}
        except httpx.HTTPError as e:
            results[m["name"]] = {"status": None, "error": str(e)}
    rec.save("health.json", results)
    down = {k: v for k, v in results.items() if v.get("status") != 200}
    if len(down) == len(results):
        qa.stack_down("no member answers its health URL: the model stack is not up")
    assert not down, f"members not answering: {down}"


def test_app_box_agrees(api, rec):
    qa.models_or_skip(api)
    box = api.get("/api/box").json()
    rec.save("box.json", box)
    t = box.get("totals") or {}
    down = [f"{m['name']} (chip {c['id']}, port {m.get('port')})" for c in box.get("chips") or [] for m in c.get("models") or []
            if not m.get("healthy")]
    assert (t.get("healthy"), t.get("models")) == (9, 9), f"/api/box {t.get('healthy')}/{t.get('models')} healthy; down: {down}"
    bad = [(c.get("id"), c.get("group"), c.get("status")) for c in box.get("chips") or [] if c.get("status") != "ok"]
    assert not bad, f"chips not ok in /api/box: {bad}"
