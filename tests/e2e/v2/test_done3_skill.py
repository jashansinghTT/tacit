# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Done 3: a video becomes a skill from `tt tacit skill ingest`, with the real models: steps, why, SOP,
verification. (The same from New skill in the UI is `web/e2e/v2/new-skill.qa.ts`.)

The ingest itself runs once per session in the `ingested` fixture (conftest), shared with the robot flows.
"""
from __future__ import annotations

import difflib
import math
import re
import struct
import time

import pytest

import qa

pytestmark = [pytest.mark.done(3), pytest.mark.slow]

def _expert_name(sk: dict) -> str | None:
    e = sk.get("expert")
    return e if isinstance(e, str) else (e or {}).get("name")


def test_cli_ingest_makes_a_ready_skill(api, cli, ingested, rec):
    sid = ingested.skill_id
    rec.note(f"ingested {sid} through `{cli.via}` in {ingested.seconds:.0f} s")
    rec.timings.append({"step": f"{cli.via} skill ingest", "s": round(ingested.seconds, 1), "limit_s": 900,
                        "slow": ingested.seconds > 900})
    if ingested.proc is not None:
        rec.save("ingest.txt", ingested.proc)
        assert ingested.proc.stderr.strip(), "progress goes to stderr (stage rows), stdout keeps only the JSON"
    sk = api.get(f"/api/skills/{sid}").json()
    rec.save("skill.json", sk)
    assert sk["status"] == "ready", f"skill {sid} is {sk['status']}"

    steps = sk.get("steps") or []
    assert steps, "the skill has steps"
    # repeats merge into one step (app's writer), so count coverage, not steps: they span most of the clip
    duration = float((sk.get("source") or {}).get("duration") or 0)
    covered = sum(max(0.0, s["t_end"] - s["t_start"]) for s in steps)
    if duration:
        assert covered >= 0.5 * duration, f"steps cover {covered:.1f} s of a {duration:.1f} s clip"
    for s in steps:
        assert s.get("title", "").strip() and s.get("instruction", "").strip(), f"step {s.get('index')} has text"
        assert s.get("why", "").strip(), f"step {s.get('index')} has a why"
        assert s.get("why_source") in ("expert", "inferred"), s.get("why_source")
        assert 0 <= s["t_start"] < s["t_end"], f"step {s.get('index')} has a time range"
    assert len((sk.get("sop_markdown") or "").strip()) > 200, "an SOP was written"
    # Content, not only shape: a plant cannot use six steps called "Move left hand" with one why repeated.
    titles = [s["title"].strip().lower() for s in steps]
    whys = [s["why"].strip().lower() for s in steps]
    rec.save("content.json", {"titles": titles, "whys": whys, "summary": sk.get("summary")})
    assert len(set(titles)) >= 0.6 * len(titles), f"steps are distinct actions, not repeats: {titles}"
    assert len(set(whys)) >= 0.6 * len(whys), f"each step has its own why, not one repeated: {sorted(set(whys))}"
    if re.search(r"\b(check|inspect|verify)", sk.get("title", ""), re.I):
        assert re.search(r"^#+ .*check", sk.get("sop_markdown", ""), re.I | re.M), "an inspection's SOP says what to check"

    v = sk.get("verification") or {}
    assert v.get("status") in ("verified", "suspect"), f"verification ran: {v}"
    assert isinstance(v.get("score"), (int, float)), f"verification has a score: {v}"

    used = sk.get("models_used") or []
    rec.save("models_used.json", used)
    names = " ".join(str(m.get("model", "")).lower() for m in used)
    for needle in ("hamer", "gpt-oss"):
        assert needle in names, f"{needle} took part (real models, not fallbacks): {names}"
    off_chip = [m for m in used if m.get("backend") not in ("tt", "cache") and "mediapipe" not in str(m.get("model")).lower()]
    assert not off_chip, f"results that did not come from a Tenstorrent chip: {off_chip}"


def test_ingest_records_expert_and_consent(api, ingested, rec):
    if ingested.proc is None:
        pytest.skip("QA_SKILL_ID reuses a skill; the flags were checked when it was ingested")
    if ingested.missing_flags:
        qa.not_landed(f"`skill ingest {' '.join(ingested.missing_flags)}` (CONTRACT 4 grammar)")
    sk = api.get(f"/api/skills/{ingested.skill_id}").json()
    consent = sk.get("consent") or {}
    if "motion_data" not in consent:
        qa.not_landed("skill consent {motion_data, video, by, at} (CONTRACT 2b)")
    assert _expert_name(sk) == qa.EXPERT, f"--expert is kept: {sk.get('expert')}"
    assert consent["motion_data"] is True, f"--consent grants motion data: {consent}"
    assert consent.get("video") is False, "the video never leaves the box unless asked"


def test_skill_list_and_show_agree(cli, ingested, rec):
    p = cli.run(["skill", "list", "--json"], timeout=60)
    rec.save("skill_list.txt", p)
    rows = qa.json_stdout(p, "skill list --json")
    rows = rows if isinstance(rows, list) else rows.get("skills", [])
    assert ingested.skill_id in [r.get("id") for r in rows], f"the new skill is listed: {[r.get('id') for r in rows][:20]}"
    p = cli.run(["skill", "show", ingested.skill_id, "--json"], timeout=60)
    rec.save("skill_show.txt", p)
    shown = qa.json_stdout(p, "skill show --json")
    assert qa.find_id(shown, "sk") == ingested.skill_id, shown


def test_ingest_prints_the_next_step(ingested):
    """tt-cli style: the human output ends with where to look and what to run next (ttcli.md 3.4)."""
    if ingested.proc is None:
        pytest.skip("QA_SKILL_ID reuses a skill")
    err = ingested.proc.stderr
    assert ingested.skill_id in err, "stderr names the skill"
    assert "Next:" in err or "next:" in err.lower(), f"stderr says what to run next:\n{err[-600:]}"


def _wav(data: bytes) -> tuple[float, float]:
    """(seconds, RMS in dBFS) of a PCM16 or float32 WAV, read from its RIFF chunks."""
    assert data[:4] == b"RIFF" and data[8:12] == b"WAVE", "a WAV file"
    i, fmt, rate, ch, bits, pcm = 12, None, 0, 1, 16, b""
    while i + 8 <= len(data):
        cid, size = data[i:i + 4], struct.unpack("<I", data[i + 4:i + 8])[0]
        body = data[i + 8:i + 8 + size]
        if cid == b"fmt ":
            fmt, ch, rate, _, _, bits = struct.unpack("<HHIIHH", body[:16])
        elif cid == b"data":
            pcm = body
        i += 8 + size + (size & 1)
    width = bits // 8
    n = len(pcm) // width
    if fmt == 3 and width == 4:
        xs = struct.unpack(f"<{n}f", pcm[:n * 4])
    else:
        xs = [v / 32768.0 for v in struct.unpack(f"<{n}h", pcm[:n * 2])]
    rms = math.sqrt(sum(x * x for x in xs) / max(1, len(xs)))
    return n / ch / rate, 20 * math.log10(rms) if rms > 0 else -120.0


def _norm(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9']+", text.lower()))


def test_narration_is_speech_that_says_the_text(api, ingested, rec):
    """S2 Pro narration is speech of a plausible length that Whisper reads back as the same words (the lead asked:
    cli saw 's2pro compiled ... after trace capture; a parked trace may be corrupted')."""
    sid = ingested.skill_id
    deadline = time.monotonic() + 300
    while True:  # the first lines are voiced during processing, the rest in the background
        sk = api.get(f"/api/skills/{sid}").json()
        narration = sk.get("narration") or {}
        if len(narration) >= min(4, len(sk.get("steps") or []) + 1) or time.monotonic() > deadline:
            break
        time.sleep(5)
    assert narration, "the skill has narration"
    rows = []
    for key, line in list(narration.items())[:4]:
        wav = api.get(line["audio"]).content
        seconds, db = _wav(wav)
        words = len(_norm(line["text"]).split())
        heard = api.post("/api/speech/stt", files={"file": (f"{key}.wav", wav, "audio/wav")}).json()
        said = heard.get("text", "")
        sim = difflib.SequenceMatcher(None, _norm(line["text"]), _norm(said)).ratio()
        rows.append({"key": key, "text": line["text"], "seconds": round(seconds, 2), "words": words,
                     "words_per_s": round(words / seconds, 2) if seconds else None, "rms_dbfs": round(db, 1),
                     "whisper": said, "similarity": round(sim, 2), "served_by": heard.get("served_by")})
    rec.save("narration.json", rows)
    for r in rows:
        assert r["rms_dbfs"] > -45, f"{r['key']}: near silence ({r['rms_dbfs']} dBFS)"
        assert 1.0 <= r["words_per_s"] <= 4.5, f"{r['key']}: {r['words']} words in {r['seconds']} s is not speech pace"
        assert r["similarity"] >= 0.6, f"{r['key']}: Whisper heard {r['whisper']!r} for {r['text']!r} ({r['similarity']})"


SENTENCES = [
    "Pick up the bracket with your left hand.",
    "Torque the four bolts in a star pattern, then check each one again with the wrench.",
    "Place the finished part in the blue tray so the next station can find it without looking.",
]


@pytest.mark.parametrize("text", SENTENCES, ids=["short", "medium", "long"])
def test_s2pro_speech_round_trips_through_whisper(api, rec, text):
    """S2 Pro (chip 1) speaks the sentence; Whisper (chip 1) hears the same words back. Repeated calls must stay
    good: cli saw 'a parked trace may be corrupted' after the first request."""
    qa.models_or_skip(api)
    rows = []
    for attempt in range(2):
        # a new text each time: the app caches speech by text, and the point is two real S2 Pro calls
        say = text if attempt == 0 else text.replace(".", f", step {int(time.time()) % 90 + 10}.")
        t0 = time.perf_counter()
        r = api.post("/api/speech/tts", json={"text": say, "voice": "default", "lang": "en"})
        assert r.status_code == 200, f"tts: {r.status_code} {r.text[:300]}"
        meta = r.json()
        tts_s = time.perf_counter() - t0
        wav = api.get(meta["audio"]).content
        seconds, db = _wav(wav)
        heard = api.post("/api/speech/stt", files={"file": ("say.wav", wav, "audio/wav")}).json().get("text", "")
        sim = difflib.SequenceMatcher(None, _norm(say), _norm(heard)).ratio()
        words = len(_norm(say).split())
        rows.append({"attempt": attempt, "text": say, "seconds": round(seconds, 2), "words_per_s": round(words / seconds, 2) if seconds else None,
                     "rms_dbfs": round(db, 1), "tts_s": round(tts_s, 2), "whisper": heard, "similarity": round(sim, 2)})
    rec.save("round_trip.json", {"text": text, "rows": rows})
    for r in rows:
        if r["tts_s"] > 3 * r["seconds"]:
            rec.flag(f"slow: S2 Pro took {r['tts_s']} s for {r['seconds']} s of speech")
    for r in rows:
        assert r["rms_dbfs"] > -45, f"attempt {r['attempt']}: near silence ({r['rms_dbfs']} dBFS)"
        assert 1.0 <= r["words_per_s"] <= 4.5, f"attempt {r['attempt']}: {r['seconds']} s for {r['text']!r}"
        assert r["similarity"] >= 0.6, f"attempt {r['attempt']}: Whisper heard {r['whisper']!r} ({r['similarity']})"
