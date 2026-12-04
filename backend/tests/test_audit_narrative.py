# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""An audit's narrative comes from the same comparison as its step table (ui2 on the real models: 6 of 6 steps done,
0 out of order, and the narrative said a step "is out of order"). The facts are written from the table; the LLM only
adds one coaching sentence, which is dropped when it claims what the table does not show."""
from __future__ import annotations

from tt_robotics.learn import audit
from tt_robotics.models import llm
from tt_robotics.models.base import ModelUnavailable


def _row(i, title, status="done", expert=4.0, run=4.5, looked=None, saw=None):
    r = {"index": i, "title": title, "expert_seconds": expert, "status": status, "score": 0.8}
    if status != "missing":
        r.update(run_t=[0.0, run], run_seconds=run,
                 gaze_check={"expert_looked_at": looked or [], "worker_looked_at": saw or [], "ok": not looked or bool(set(looked) & set(saw or []))})
    return r


ALL_DONE = {"steps": [_row(i, t) for i, t in enumerate(["Lift jar", "Check wax", "Check label", "Set jar down", "Lift next jar",
                                                          "Set it down"], 1)]}


def _llm_says(monkeypatch, reply):
    seen = []

    async def chat(msgs, max_tokens=0, **kw):
        seen.append(msgs[-1]["content"])
        if isinstance(reply, Exception):
            raise reply
        return reply, {}

    monkeypatch.setattr(llm, "chat", chat)
    return seen


async def test_a_run_with_nothing_out_of_order_never_reads_out_of_order(monkeypatch):
    seen = _llm_says(monkeypatch, "Step 3 is out of order, so check the label before the wax. Keep going.")
    text = await audit._narrative({"title": "Check candle jars"}, ALL_DONE)
    assert text == "You did all 6 steps in the expert's order."            # the coaching contradicted the table: dropped
    assert '"out_of_order": []' in seen[0] and "score" not in seen[0]       # the LLM sees the computed facts only
    _llm_says(monkeypatch, "Do not skip the wax check next time.")
    assert await audit._narrative({"title": "Check candle jars"}, ALL_DONE) == "You did all 6 steps in the expert's order."


async def test_coaching_that_fits_the_table_is_kept(monkeypatch):
    _llm_says(monkeypatch, "Keep lifting each jar to eye level as you did. Well done overall.")
    text = await audit._narrative({"title": "Check candle jars"}, ALL_DONE)
    assert text == "You did all 6 steps in the expert's order. Keep lifting each jar to eye level as you did."


async def test_every_finding_in_the_table_is_said_and_nothing_else(monkeypatch):
    report = {"steps": [_row(1, "Lift jar"), _row(2, "Check wax", "out_of_order", run=5.0),
                        _row(3, "Check label", "missing"), _row(4, "Set jar down", expert=3.0, run=9.5),
                        _row(5, "Read the gauge", looked=["gauge"], saw=["bench"])]}
    _llm_says(monkeypatch, "Check the wax before the label, in the expert's order, so you are not out of order again.")
    text = await audit._narrative({"title": "Check candle jars"}, report)
    assert text.startswith("You did 3 of 5 steps in the expert's order. Out of order: step 2 “Check wax”. "
                           "Not found in your run: step 3 “Check label”. Step 4 “Set jar down” took you 9.5 s; the expert took 3 s. "
                           "At step 5 “Read the gauge” the expert looked at the gauge; you did not.")
    assert text.endswith("so you are not out of order again.")          # out of order is in the table: the coaching stays


async def test_without_the_llm_the_narrative_is_the_facts(monkeypatch):
    from tt_robotics.config import endpoints
    _llm_says(monkeypatch, ModelUnavailable(endpoints()["llm"], "connection refused"))
    assert await audit._narrative({"title": "x"}, ALL_DONE) == "You did all 6 steps in the expert's order."
    assert await audit._narrative({"title": "x"}, {"steps": []}) == "The skill has no steps to compare the run with."
