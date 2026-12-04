# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Degraded mode is fast (tt-robotics-map 11.3): a model that refused a connection is skipped for a while instead
of being retried on every frame; a busy (timing out) or erroring model is not."""
from __future__ import annotations

import json
import time

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from test_api import _video

from tt_robotics import config
from tt_robotics.models import base

HAMER = "http://127.0.0.1:21000/predict"


@pytest.fixture(autouse=True)
def fresh_stats(monkeypatch):
    monkeypatch.setattr(base, "STATS", {})


async def test_a_refused_model_is_skipped_until_the_window_passes(monkeypatch):
    monkeypatch.setattr(base, "DOWN_FOR_S", 0.2)
    with respx.mock() as m:
        route = m.post(HAMER).mock(side_effect=httpx.ConnectError("refused"))
        with pytest.raises(base.ModelUnavailable):
            await base.post_json("hamer", "/predict", {})
        assert route.call_count == 1   # no retry on a refused connection
        with pytest.raises(base.ModelUnavailable) as e:
            await base.post_json("hamer", "/predict", {})
        assert route.call_count == 1 and "skipped for" in str(e.value) and "ConnectError" in str(e.value)
        time.sleep(0.25)
        route.mock(return_value=httpx.Response(200, json={"ok": True}))
        assert (await base.post_json("hamer", "/predict", {}))[0] == {"ok": True}
        assert route.call_count == 2 and base.stats("hamer").down_until == 0.0


async def test_a_busy_or_erroring_model_is_not_skipped():
    with respx.mock() as m:
        route = m.post(HAMER).mock(side_effect=httpx.ReadTimeout("busy"))
        for _ in range(2):
            with pytest.raises(base.ModelUnavailable):
                await base.post_json("hamer", "/predict", {})
        assert route.call_count == 4 and base.stats("hamer").down_until == 0.0   # one retry each, never skipped
        route.mock(return_value=httpx.Response(500, text="oops"))
        with pytest.raises(base.ModelUnavailable):
            await base.post_json("hamer", "/predict", {})
        assert base.stats("hamer").down_until == 0.0


async def test_health_marks_a_refused_model_down_and_an_answering_one_up():
    with respx.mock() as m:
        m.get("http://127.0.0.1:21000/health").mock(side_effect=httpx.ConnectError("refused"))
        assert await base.health("hamer") is False and base.stats("hamer").down_until > time.monotonic()
    with respx.mock() as m:
        m.get("http://127.0.0.1:21000/health").respond(200)
        assert await base.health("hamer") is True and base.stats("hamer").down_until == 0.0


def test_processing_with_every_model_refused_asks_each_vision_model_once(tmp_path):
    clip = config.SAMPLES / "degraded.mp4"
    _video(clip, seconds=4.0)
    (config.SAMPLES / "samples.json").write_text(json.dumps([{"id": "smp_degraded", "title": "Degraded", "video": "/media/samples/degraded.mp4",
                                                              "thumb": "", "duration": 4.0, "kind": "real"}]))
    with respx.mock(assert_all_called=False) as m:
        vision = {k: m.post(f"http://127.0.0.1:{p}/predict").mock(side_effect=httpx.ConnectError("refused"))
                  for k, p in (("hamer", 21000), ("gaze", 21001), ("rfdetr", 21002), ("vggt", 21003))}
        m.route(host="127.0.0.1").mock(side_effect=httpx.ConnectError("refused"))   # every other model too
        m.route(host="testserver").pass_through()
        from tt_robotics.app import app
        with TestClient(app) as api:
            sid = api.post("/api/skills", json={"source": "sample", "sample_id": "smp_degraded"}).json()["skill_id"]
            jid = api.post(f"/api/skills/{sid}/process").json()["job_id"]
            t0 = time.time()
            while time.time() - t0 < 120:
                j = api.get(f"/api/jobs/{jid}").json()
                if j["status"] in ("done", "failed"):
                    break
                time.sleep(0.2)
    assert j["status"] == "done", j.get("error")
    perceive = next(s for s in j["stages"] if s["name"] == "perceive")
    assert "unavailable" in perceive["detail"]
    for k in ("hamer", "gaze", "rfdetr"):
        assert vision[k].call_count <= 1, (k, vision[k].call_count)   # 40 frames, one attempt per model
