# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""CONTRACT 2b: the expert and the trainee as names, the expert's consent and the export gate, and the box's
device and host telemetry with who serves each chip."""
from __future__ import annotations

import json

import pytest
from test_api import _video, api  # noqa: F401
from typer.testing import CliRunner

from tt_robotics import box, people
from tt_robotics.cli import app as cli_app
from tt_robotics.cli import client


def _skill(api, **extra):  # noqa: F811
    return api.post("/api/skills", json={"source": "live", **extra}).json()["skill_id"]


def test_a_new_skill_has_no_consent_until_it_is_given_and_both_key_sets_agree(api):  # noqa: F811
    sid = _skill(api)
    c = api.get(f"/api/skills/{sid}").json()["consent"]
    assert c["motion_data"] is False and c["video"] is False and c["by"] is None and c["at"] is None
    assert c["motion"] is False and c["raw_video"] is False   # the v1 keys old clients read
    c = api.patch(f"/api/skills/{sid}", json={"consent": {"motion_data": True, "by": "Maria Chen"}}).json()["consent"]
    assert (c["motion_data"], c["by"], c["motion"], c["signed_by"]) == (True, "Maria Chen", True, "Maria Chen") and c["at"]
    c = api.patch(f"/api/skills/{sid}", json={"consent": {"motion_data": False}}).json()["consent"]
    assert c["motion_data"] is False and c["motion"] is False


def test_the_expert_is_a_free_text_name_shown_in_lists(api):  # noqa: F811
    sid = _skill(api, expert="Lucía Herrera", consent=True)
    sk = api.get(f"/api/skills/{sid}").json()
    assert sk["expert"] == {"id": "x_lucaherrera", "name": "Lucía Herrera", "title": ""}
    assert sk["consent"]["motion_data"] is True and sk["consent"]["by"] == "Lucía Herrera"
    assert api.patch(f"/api/skills/{sid}", json={"expert": "Dev Patel"}).json()["expert"]["name"] == "Dev Patel"
    row = next(s for s in api.get("/api/skills").json() if s["id"] == sid)
    assert row["expert"] == {"id": "x_devpatel", "name": "Dev Patel"}
    assert api.patch(f"/api/skills/{sid}", json={"expert": "   "}).status_code == 200   # blank: unchanged
    assert api.get(f"/api/skills/{sid}").json()["expert"]["name"] == "Dev Patel"


def test_an_upload_takes_the_expert_and_consent_from_the_form(api, tmp_path):  # noqa: F811
    clip = tmp_path / "c.mp4"
    _video(clip, seconds=1.0)
    with clip.open("rb") as fh:
        sid = api.post("/api/skills", files={"file": ("c.mp4", fh, "video/mp4")}, data={"expert": "Ana Silva", "consent": "1"}).json()["skill_id"]
    sk = api.get(f"/api/skills/{sid}").json()
    assert sk["expert"]["name"] == "Ana Silva" and sk["consent"]["motion_data"] is True


def test_exporting_motion_without_consent_is_refused_with_409(api):  # noqa: F811
    from tt_robotics.app import app
    from tt_robotics.storage import load_skill

    async def export_probe(skill_id: str):   # what an export route does first
        people.require_consent(load_skill(skill_id))
        return {"ok": True}

    app.add_api_route("/api/_test/export/{skill_id}", export_probe, methods=["POST"])
    route = app.router.routes.pop()
    app.router.routes.insert(0, route)   # before the SPA catch-all
    try:
        sid = _skill(api)
        r = api.post(f"/api/_test/export/{sid}")
        assert r.status_code == 409
        e = r.json()["error"]
        assert e["code"] == "consent_required" and e["detail"]["skill_id"] == sid
        assert e["detail"]["next_step"] == f"tt robotics demo skill consent {sid}"   # the CLI shows it as the next step
        api.patch(f"/api/skills/{sid}", json={"consent": {"motion_data": True}})
        assert api.post(f"/api/_test/export/{sid}").json() == {"ok": True}
    finally:
        app.router.routes.remove(route)


def test_an_export_job_refused_by_the_consent_gate_says_nothing_was_exported():
    """qa: a job failing on ConsentRequired got the generic "The job did not finish."."""
    from tt_robotics import failures
    card = failures.classify(people.ConsentRequired("sk_ab12"))
    assert card["cause"] == "The expert has not given consent to export their motion data"
    assert card["consequence"] == "Nothing was exported."
    assert [a["command"] for a in card["actions"]] == ["tt robotics demo skill consent sk_ab12",
                                                       'PATCH /api/skills/sk_ab12 {"consent": {"motion_data": true}}']


def test_a_lesson_session_takes_a_trainee_name_and_progress_shows_it(api):  # noqa: F811
    sid = _skill(api)
    r = api.post("/api/learn/sessions", json={"skill_id": sid, "trainee": "Sam Okafor"}).json()
    assert r["trainee_id"] == "x_samokafor"
    api.post(f"/api/learn/sessions/{r['session_id']}/complete", json={"quiz_answers": []})
    rows = [p for p in api.get("/api/learn/progress").json() if p["skill_id"] == sid]
    assert rows[0]["trainee"]["name"] == "Sam Okafor"
    old = api.post("/api/learn/sessions", json={"skill_id": sid}, headers={"X-TT-Robotics-User": "u_sam"}).json()
    assert old["trainee_id"] == "u_sam"   # old clients keep working


@pytest.fixture()
def sysfs(tmp_path, monkeypatch):
    for i, (temp, power, volt) in enumerate([(44637, 0, 0), (47585, 52_400_000, 840)]):
        d = tmp_path / f"tenstorrent!{i}"
        hw = d / "device" / "hwmon" / f"hwmon{i + 2}"
        hw.mkdir(parents=True)
        (d / "tt_card_type").write_text("p300c\n")
        (d / "tt_aiclk").write_text("1350\n")
        (hw / "temp1_input").write_text(f"{temp}\n")
        (hw / "power1_input").write_text(f"{power}\n")
        (hw / "in0_input").write_text(f"{volt}\n")
    monkeypatch.setattr(box, "SYSFS", tmp_path)
    box._cache.update(at=0.0, data=None)   # a box read by an earlier test (the real sysfs) is cached for 4 s


def test_devices_come_from_sysfs_and_unreported_values_are_null(sysfs):
    assert box.devices() == [
        {"index": 0, "board_type": "p300c", "temperature_c": 44.637, "power_w": None, "aiclk_mhz": 1350, "voltage_v": None, "source": "sysfs"},
        {"index": 1, "board_type": "p300c", "temperature_c": 47.585, "power_w": 52.4, "aiclk_mhz": 1350, "voltage_v": 0.84, "source": "sysfs"}]


def test_the_box_has_host_load_devices_and_who_serves_each_chip(api, sysfs):  # noqa: F811
    b = api.get("/api/box").json()
    assert isinstance(b["host"], str)   # the hostname stays a string (DECISIONS 16)
    assert b["ps_command"] == "tt model ps"   # ui2 shows it on the Box page
    assert set(b["host_load"]) >= {"cpu_pct", "ram_pct", "ram_gb"} and 0 <= b["host_load"]["ram_pct"] <= 100
    assert [d["index"] for d in b["devices"]] == [0, 1]
    by = {c["id"]: c for c in b["chips"]}
    assert by[2]["serve_command"] == "tt serve jashansinghTT/gpt-oss-20b-blackhole-fast --device-id 2 --port 21020 --profile p150 --detach"
    from tt_robotics.config import endpoints
    assert by[2]["served_by"]["bundle"] == "jashansinghTT/gpt-oss-20b-blackhole-fast" and by[endpoints()["gr00t"].chip]["optional"] is True
    assert set(by[endpoints()["hamer"].chip]["served_by"]) == {"bundle", "container", "started_by_tt_robotics"}


def test_each_chip_says_whether_anyone_asked_for_its_group(api, sysfs):  # noqa: F811
    """tacit#9: before `demo up` nobody asked for the reference app's groups (`requested` false: not started, not
    down); once `demo up` ran (run/state.json names the recipe) every group was."""
    from tt_robotics import stack
    assert {c["id"]: c["requested"] for c in api.get("/api/box").json()["chips"]} == {0: False, 1: False, 2: False, 3: False}
    stack.write_state({"recipe": "default", "groups": {}, "app": {}})
    box._cache.update(at=0.0, data=None)
    try:
        assert {c["id"]: c["requested"] for c in api.get("/api/box").json()["chips"]} == {0: True, 1: True, 2: True, 3: True}
    finally:
        stack.state_path().unlink()
        box._cache.update(at=0.0, data=None)


def test_a_cohost_that_is_still_loading_reports_null_memory_and_the_box_still_answers(api, monkeypatch):  # noqa: F811
    """cli's cold start: the vision co-host's status said `total: null` and GET /api/box answered 500."""
    loading = {"device_owner": None, "dram_gib_per_chip": {"total": None, "members": {"hamer": {"load": 1.178, "warmup-compile": None},
                                                                                     "vggt": None}}}

    async def cohost(port):
        return loading

    monkeypatch.setattr(box, "_cohost", cohost)
    box._cache.update(at=0.0, data=None)
    r = api.get("/api/box")
    assert r.status_code == 200
    from tt_robotics.config import endpoints
    mem = next(c for c in r.json()["chips"] if c["id"] == endpoints()["hamer"].chip)["memory"]
    assert mem["dram_gib"] == 0.0 and mem["members"] == {"hamer": 1.18, "vggt": 0.0}
    box._cache.update(at=0.0, data=None)


def test_the_cli_gives_expert_and_consent_at_ingest_and_later(api, monkeypatch, tmp_path):  # noqa: F811
    monkeypatch.setattr(client, "SESSION", api)
    clip = tmp_path / "jars.mp4"
    _video(clip, seconds=1.0)
    res = CliRunner().invoke(cli_app, ["skill", "ingest", str(clip), "--expert", "Ana Silva", "--consent", "--detach", "--json"],
                             env={"COLUMNS": "200"})
    assert res.exit_code == 0, res.stderr
    sid = json.loads(res.stdout)["skill_id"]
    sk = client.call("GET", f"/api/skills/{sid}")
    assert sk["expert"]["name"] == "Ana Silva" and sk["consent"]["motion_data"] is True
    jid = json.loads(res.stdout)["job_id"]
    CliRunner().invoke(cli_app, ["cancel", jid])
    res = CliRunner().invoke(cli_app, ["skill", "consent", sid, "--revoke", "--json"])
    assert res.exit_code == 0 and json.loads(res.stdout)["motion_data"] is False
    shown = CliRunner().invoke(cli_app, ["skill", "show", sid], env={"COLUMNS": "200"})
    assert "motion data not given; exports need it: tt-robotics demo skill consent" in shown.stdout
