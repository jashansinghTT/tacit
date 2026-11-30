"""Done 3: a video becomes a skill from `tt tacit skill ingest`, with the real models: steps, why, SOP,
verification. (The same from New skill in the UI is `web/e2e/v2/new-skill.qa.ts`.)

The ingest itself runs once per session in the `ingested` fixture (conftest), shared with the robot flows.
"""
from __future__ import annotations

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
    assert len(steps) >= 3, f"at least 3 steps, got {len(steps)}"
    for s in steps:
        assert s.get("title", "").strip() and s.get("instruction", "").strip(), f"step {s.get('index')} has text"
        assert s.get("why", "").strip(), f"step {s.get('index')} has a why"
        assert s.get("why_source") in ("expert", "inferred"), s.get("why_source")
        assert 0 <= s["t_start"] < s["t_end"], f"step {s.get('index')} has a time range"
    assert len((sk.get("sop_markdown") or "").strip()) > 200, "an SOP was written"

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
    sk = api.get(f"/api/skills/{ingested.skill_id}").json()
    consent = sk.get("consent") or {}
    if "motion_data" not in consent:
        qa.not_landed("skill consent {motion_data, video, by, at} (CONTRACT 2b)")
    assert _expert_name(sk) == "QA Expert", f"--expert is kept: {sk.get('expert')}"
    assert consent["motion_data"] is True, f"--consent grants motion data: {consent}"
    assert consent.get("video") is False, "the video never leaves the box unless asked"


def test_skill_list_and_show_agree(cli, ingested, rec):
    p = cli.run(["skill", "list", "--json"], timeout=60)
    rec.save("skill_list.txt", p)
    rows = qa.json_stdout(p, "skill list --json")
    rows = rows if isinstance(rows, list) else rows.get("skills", [])
    ids = [r.get("id") for r in rows]
    if ingested.skill_id not in ids:
        p2 = cli.run(["skill", "list", "--json", "--all"], timeout=60)
        rows2 = qa.json_stdout(p2, "skill list --json --all") if p2.returncode == 0 else []
        rows2 = rows2 if isinstance(rows2, list) else rows2.get("skills", [])
        ids = [r.get("id") for r in rows2]
    assert ingested.skill_id in ids, f"the new skill is listed: {ids[:20]}"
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
