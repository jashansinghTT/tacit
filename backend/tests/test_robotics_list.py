# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt-robotics list` and GET /api/robotics/models (DEVSTACK-675, v3 D5) against a fake `tt` that answers with this
box's recorded catalog (`fixtures/tt-model-list-p300x2.json`); also `ui` and the top-level `logs`."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from tt_robotics import config
from tt_robotics.cli import app
from tt_robotics.robotics import api as robotics_api
from tt_robotics.robotics import catalog

FIXTURE = Path(__file__).parent / "fixtures" / "tt-model-list-p300x2.json"
ROW_KEYS = {"id", "name", "role", "hardware", "runs_here", "cached", "verified", "source", "size_gb", "command",
            "known_issue", "contract"}
STALLS = "stalls while loading and never reports ready"
runner = CliRunner()


class FakeTT:
    """A `tt` on disk: records each argv, prints the catalog it holds (or fails)."""

    def __init__(self, tmp: Path, monkeypatch):
        self.dir, self.log = tmp, tmp / "argv.jsonl"
        self.payload = json.loads(FIXTURE.read_text())
        self.fail = False
        exe = tmp / "tt"
        exe.write_text(f"#!{sys.executable}\n"
                       "import json, os, sys\n"
                       f"open({str(self.log)!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
                       f"if os.path.exists({str(tmp / 'fail')!r}):\n"
                       "    print('Hub unreachable', file=sys.stderr); sys.exit(3)\n"
                       f"d = json.load(open({str(tmp / 'payload.json')!r}))\n"
                       "if '--all' not in sys.argv:   # tt's own filter for this device: an 8-chip bundle does not run here\n"
                       "    d['models'] = [m for m in d['models'] if 'p150x8' not in (m.get('hardware') or [])]\n"
                       "print(json.dumps(d))\n")
        exe.chmod(0o755)
        monkeypatch.setenv("TT_ROBOTICS_TT", str(exe))
        self.write()

    def write(self) -> None:
        (self.dir / "payload.json").write_text(json.dumps(self.payload))
        (self.dir / "fail").unlink(missing_ok=True)
        if self.fail:
            (self.dir / "fail").write_text("1")

    def tag(self, model_id: str, tag: str | None) -> None:
        for r in self.payload["models"]:
            if r["name"] == model_id:
                r["pipeline_tag"] = tag
        self.write()

    @property
    def calls(self) -> list[list[str]]:
        return [json.loads(x) for x in self.log.read_text().splitlines()] if self.log.exists() else []


@pytest.fixture()
def tt(tmp_path, monkeypatch):
    monkeypatch.setenv("TT_ROBOTICS_HW", "p300x2")
    for f in (config.RUN_DIR / "cache").glob("tt-model-list-*.json"):
        f.unlink()
    catalog.tt_model_index().unlink(missing_ok=True)
    return FakeTT(tmp_path, monkeypatch)


def _sysfs(root: Path, boards: list[tuple[str, str]]) -> Path:
    for i, (card, serial) in enumerate(boards):
        d = root / f"tenstorrent!{i}"
        d.mkdir(parents=True)
        (d / "tt_card_type").write_text(card + "\n")
        (d / "tt_serial").write_text(serial + "\n")
    return root


# ------------------------------------------------------------------------------------------- device
def test_the_device_config_comes_from_sysfs_as_tt_would_name_it(tmp_path, monkeypatch):
    monkeypatch.delenv("TT_ROBOTICS_HW", raising=False)
    qb2 = _sysfs(tmp_path / "qb2", [("p300c", "A"), ("p300c", "A"), ("p300c", "B"), ("p300c", "B")])
    assert catalog.device_config(qb2) == "p300x2"                      # this box: two p300c boards, four chips
    assert catalog.device_config(_sysfs(tmp_path / "one", [("p150a", "X")])) == "p150"
    assert catalog.device_config(_sysfs(tmp_path / "mixed", [("p150a", "X"), ("n300", "Y")])) is None
    assert catalog.device_config(tmp_path / "none") is None
    monkeypatch.setenv("TT_ROBOTICS_HW", "P150x4")
    assert catalog.device_config(qb2) == "p150x4"


