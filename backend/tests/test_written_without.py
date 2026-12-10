# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""DECISIONS 40: a skill written without the language model says so (its steps are the timeline's drafts, its title a
placeholder), and a later run with the model answering clears it. Nothing rewrites it by itself."""
from __future__ import annotations

from test_api import H, STRUCTURE, _wait, api  # noqa: F401

from tt_robotics.config import endpoints
from tt_robotics.models import llm
from tt_robotics.models.base import ModelUnavailable
from tt_robotics.steps import WRITTEN_WITHOUT_LLM


def test_a_skill_written_while_the_llm_refused_says_so_until_a_good_run(api, monkeypatch):  # noqa: F811
    async def refused(*a, **kw):
        raise ModelUnavailable(endpoints()["llm"], "connection refused")

    monkeypatch.setattr(llm, "chat_json", refused)
    monkeypatch.setattr(llm, "chat", refused)
    sid = api.post("/api/skills", json={"source": "sample", "sample_id": "smp_unit"}, headers=H).json()["skill_id"]
    assert _wait(api, api.post(f"/api/skills/{sid}/process").json()["job_id"])["status"] == "done"
    sk = api.get(f"/api/skills/{sid}").json()
    assert sk["status"] == "ready" and sk["written_without"] == ["llm"] and sk["title"] == "Recorded skill"
    step = api.get(f"/api/skills/{sid}/pipeline").json()[0]
    assert step["summary"] == ("Written without the language model (it did not answer): the steps are the timeline's drafts "
                               "and the title is a placeholder. Run step 01 again when the model answers.") == WRITTEN_WITHOUT_LLM
    assert step["command"] == f"tt robotics demo skill process {sid}"      # the step's own re-run is the action

    monkeypatch.undo()   # the model answers again
    assert _wait(api, api.post(f"/api/skills/{sid}/process").json()["job_id"])["status"] == "done"
    sk = api.get(f"/api/skills/{sid}").json()
    assert sk["written_without"] == [] and sk["title"] == STRUCTURE["title"]
    assert api.get(f"/api/skills/{sid}/pipeline").json()[0]["summary"].endswith("steps · 3D check verified")
