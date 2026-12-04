# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""gpt-oss-20b turns an observed timeline into a lesson: steps, the why, an SOP, a quiz and a robot program."""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import random
import re

from ..models import llm
from ..models.base import ModelUnavailable

log = logging.getLogger("tt_robotics.writer")

WRITER_SYSTEM = """You are TT-Robotics' skill writer. A machine watched an expert do a hands-on task: it tracked their hands, \
where they looked and which objects moved. You turn that timeline into work instructions a new hire can follow.

Rules:
- Describe only what the timeline shows. Never invent tools, parts, quantities or measurements that are not in it.
- One action per step. Imperative mood. Instructions of at most 22 words. Step titles of at most 6 words.
- "why": if the expert explained the step, use their words (shortened, first person turned into plain statements) and set \
why_source to "expert". Otherwise give the most likely practical reason in one sentence and set why_source to "inferred".
- The why gives the reason behind the action (what it protects, enables or prevents, or what goes wrong \
otherwise), in plain words; it never just restates the instruction.
- Every step is something the trainee DOES with their hands (pick up, place, turn, align, press, hold, hand over, set \
down). Never write a step that only says to observe or watch.
- Each timeline step is one observed action. Its "action" says what the hands did: "insert" put the item held in the \
hand into a container (its "target"; "object" is what went in, null when the clip does not show it: then name it from \
the task goal if the goal says, else say what the hand does at the opening, "Reach into the candle jar"; never write \
"X into X"); "pick" picked an object up and held it; "place" set it down and adjusted it; "move" carried it to \
another place; "lift_return" lifted it, checked it and set it back; "handle" worked with it where it stands. "target" is \
where it went, "approach" how the hand came to it, and object names say where the object is from the expert ("vase on \
your right"): keep those words, they tell the trainee where to reach.
- A repeated action (the timeline marks it "repeat": "1 of 5" ... "5 of 5": the same action on the same kind of object) \
is ONE step that covers all its repetitions: the title names the action once, the instruction says how many times \
("Insert each of the five stems ...") and what changes between them if the timeline shows it (another place, the other \
hand). Never write a step per repetition. Otherwise write one step per timeline step, and merge timeline steps only when \
they are plainly pieces of one action on the same object.
- Every step has its own why. Two steps never share a reason; if they would, they are one step.
- Object names in the timeline come from a detector with a small, coarse vocabulary (cup, bottle, bowl, item, part ...). \
Name each object for what it is when the task goal or the scene makes it clear (candle jars detected as "cup" are jars; \
stems put in a vase and detected as "item" are stems), and use that name everywhere: titles, instructions and the robot \
program. Keep the position words ("on your right"). If nothing tells you what an object is, keep the detector's word or \
say "the item". List every renaming in "object_names".
- The task goal, when given, is what the expert set out to do, in their own words. Write the title, summary and steps \
toward it. When it is a check or an inspection (check, inspect, verify, test, sort good from bad), the steps are checks: \
for each object the expert lifts, turns or looks at closely, say what to look for and what passes, as far as the goal and \
the scene tell you (never invent measurements), and list those checks in "checks".
- Plain, friendly language. No marketing words.
- Reply with JSON only, no prose before or after."""


def _timeline_summary(skill: dict, steps: list[dict], objects_seen: list[str]) -> dict:
    qa = [{"step": q.get("step_index"), "question": q["question"], "answer": q.get("answer")}
          for q in skill.get("qa", []) if q.get("answer")]
    return {
        "duration_s": round((skill.get("source") or {}).get("duration", 0.0), 1),
        "objects_seen": objects_seen,
        "steps": [{"index": s["index"], "time_s": [round(s["t_start"], 1), round(s["t_end"], 1)], "hand": s.get("hand"),
                   "action": s.get("action"), "object": s.get("object"), "target": s.get("to"),
                   "approach": s.get("approach"), "objects": s.get("objects", []), "looked_at": s.get("gaze_target"),
                   "repeat": f"{s['repeat']} of {s['repeats']}" if s.get("repeats", 1) > 1 else None,
                   "observed": s.get("draft"), "moved_from": s.get("from")} for s in steps],
        "expert_answers": qa,
        "task_goal": task_goal(skill),
    }