def test_tt_is_asked_for_this_device_so_it_does_not_run_its_own_detection(tt):
    catalog.list_models()
    assert tt.calls == [["model", "list", "--include-unverified", "--json", "--hw", "p300x2"]]
    catalog.list_models(all=True)
    assert tt.calls[-1] == ["model", "list", "--include-unverified", "--json", "--all"]


# --------------------------------------------------------------------------------------------- rows
def test_the_list_is_the_robot_policies_and_the_reference_app_s_perception_models(tt):
    for m in catalog.KNOWN_POLICIES:                            # what tt reports once it carries the Hub tag (v3 D18)
        tt.tag(m, "robotics")
    tt.tag("jashansinghTT/gpt-oss-20b-blackhole-fast", "text-generation")
    rows = catalog.list_models().models
    assert [(m.id, m.role) for m in rows] == [
        ("changh95/GR00T-N1.5-3B-p150", "policy"), ("changh95/GR00T-N1.6-3B-p150", "policy"),
        ("changh95/GR00T-N1.7-3B-p150", "policy"), ("changh95/RLDX-1-PT-IMG-p150", "policy"),
        ("changh95/RLDX-1-PT-p150", "policy"), ("changh95/xvla-base-p150", "policy"),
        ("changh95/hamer-p150", "perception"), ("changh95/gaze-lle-p150", "perception"), ("changh95/rf-detr-p150", "perception"),
        ("changh95/vggt-1b-p150", "perception"), ("jashansinghTT/cohost-speech-blackhole", "perception")]
    names = {m.id: m.name for m in rows}
    assert names["changh95/GR00T-N1.6-3B-p150"] == "GR00T N1.6 3B" and names["changh95/hamer-p150"] == "HaMeR"
    assert names["jashansinghTT/cohost-speech-blackhole"] == "Whisper large-v3 (Speech co-host)"
    # not robotics: the LLM, the LLM co-host and the catalog's own Whisper are in tt's listing, not in this one
    assert not {"jashansinghTT/gpt-oss-20b-blackhole-fast", "jashansinghTT/cohost-llm-blackhole", "whisper-large-v3"} & set(names)


def test_a_hub_robotics_tag_adds_a_policy_and_another_tag_keeps_a_known_id_out(tt):
    tt.payload["models"].append({"name": "someone/new-vla-p150", "source": "HuggingFace", "hardware": ["p150"], "verified": False,
                                 "cached": False, "pipeline_tag": "robotics"})
    tt.tag("changh95/xvla-base-p150", "image-to-text")       # the Hub says it is not a robot policy: believe the Hub
    tt.write()
    ids = [m.id for m in catalog.list_models().models if m.role == "policy"]
    assert "someone/new-vla-p150" in ids and "changh95/xvla-base-p150" not in ids


def test_a_tt_without_pipeline_tags_gets_the_known_ids_and_the_listing_says_so(tt):
    listing = catalog.list_models()                      # this box's tt reported no pipeline_tag (the fixture)
    assert [m.id for m in listing.models if m.role == "policy"] == sorted(catalog.KNOWN_POLICIES, key=str.lower)
    assert listing.by_id and listing.to_dict()["catalog"]["filter"] == "known ids"
    res = runner.invoke(app, ["list"], env={"COLUMNS": "200"})
    assert "This tt reports no pipeline_tag" in res.stderr


def test_once_tt_reports_pipeline_tag_the_filter_is_strict(tt):
    tt.tag("changh95/GR00T-N1.6-3B-p150", "robotics")    # the key on one row: tt reports it, so only the tag counts
    listing = catalog.list_models()
    assert [m.id for m in listing.models if m.role == "policy"] == ["changh95/GR00T-N1.6-3B-p150"]
    assert not listing.by_id and listing.to_dict()["catalog"]["filter"] == "pipeline_tag"


