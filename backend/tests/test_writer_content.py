# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""qa's Done-3 content findings: the title steers the writer, objects get their real names (the detector's
label stays in the data), checks reach the SOP, and no two steps share a why."""
from __future__ import annotations

import time

from test_api import api  # noqa: F401

from tt_robotics.pipeline import writer


def test_names_and_checks_from_the_writer_are_kept_and_reach_the_sop(api, monkeypatch):  # noqa: F811
    seen = {}
    real_chat = writer.llm.chat

    async def fake_structure(skill, steps, objects_seen):
        seen["goal"] = writer._timeline_summary(skill, steps, objects_seen)["task_goal"]
        return {"title": "Check candle jars", "summary": "Inspect each jar before it ships.",
                "object_names": {"cup": "candle jar", "bottle": "fragrance bottle", "same": "same"},
                "checks": ["The wax is level with no sinkholes", "The label is straight and readable"],
                "steps": [{"index": 1, "covers": [s["index"] for s in steps], "title": "Lift and inspect each jar",
                           "instruction": "Lift the candle jar in front of you and look at the wax and the label.",
                           "why": "A sunken top or a crooked label means the jar goes back.", "why_source": "inferred"}],
                "robot_program": [{"op": "pick", "object": "candle jar"}, {"op": "place", "target": "tray"}],
                "pending_questions": []}, {"model": "gpt-oss-20b", "chip": 2, "backend": "tt", "ms": 1.0}

    async def spy_chat(msgs, max_tokens=0, **kw):
        if "standard work instruction" in msgs[-1]["content"] and "Check candle jars" in msgs[-1]["content"]:
            seen["sop_prompt"] = msgs[-1]["content"]   # other tests' background jobs call the LLM too
        return await real_chat(msgs, max_tokens=max_tokens, **kw)

    monkeypatch.setattr(writer, "write_structure", fake_structure)
    monkeypatch.setattr(writer.llm, "chat", spy_chat)
    sid = api.post("/api/skills", json={"source": "sample", "sample_id": "smp_unit", "title": "Check candle jars"}).json()["skill_id"]
    jid = api.post(f"/api/skills/{sid}/process").json()["job_id"]
    t0 = time.time()
    while api.get(f"/api/jobs/{jid}").json()["status"] not in ("done", "failed") and time.time() - t0 < 120:
        time.sleep(0.2)
    sk = api.get(f"/api/skills/{sid}").json()
    assert seen["goal"] == "Check candle jars"                       # the user's title is the writer's goal
    assert sk["object_names"] == {"cup": "candle jar", "bottle": "fragrance bottle"}
    assert sk["checks"] == ["The wax is level with no sinkholes", "The label is straight and readable"]
    assert "The wax is level with no sinkholes" in seen["sop_prompt"]   # the SOP's 'Check your work' gets them
    assert sk["robot"]["program"][0]["object"] == "candle jar"
    assert len(sk["steps"]) == 1 and sk["steps"][0]["title"] == "Lift and inspect each jar"