PLACEHOLDER_TITLES = {"", "new skill", "untitled", "untitled skill", "recorded skill", "skill", "test", "video", "clip"}


def task_goal(skill: dict) -> str | None:
    """What the expert set out to do, from the title the user gave (kept or hinted), unless it is a placeholder."""
    t = skill.get("title") if skill.get("title_locked") else skill.get("title_hint")
    t = " ".join(str(t or "").split())
    if t.lower() in PLACEHOLDER_TITLES or t.lower().endswith((".mp4", ".mov", ".webm")):
        return None
    return t


async def write_structure(skill: dict, steps: list[dict], objects_seen: list[str]) -> tuple[dict, dict]:
    timeline = _timeline_summary(skill, steps, objects_seen)
    user = f"""Timeline (JSON):
{json.dumps(timeline, ensure_ascii=False)}

Return JSON with exactly these keys:
{{"title": "skill name, at most 7 words (the task goal's own words when there is one)",
  "summary": "one sentence: what the skill achieves and why it matters",
  "object_names": {{"<name in the timeline>": "<what the object is>"}},
  "checks": ["for a check or inspection: what to look for and what passes; else empty"],
  "steps": [{{"index": 1, "covers": [<timeline step indices this step stands for, in order>], "title": "...",
             "instruction": "...", "why": "... (no 'Inferred:' prefix)", "why_source": "expert|inferred",
             "tips": ["at most 2 short tips a new hire would miss"]}}],
  "robot_program": [{{"op": "pick", "object": "<object name>"}}, {{"op": "place", "target": "<object or place name>"}}],
  "pending_questions": [{{"index": <step index>, "question": "one short question to ask the expert about why"}}]}}
Keep the timeline's order (renumber from 1). A run of repetitions is one step whose covers lists all of them. The robot \
program reproduces the actions in order with the objects' real names (an insert is a pick of the held item and a place \
into the container). Ask pending questions only for steps whose why is inferred."""
    return await llm.chat_json([{"role": "system", "content": WRITER_SYSTEM}, {"role": "user", "content": user}],
                               max_tokens=1800)


QUIZ_USER = """Skill (JSON):
{skill}

Return JSON with exactly these keys:
{{"quiz": [{{"q": "...", "choices": ["...", "...", "..."], "answer": <index of the right choice>, "explain": "one sentence"}}],
  "safety": ["at most 3 short safety or quality notes that follow from the steps"]}}
Write exactly 3 quiz questions that test the why, not trivia."""


def _skill_json(structure: dict) -> str:
    return json.dumps({k: structure.get(k) for k in ("title", "summary", "checks", "steps") if structure.get(k) is not None},
                      ensure_ascii=False)


def _norm(text: str) -> str:
    return " ".join("".join(c for c in str(text or "").lower() if c.isalnum() or c.isspace()).split())


def shared_whys(structure: dict) -> list[int]:
    """Indices of steps whose why another step also has (copied reasons teach the trainee nothing)."""
    seen: dict[str, list[int]] = {}
    for st in structure.get("steps", []):
        if _norm(st.get("why")):
            seen.setdefault(_norm(st.get("why")), []).append(st.get("index"))
    return sorted(i for idx in seen.values() if len(idx) > 1 for i in idx)


async def distinct_whys(structure: dict) -> dict:
    """If steps share a why, ask once for a reason specific to each; keep what comes back only if it is distinct."""
    dup = shared_whys(structure)
    if not dup:
        return structure
    steps = [st for st in structure.get("steps", []) if st.get("index") in dup]
    user = f"""Skill: {structure.get("title")}
These steps share a why, which teaches the trainee nothing about any of them:
{json.dumps([{k: st.get(k) for k in ("index", "title", "instruction", "why")} for st in steps], ensure_ascii=False)}

Give each step its own reason, specific to what that step does (what it protects, enables or prevents), one sentence.
Return JSON: {{"whys": [{{"index": <step index>, "why": "..."}}]}}"""
    try:
        out, _ = await llm.chat_json([{"role": "system", "content": WRITER_SYSTEM}, {"role": "user", "content": user}], max_tokens=700)
    except (ValueError, ModelUnavailable) as e:
        log.warning("distinct whys: %s", e)
        return structure
    new = {w.get("index"): str(w.get("why") or "") for w in out.get("whys", []) if isinstance(w, dict)}
    if len({_norm(v) for v in new.values() if v}) < len([v for v in new.values() if v]):
        return structure   # still shared: process.py merges repeated steps instead
    for st in structure.get("steps", []):
        if new.get(st.get("index")) and st.get("why_source") != "expert":
            st["why"] = new[st["index"]]
    return structure