def test_an_installed_bundle_is_one_row_with_tt_s_data(tt):
    """675.4: the row carries tt's data for that model (one row, though tt lists the Hub and the local copy)."""
    rows = {m.id: m for m in catalog.list_models().models}
    raw = [r for r in tt.payload["models"] if r["name"] == "changh95/GR00T-N1.7-3B-p150"]
    assert len(raw) == 2 and {r["source"] for r in raw} == {"HuggingFace", "local"}
    g = rows["changh95/GR00T-N1.7-3B-p150"]
    assert g.cached is any(r["cached"] for r in raw) and g.verified is any(r["verified"] for r in raw)
    assert g.hardware == raw[0]["hardware"] and g.source == "HuggingFace"
    for model_id, row in rows.items():
        theirs = [r for r in tt.payload["models"] if r["name"] == model_id]
        assert row.verified == any(r["verified"] for r in theirs) and row.cached == any(r["cached"] for r in theirs), model_id
    assert rows["jashansinghTT/cohost-speech-blackhole"].verified is False


def test_cached_keeps_only_models_whose_weights_are_here(tt):
    rows = catalog.list_models(cached=True).models
    assert rows and all(m.cached for m in rows) and "changh95/GR00T-N1.5-3B-p150" not in {m.id for m in rows}


def test_all_marks_what_runs_on_this_box(tt):
    tt.tag("changh95/GR00T-N1.7-3B-p150", "robotics")
    tt.payload["models"].append({"name": "someone/big-vla-p150x8", "source": "HuggingFace", "hardware": ["p150x8"],
                                 "verified": False, "cached": False, "pipeline_tag": "robotics"})
    tt.write()
    every = {m.id: m.runs_here for m in catalog.list_models(all=True).models}
    assert every["changh95/GR00T-N1.7-3B-p150"] is True and every["someone/big-vla-p150x8"] is False
    assert "someone/big-vla-p150x8" not in {m.id for m in catalog.list_models().models}


# ---------------------------------------------------------------------------------------------- cache
def test_the_catalog_is_kept_for_a_while_and_refresh_reads_it_again(tt):
    catalog.list_models()
    catalog.list_models()
    assert len(tt.calls) == 1
    catalog.list_models(refresh=True)
    assert len(tt.calls) == 2