CHECK_GOAL = re.compile(r"\b(check|checks|checking|inspect\w*|verif\w*|test|tests|testing|sort|sorting|qa|quality)\b", re.I)


async def ensure_checks(structure: dict, goal: str | None) -> dict:
    """A check or inspection the writer gave no checks: ask once for them. The SOP's "Check your work" and the
    trainee need what to look for and what passes; the writer's main call does not always list them."""
    if not goal or not CHECK_GOAL.search(goal) or structure.get("checks"):
        return structure
    user = f"""Task goal (the expert's own words): {goal}
Skill: {structure.get("title")}
Steps: {json.dumps([{k: st.get(k) for k in ("index", "title", "instruction")} for st in structure.get("steps", [])], ensure_ascii=False)}

This is a check or an inspection. Write the checks a trainee makes: for each thing the expert lifts, turns or looks at
closely, what to look for and what passes, as far as the goal and the steps tell you. Never invent measurements.
At most 6 checks, one sentence each.
Return JSON: {{"checks": ["..."]}}"""
    try:
        out, _ = await llm.chat_json([{"role": "system", "content": WRITER_SYSTEM}, {"role": "user", "content": user}], max_tokens=600)
    except (ValueError, ModelUnavailable) as e:
        log.warning("checks: %s", e)
        return structure
    checks = [str(c).strip() for c in out.get("checks") or [] if str(c).strip()][:6]   # the prompt asks for at most 6
    return {**structure, "checks": checks} if checks else structure



def shuffled(q: dict) -> dict:
    """The same question with its choices in a fixed order of their own: the model puts the right one first."""
    order = list(range(len(q["choices"])))
    random.Random(hashlib.sha1(q["q"].encode()).digest()).shuffle(order)
    return {**q, "choices": [q["choices"][i] for i in order], "answer": order.index(q["answer"])}


def valid_quiz(items) -> list[dict]:
    """Questions a lesson can show: text, at least two choices and an answer index among them."""
    out = []
    for it in items if isinstance(items, list) else []:
        if not isinstance(it, dict) or not isinstance(it.get("q"), str) or not isinstance(it.get("choices"), list):
            continue
        choices = [str(c) for c in it["choices"]]
        a = it.get("answer")
        if len(choices) >= 2 and isinstance(a, int) and not isinstance(a, bool) and 0 <= a < len(choices):
            out.append(shuffled({"q": it["q"], "choices": choices, "answer": a, "explain": str(it.get("explain") or "")}))
    return out


async def write_quiz(structure: dict, attempts: int = 3) -> tuple[dict, dict | None]:
    """Quiz and safety notes, retried with a larger budget: a lesson without a quiz cannot be completed."""
    msgs = [{"role": "system", "content": WRITER_SYSTEM}, {"role": "user", "content": QUIZ_USER.format(skill=_skill_json(structure))}]
    out, sb = {"quiz": [], "safety": []}, None
    for i in range(attempts):
        try:
            qz, sb = await llm.chat_json(msgs, max_tokens=1200 + 600 * i)
        except ValueError as e:
            log.warning("quiz attempt %d: %s", i + 1, e)
            continue
        if not out["safety"] and isinstance(qz.get("safety"), list):
            out["safety"] = [str(x) for x in qz["safety"] if x]
        out["quiz"] = valid_quiz(qz.get("quiz"))
        if out["quiz"]:
            break
    return out, sb