def test_reads_of_tt_at_the_same_time_each_keep_a_whole_copy(tt):
    """The Models page reads the catalog several times at once (its list, status's roles, the box's verified ids).
    Each read of tt wrote the same `.part` file and renamed it: one rename took the file from under the others, which
    raised FileNotFoundError, a 500 on GET /api/robotics/models (8 reads at once, 3 rounds: 7 of 24 failed). Each
    read now writes a temp file of its own; a reader of the copy always finds a whole one."""
    import threading
    copy = catalog._cache_file(catalog.tt_models()[1])
    n, rounds, errors, torn = 16, 3, [], []
    done = threading.Event()

    def refresh(start: threading.Barrier) -> None:
        start.wait()
        try:
            catalog.tt_models(refresh=True)
        except Exception as e:  # noqa: BLE001  (any failure is what this test is for)
            errors.append(e)

    def read() -> None:
        while not done.is_set():
            try:
                if not json.loads(copy.read_text())["payload"]["models"]:
                    torn.append("a copy without models")
            except (ValueError, KeyError, OSError) as e:
                torn.append(e)

    reader = threading.Thread(target=read)
    reader.start()
    for _ in range(rounds):
        start = threading.Barrier(n)
        threads = [threading.Thread(target=refresh, args=(start,)) for _ in range(n)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    done.set()
    reader.join()
    assert errors == [] and torn == []
    assert len(tt.calls) == 1 + n * rounds
    kept = json.loads(copy.read_text())
    assert kept["argv"][1:] == ["model", "list", "--include-unverified", "--json", "--hw", "p300x2"]
    assert kept["payload"]["models"] == [m for m in tt.payload["models"] if "p150x8" not in (m.get("hardware") or [])]
    assert not [p.name for p in copy.parent.iterdir() if p.name.endswith(".part")]   # no temp file left behind


def _xvla_now_cached(tt) -> None:
    """What tt reports once X-VLA's bundle and weights are on this box (a serve or a pull downloaded them)."""
    for r in tt.payload["models"]:
        if r["name"] == "changh95/xvla-base-p150":
            r["cached"] = True
    tt.write()


def _cached(model_id: str) -> bool:
    return next(m.cached for m in catalog.list_models().models if m.id == model_id)


def test_cached_is_read_again_once_tt_model_installed_something(tt):
    """tacit#7: after `tt robotics serve changh95/xvla-base-p150` downloaded it, `list` said CACHED no until --refresh
    or the copy expired. tt-model writes its install index on every pull, so a copy older than that is read again."""
    import os
    import time
    assert _cached("changh95/xvla-base-p150") is False
    _xvla_now_cached(tt)
    assert _cached("changh95/xvla-base-p150") is False and len(tt.calls) == 1     # nothing installed: the copy holds
    index = catalog.tt_model_index()
    index.parent.mkdir(parents=True, exist_ok=True)
    index.write_text('{"changh95/xvla-base-p150": {}}')                          # `tt model pull`, or a serve that pulled
    now = time.time()
    os.utime(index, (now, now))                                                  # after the copy was asked for
    assert _cached("changh95/xvla-base-p150") is True and len(tt.calls) == 2
    assert _cached("changh95/xvla-base-p150") is True and len(tt.calls) == 2     # then the new copy holds again


def test_a_serve_here_has_the_next_list_read_tt_again(tt, monkeypatch):
    """tacit#7, when the index did not move (the bundle was installed before, only its weights came now): a serve
    through TT-Robotics marks the copy, and the next list reads tt again; `roles` still reads the marked copy."""
    from tt_robotics.robotics import serving
    monkeypatch.setattr(serving, "running_container", lambda model, container=None: None)
    assert _cached("changh95/xvla-base-p150") is False
    _xvla_now_cached(tt)
    assert runner.invoke(app, ["serve", "changh95/xvla-base-p150", "--dry-run"]).exit_code == 0
    assert _cached("changh95/xvla-base-p150") is False                          # a dry run downloads nothing
    res = runner.invoke(app, ["serve", "changh95/xvla-base-p150", "--yes"])
    assert res.exit_code == 0, res.stderr
    assert catalog.roles(fetch=False)["changh95/xvla-base-p150"] == "policy"
    lists = len([c for c in tt.calls if c[:2] == ["model", "list"]])
    assert _cached("changh95/xvla-base-p150") is True
    assert len([c for c in tt.calls if c[:2] == ["model", "list"]]) == lists + 1


def test_when_tt_fails_an_older_copy_is_used_and_marked_stale(tt, monkeypatch):
    catalog.list_models()
    tt.fail = True
    tt.write()
    listing = catalog.list_models(refresh=True)
    assert listing.stale and "exited 3" in listing.error and "Hub unreachable" in listing.error and listing.models
    assert listing.to_dict()["catalog"]["stale"] is True


def test_when_tt_fails_with_no_copy_it_is_a_failure_card(tt):
    tt.fail = True
    tt.write()
    res = runner.invoke(app, ["list", "--json"], env={"COLUMNS": "200"})
    assert res.exit_code == 1
    err = json.loads(res.stdout)["error"]
    assert err["cause"] == "Cannot read tt's model catalog" and err["evidence"] == "Hub unreachable"
    assert "Run it yourself: tt model list --include-unverified --json --hw p300x2" in res.stderr


# ------------------------------------------------------------------------------------------------ CLI
def test_list_json_is_the_listing_and_nothing_else_on_stdout(tt):
    res = runner.invoke(app, ["list", "--json"], env={"COLUMNS": "200"})
    assert res.exit_code == 0, res.stderr
    out = json.loads(res.stdout)
    assert set(out) == {"models", "catalog"} and all(set(m) == ROW_KEYS for m in out["models"])
    assert out["catalog"]["device"] == "p300x2" and out["catalog"]["command"] == "tt model list --include-unverified --json --hw p300x2"
    g = next(m for m in out["models"] if m["id"] == "changh95/GR00T-N1.6-3B-p150")
    assert g == {"id": "changh95/GR00T-N1.6-3B-p150", "name": "GR00T N1.6 3B", "role": "policy", "hardware": ["p150"],
                 "runs_here": True, "cached": False, "verified": True, "source": "HuggingFace", "size_gb": None,
                 "command": "tt robotics serve changh95/GR00T-N1.6-3B-p150", "known_issue": STALLS, "contract": "yes"}
    assert next(m for m in out["models"] if m["id"] == "changh95/xvla-base-p150")["known_issue"] is None


def test_list_table_marks_verified_and_unverified_differently_and_says_where_it_came_from(tt):
    res = runner.invoke(app, ["list"], env={"COLUMNS": "200"})
    assert res.exit_code == 0, res.stderr
    lines = res.stdout.splitlines()
    assert lines[0].split() == ["MODEL", "NAME", "ROLE", "HARDWARE", "CACHED", "VERIFIED", "CONTRACT"]
    speech = next(ln for ln in lines if ln.startswith("jashansinghTT/cohost-speech-blackhole"))
    xvla = next(ln for ln in lines if ln.startswith("changh95/xvla-base-p150"))
    assert speech.rstrip(" -").endswith("unverified") and xvla.removesuffix("adapter").rstrip().endswith("✓ verified")
    assert "asks for confirmation before it serves" in res.stderr and "→ Serve one: tt-robotics serve MODEL" in res.stderr
    assert "From tt model list --include-unverified --json --hw p300x2" in res.stderr


def test_the_gr00t_bundles_are_marked_never_ready_on_a_quietbox_2_and_the_note_names_one_that_is(tt):
    """tacit#6, Nate #3: the GR00T bundles are verified, but on a QuietBox 2 (p300x2) they stall while loading and never
    report ready; `list` showed them like any verified bundle. There they are marked, and the note says why and
    which policy to serve instead."""
    res = runner.invoke(app, ["list"], env={"COLUMNS": "200", "TT_ROBOTICS_FRONTEND": "tt"})
    assert res.exit_code == 0, res.stderr
    rows = {ln.split()[0]: ln.rsplit("  ", 1)[0].rstrip() for ln in res.stdout.splitlines()[1:]}   # up to VERIFIED
    for v in ("1.5", "1.6", "1.7"):
        assert rows[f"changh95/GR00T-N{v}-3B-p150"].endswith("! never ready")
    assert rows["changh95/xvla-base-p150"].endswith("✓ verified") and rows["changh95/RLDX-1-PT-p150"].endswith("✓ verified")
    assert ("! never ready: GR00T N1.5 3B, GR00T N1.6 3B and GR00T N1.7 3B are verified, but on this box (p300x2) they "
            "stall while loading and never report ready. A policy that does: tt robotics serve changh95/xvla-base-p150"
            ) in " ".join(res.stderr.split())


@pytest.mark.parametrize("cols", [110, 100, 80])
def test_the_notes_under_the_table_wrap_between_words_at_the_terminal_s_width(tt, cols):
    """e2e-new-4: the never-ready note was printed as one line wider than the terminal, so at 110 columns the terminal
    broke it mid-word ("they stal|l while loading"). It is wrapped like a card's text: no line is wider than the
    terminal, the later lines hang two spaces under the text, and read back it is the same sentence, every word whole.
    The command it names is never split across lines (at 100 columns it would be), so it can be copied."""
    res = runner.invoke(app, ["list"], env={"COLUMNS": str(cols), "TT_ROBOTICS_FRONTEND": "tt"})
    assert res.exit_code == 0, res.stderr
    lines = res.stderr.splitlines()
    assert [ln for ln in lines if len(ln) > cols] == []
    start = next(i for i, ln in enumerate(lines) if ln.startswith("! never ready: "))
    note = [lines[start]]
    for ln in lines[start + 1:]:
        if not (ln.startswith("  ") and ln[2] != " "):
            break
        note.append(ln)
    assert len(note) > 1
    assert " ".join(ln.strip() for ln in note) == (
        "! never ready: GR00T N1.5 3B, GR00T N1.6 3B and GR00T N1.7 3B are verified, but on this box (p300x2) they "
        "stall while loading and never report ready. A policy that does: tt robotics serve changh95/xvla-base-p150")
    assert any(ln.strip().endswith("tt robotics serve changh95/xvla-base-p150") for ln in note)
    said = " ".join(res.stderr.split())                                          # the notes after it are whole too
    assert "From tt model list --include-unverified --json --hw p300x2, read just now (--refresh reads it again)." in said
    assert any("tt model list --include-unverified --json --hw p300x2" in ln for ln in lines)


def test_on_another_board_nothing_is_marked(tt, monkeypatch):
    """The mark is for the board it was seen on: on a p150 box the GR00T rows read verified, and the JSON says no issue."""
    monkeypatch.setenv("TT_ROBOTICS_HW", "p150")
    res = runner.invoke(app, ["list"], env={"COLUMNS": "200"})
    assert "never ready" not in res.stdout + res.stderr
    assert all(m.known_issue is None for m in catalog.list_models().models)
    assert catalog.example_policy() == catalog.EXAMPLE_POLICY == "changh95/xvla-base-p150"


def test_the_example_policy_is_one_with_no_known_issue_on_this_board(monkeypatch):
    monkeypatch.setitem(catalog.KNOWN_ISSUES, "p150", {"changh95/xvla-base-p150": "stalls"})
    assert catalog.example_policy("p300x2") == "changh95/xvla-base-p150"
    assert catalog.example_policy("p150") == "changh95/GR00T-N1.5-3B-p150"     # the first known one that does not stall


def test_list_says_which_policies_follow_the_policy_server_contract(tt):
    """Nate's QB2 test, finding 4: RLDX-1-PT was listed as a verified policy, served, then `check` and `bench`
    could not talk to it. `list` says, per policy, whether spec, check and bench can (CONTRACT)."""
    rows = {m.id: m.contract for m in catalog.list_models().models}
    assert rows["changh95/GR00T-N1.7-3B-p150"] == "yes" and rows["changh95/xvla-base-p150"] == "adapter"
    assert rows["changh95/RLDX-1-PT-p150"] == "no" and rows["changh95/RLDX-1-PT-IMG-p150"] == "no"
    assert rows["changh95/hamer-p150"] is None                  # a perception model is not a policy
    tt.payload["models"].append({**next(r for r in tt.payload["models"] if r["name"] == "changh95/xvla-base-p150"),
                                 "name": "someone/new-policy-p150", "verified": False})
    tt.write()
    for m in catalog.KNOWN_POLICIES + ("someone/new-policy-p150",):
        tt.tag(m, "robotics")
    rows = {m.id: m.contract for m in catalog.list_models(refresh=True).models}
    assert rows["someone/new-policy-p150"] == "unknown"
    res = runner.invoke(app, ["list"], env={"COLUMNS": "200"})
    rldx = next(ln for ln in res.stdout.splitlines() if ln.startswith("changh95/RLDX-1-PT-p150"))
    assert rldx.split()[-1] == "no" and "CONTRACT: can spec, check and bench test it" in res.stderr


def test_under_tt_the_next_step_names_tt_robotics(tt):
    res = runner.invoke(app, ["list"], env={"COLUMNS": "200", "TT_ROBOTICS_FRONTEND": "tt"})
    assert "→ Serve one: tt robotics serve MODEL" in res.stderr


# ------------------------------------------------------------------------------------------------ API
def test_the_api_returns_what_list_json_prints(tt):
    api = FastAPI()
    for r in robotics_api.routers():
        api.include_router(r)
    c = TestClient(api)
    got = c.get("/api/robotics/models").json()
    cli = json.loads(runner.invoke(app, ["list", "--json"]).stdout)
    assert got["models"] == cli["models"] and got["catalog"]["command"] == cli["catalog"]["command"]
    assert [m["id"] for m in c.get("/api/robotics/models", params={"cached": "true"}).json()["models"]] == \
        [m["id"] for m in cli["models"] if m["cached"]]


def test_the_api_says_what_failed_when_tt_cannot_be_read(tt):
    tt.fail = True
    tt.write()
    api = FastAPI()
    api.include_router(robotics_api.router)
    r = TestClient(api).get("/api/robotics/models")
    assert r.status_code == 502 and r.json()["error"]["code"] == "catalog_unavailable"
    assert r.json()["error"]["detail"]["next_step"] == "tt model list --include-unverified --json --hw p300x2"


def test_the_app_serves_the_robotics_routes():
    from tt_robotics.app import app as real
    assert "/api/robotics/models" in real.openapi()["paths"]