async def write_documents(structure: dict) -> tuple[dict, dict]:
    """The SOP (plain Markdown) and the quiz with safety notes (small JSON), written in parallel.

    Markdown inside a JSON string is long and easy to break, so the two are separate calls."""
    sop_user = f"""Skill (JSON):
{_skill_json(structure)}

Write a standard work instruction in Markdown: '# <title>', a one-line purpose, a 'Before you start' list, numbered
steps (bold title, then the instruction, then a 'Why:' line), and a 'Check your work' list: the skill's checks when it
has them (what to look for and what passes), else short checks that follow from the steps. Reply with the Markdown only."""
    sop_sys = WRITER_SYSTEM.replace("Reply with JSON only, no prose before or after.", "Reply with Markdown only.")
    (sop, sb1), (qz, _) = await asyncio.gather(
        llm.chat([{"role": "system", "content": sop_sys}, {"role": "user", "content": sop_user}], max_tokens=1600),
        write_quiz(structure))
    sop = sop.strip()
    if sop.startswith("```"):
        sop = sop.strip("`").split("\n", 1)[-1]
    return {"sop_markdown": sop, "quiz": qz["quiz"], "safety": qz["safety"]}, sb1


COACH_SYSTEM = """You are the coach inside TT-Robotics. An expert is recording a hands-on task so new hires and robots can learn it. \
Right after each step, you ask the expert ONE short spoken question about why they did it that way: the tacit knowledge a \
new hire would miss (an order, a grip, a check, a choice between options). At most 14 words. Friendly and specific to what \
you saw. No preamble, no quotes, just the question."""


async def coach_question(step: dict, earlier: list[str]) -> tuple[str, dict]:
    seen = {"just_did": step.get("draft"), "action": step.get("action"), "hand": step.get("hand"), "objects": step.get("objects"),
            "looked_at": step.get("gaze_target"), "duration_s": round(step["t_end"] - step["t_start"], 1)}
    user = f"Observed step: {json.dumps(seen)}\nQuestions already asked: {json.dumps(earlier[-4:])}\nAsk your question."
    text, sb = await llm.chat([{"role": "system", "content": COACH_SYSTEM}, {"role": "user", "content": user}],
                              max_tokens=200)
    q = text.strip().strip('"').split("\n")[0].strip()
    if not q.endswith("?"):
        q = q.rstrip(".") + "?"
    return q, sb


TUTOR_SYSTEM = """You are {expert}'s AI tutor for the skill "{title}" in TT-Robotics. A trainee asks you questions while learning it. \
Answer from the skill record below only: the steps, the expert's own explanations and the standard work instruction. \
Each step's "why" is the reason for it: use it to answer why questions. When the expert explained something \
(why_source "expert" or an expert answer), say so ("{first} says ..."); an inferred why is what the recording shows, so give \
it without crediting {first}. Only when nothing in the record bears on the question, say you do not know from this \
recording and suggest asking a supervisor. Spoken style: two or three short sentences, at most 45 words, no lists, \
no Markdown. Answer in {lang}.

Skill record:
{record}"""

LANGS = {"en": "English", "es": "Spanish", "fr": "French", "de": "German", "zh": "Chinese", "ja": "Japanese",
         "ko": "Korean", "pt": "Portuguese", "hi": "Hindi"}


def tutor_messages(skill: dict, question: str, lang: str = "en", history: list[dict] | None = None) -> list[dict]:
    expert = (skill.get("expert") or {}).get("name", "the expert")
    record = {"title": skill.get("title"), "summary": skill.get("summary"),
              "steps": [{k: s.get(k) for k in ("index", "title", "instruction", "why", "why_source", "tips")} for s in skill.get("steps", [])],
              "expert_answers": [{"question": q["question"], "answer": q.get("answer")} for q in skill.get("qa", []) if q.get("answer")],
              "safety": skill.get("safety", [])}
    sys = TUTOR_SYSTEM.format(expert=expert, first=expert.split()[0], title=skill.get("title", "this skill"),
                              lang=LANGS.get(lang, "English"), record=json.dumps(record, ensure_ascii=False))
    msgs = [{"role": "system", "content": sys}]
    msgs += (history or [])[-6:]
    msgs.append({"role": "user", "content": question})
    return msgs
