# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The policy-server contract and what reads it: spec, check (DEVSTACK-681, 682, 683).

Device-free: the four Hub bundles are their recorded (or derived) responses in tests/fixtures/policy/, a live
server is a small fixture server on 127.0.0.1, and the CPU reference server is the sim's own.
"""
from __future__ import annotations

import base64
import copy
import io
import json
import re
import shutil
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from tt_robotics.cli import app
from tt_robotics.robotics.policy import check, contract
from tt_robotics.robotics.policy.client import connect
from tt_robotics.robotics.policy.spec import describe
from typer.testing import CliRunner

REPO = Path(__file__).resolve().parents[2]
FIX = REPO / "tests" / "fixtures" / "policy"
BUNDLES = sorted(p.name for p in FIX.iterdir() if p.is_dir())
runner = CliRunner()


def _png(w: int, h: int) -> str:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (w, h), (10, 20, 30)).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def _doc(bundle: str, name: str) -> dict:
    return json.loads((FIX / bundle / f"{name}.json").read_text())


# ------------------------------------------------------------------------------------------------ the contract

def test_the_json_schemas_are_generated_from_the_contract():
    for kind in contract.MODELS:
        path = REPO / "schemas" / "policy-server" / f"{kind}.schema.json"
        assert path.read_text() == contract.schema_text(kind), f"{path.name} is stale: run the contract module --write"
    assert contract.main([]) == 0


def test_the_fixtures_cover_the_four_hub_bundles_and_say_where_they_come_from():
    assert BUNDLES == ["GR00T-N1.5-3B-p150", "GR00T-N1.6-3B-p150", "GR00T-N1.7-3B-p150", "xvla-base-p150"]
    for b in BUNDLES:
        src = json.loads((FIX / b / "source.json").read_text())
        assert src["bundle"] == f"changh95/{b}" and re.fullmatch(r"[0-9a-f]{40}", src["revision"])
        assert src["source"] in ("derived", "recorded") and src["how"]


@pytest.mark.parametrize("bundle", BUNDLES)
def test_every_bundle_passes_the_device_free_contract_check(bundle):
    c = connect(recorded=FIX / bundle)
    r = check.run(c)
    assert r.ok, r.errors
    assert r.sent and r.shape_ok and r.finite and r.curl is None
    assert r.contract == ("reduced" if bundle.startswith("xvla") else "full")
    if bundle.startswith("GR00T"):                      # the demo ships its expected output
        assert r.matches_expected and r.pcc_min == 0.999 and r.pcc >= 0.999
        assert r.timing_ms["device"] == _doc(bundle, "predict")["timing_ms"]["device"]
    else:                                               # X-VLA: no /demo, so nothing to compare with
        assert r.matches_expected is None
        assert r.timing_ms["device"] == _doc(bundle, "predict")["timing_ms"]["inference"]


@pytest.mark.parametrize("bundle", [b for b in BUNDLES if b.startswith("GR00T")])
def test_gr00t_answers_follow_the_contract_without_an_adapter(bundle):
    for kind in ("health", "info", "demo"):
        assert contract.validate(kind, _doc(bundle, kind)) == []
    assert contract.validate("predict-response", _doc(bundle, "predict")) == []
    assert contract.validate("predict-request", _doc(bundle, "demo")["request"]) == []


def test_xvla_does_not_follow_the_contract_by_itself():
    errors = contract.validate("info", _doc("xvla-base-p150", "info"))
    assert [e.field for e in errors] == ["inputs"]
    assert {e.field for e in contract.validate("predict-response", _doc("xvla-base-p150", "predict"))} >= {
        "actions", "action_horizon"}


def test_a_contract_violation_is_named_by_field():
    info = _doc("GR00T-N1.7-3B-p150", "info")
    del info["inputs"]["action_horizon"]
    info["inputs"]["state_groups"]["joint_position"] = 0
    fields = {e.field: e.problem for e in contract.validate("info", info)}
    assert fields["inputs.action_horizon"] == "missing"
    assert "inputs.state_groups.joint_position" in fields
    bad = copy.deepcopy(_doc("GR00T-N1.7-3B-p150", "info"))
    bad["inputs"]["video_delta_indices"] = [0]
    assert any("video_delta_indices" in e.problem for e in contract.validate("info", bad))


def test_an_answer_of_the_wrong_shape_fails_naming_the_group():
    inputs = contract.Info.model_validate(_doc("GR00T-N1.7-3B-p150", "info")).inputs
    ans = _doc("GR00T-N1.7-3B-p150", "predict")
    ans["actions"]["joint_position"] = [row[:6] for row in ans["actions"]["joint_position"]]
    ans["actions"]["eef_9d"] = ans["actions"]["eef_9d"][:39]
    ans["actions"]["gripper_position"][0] = [float("nan")]
    errors, shapes, finite = check.check_answer(ans, inputs)
    got = {e.field: (e.problem, e.got) for e in errors}
    assert got["actions.joint_position"] == ("wrong shape", "40 x 6")
    assert got["actions.eef_9d"] == ("wrong shape", "39 x 9")
    assert got["actions.gripper_position"][0] == check.NON_FINITE and not finite
    assert shapes["eef_9d"] == [39, 9]


# ------------------------------------------------------------------------------------------------ spec

@pytest.mark.parametrize("bundle, cameras, frames, offsets, horizon, groups", [
    ("GR00T-N1.5-3B-p150", ["ego_view"], 1, [0], 16, ["left_arm", "right_arm", "left_hand", "right_hand"]),
    ("GR00T-N1.6-3B-p150", ["ego_view_bg_crop_pad_res256_freq20"], 1, [0], 16,
     ["left_arm", "right_arm", "left_hand", "right_hand", "waist"]),
    ("GR00T-N1.7-3B-p150", ["exterior_image_1_left", "wrist_image_left"], 2, [-15, 0], 40,
     ["eef_9d", "gripper_position", "joint_position"]),
])
def test_spec_reads_each_gr00t_version_from_its_info(bundle, cameras, frames, offsets, horizon, groups):
    s = describe(connect(recorded=FIX / bundle).info(), url="recorded")
    assert [c.name for c in s.cameras] == cameras
    assert {c.frames for c in s.cameras} == {frames} and s.cameras[0].offsets_steps == offsets
    assert s.horizon == horizon and [a.name for a in s.actions] == groups
    assert s.contract == "full" and s.instruction["max_chars"] == 2000


def test_spec_of_n17_gives_sizes_widths_and_the_token_budget():
    s = describe(connect(recorded=FIX / "GR00T-N1.7-3B-p150").info())
    cam = s.cameras[0]
    assert cam.canonical_wh == [320, 180] and "1.686-1.814" in cam.size and "64-4096" in cam.size
    assert {g.name: g.width for g in s.state} == {"eef_9d": 9, "gripper_position": 1, "joint_position": 7}
    assert {g.name: g.width for g in s.actions} == {"eef_9d": 9, "gripper_position": 1, "joint_position": 7}
    assert s.instruction == {"max_chars": 2000, "token_budget": 51}
    assert any(n.startswith("actions: ") and "DROID" in n for n in s.notes)


def test_xvla_through_the_adapter_is_reduced_and_says_so():
    c = connect(recorded=FIX / "xvla-base-p150")
    s = describe(c.info(), contract=c.contract)
    assert s.contract == "reduced"
    assert [x.name for x in s.cameras] == ["image", "image2", "image3"]
    assert [(g.name, g.width) for g in s.state] == [("state", 8)]
    assert [(g.name, g.width) for g in s.actions] == [("actions", 20)] and s.horizon == 30
    assert any("adapter" in n for n in s.notes) and any("raw model-space" in n for n in s.notes)
    wire = c.wire(c.demo().request.model_dump())
    assert len(wire["images"]) == 3 and wire["state"] == [0.0] * 8 and wire["instruction"] == "push the T"


def test_the_library_has_no_per_model_code():
    """681.4 / 682.4: inputs, outputs and timing are read from the contract; X-VLA's adapter is the one exception."""
    import ast

    lib = REPO / "backend" / "tt_robotics" / "robotics" / "policy"
    for f in lib.glob("*.py"):
        if f.name == "adapter.py":
            continue
        tree = ast.parse(f.read_text())
        docs = {id(n.body[0].value) for n in ast.walk(tree)
                if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef)) and ast.get_docstring(n) is not None}
        docs |= {id(k.value) for n in ast.walk(tree) if isinstance(n, ast.Call) for k in n.keywords
                 if k.arg == "description"}                     # schema prose, not logic
        words = [n.id for n in ast.walk(tree) if isinstance(n, ast.Name)]
        words += [n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)]
        words += [n.value for n in ast.walk(tree)
                  if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]
        code = " ".join(words).lower()
        for token in ("gr00t", "droid", "n15", "n16", "n17", "n1.", "eef_9d", "ego_view", "xvla", "x-vla"):
            assert token not in code, f"{f.name} names {token} in its code"


# ------------------------------------------------------------------------------------------------ observations

@pytest.fixture()
def n17():
    return contract.Info.model_validate(_doc("GR00T-N1.7-3B-p150", "info")).inputs, _doc("GR00T-N1.7-3B-p150", "demo")["request"]


def test_the_demo_request_fits_its_own_info(n17):
    inputs, req = n17
    assert contract.validate_observation(req, inputs) == []


def test_a_missing_camera_is_named(n17):
    inputs, req = n17
    del req["images"]["wrist_image_left"]
    (e,) = contract.validate_observation(req, inputs)
    assert (e.field, e.problem) == ("images.wrist_image_left", "missing camera")


def test_a_wrong_frame_size_is_named(n17):
    inputs, req = n17
    req["images"]["exterior_image_1_left"][1] = _png(256, 256)
    errors = contract.validate_observation(req, inputs)
    got = {(e.field, e.problem) for e in errors}
    assert ("images.exterior_image_1_left[1]", "wrong frame size") in got
    assert ("images.exterior_image_1_left", "frames differ in size") in got
    assert next(e for e in errors if e.problem == "wrong frame size").got == "256x256"


def test_a_wrong_state_width_and_frame_count_are_named(n17):
    inputs, req = n17
    req["state"]["joint_position"] = [[0.0] * 6]
    req["images"]["wrist_image_left"] = req["images"]["wrist_image_left"][:1]
    req["state"]["base"] = [1.0]
    req["instruction"] = " "
    got = {e.field: (e.problem, e.expected, e.got) for e in contract.validate_observation(req, inputs)}
    assert got["state.joint_position"] == ("wrong state width", 7, 6)
    assert got["images.wrist_image_left"] == ("wrong number of frames", 2, 1)
    assert got["state.base"][0] == "unexpected state group"
    assert got["instruction"][0] == "missing instruction"


def test_a_server_refusal_is_mapped_to_the_field_it_names(n17):
    inputs, _ = n17
    detail = {"errors": ["state 'joint_position' must be (1, 7), got (1, 6)",
                         "camera 'wrist_image_left': 1 frame(s) given, 2 required"]}
    assert contract.fields_in(detail, inputs) == ["images.wrist_image_left", "state.joint_position"]
    assert contract.fields_in("images[exterior_image_1_left]: cannot decode PNG/JPEG", inputs) == [
        "images.exterior_image_1_left"]
    assert contract.fields_in("internal error", inputs) == []


# ------------------------------------------------------------------------------------------------ a live server

class _Fixture(BaseHTTPRequestHandler):
    """Serves one bundle's recording; `refuse` makes /predict answer 400 like GR00T does for a bad state."""

    def log_message(self, *a):
        pass

    def _send(self, code: int, doc) -> None:
        data = json.dumps(doc).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):  # noqa: N802
        f = self.server.dir / f"{self.path.strip('/')}.json"
        self._send(200, json.loads(f.read_text())) if f.is_file() else self._send(404, {"detail": "Not Found"})

    def do_POST(self):  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.bodies.append(body)
        if self.server.refuse:
            self._send(400, {"detail": {"errors": [self.server.refuse]}})
        else:
            self._send(200, json.loads((self.server.dir / "predict.json").read_text()))


@pytest.fixture()
def live():
    servers = []

    def start(bundle: str, refuse: str | None = None):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), _Fixture)
        srv.dir, srv.refuse, srv.bodies = FIX / bundle, refuse, []
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
        return srv, f"http://127.0.0.1:{srv.server_address[1]}"

    yield start
    for s in servers:
        s.shutdown()
        s.server_close()


def test_check_a_live_server_and_paste_its_curl(live, tmp_path):
    srv, url = live("GR00T-N1.6-3B-p150")
    res = runner.invoke(app, ["check", url, "--print", "--json"])
    assert res.exit_code == 0, res.output
    out = json.loads(res.stdout)
    assert out["ok"] and out["matches_expected"] and out["timing_ms"]["client"] > 0
    assert out["curl"] in res.stderr and Path(out["payload"]).is_file()
    assert json.loads(Path(out["payload"]).read_text()) == srv.bodies[0]
    if shutil.which("curl"):
        pasted = subprocess.run(out["curl"], shell=True, capture_output=True, text=True, timeout=10, check=False)
        assert pasted.returncode == 0 and json.loads(pasted.stdout)["action_horizon"] == 16
        assert srv.bodies[1] == srv.bodies[0]


def test_record_then_check_the_recording(live, tmp_path):
    _, url = live("GR00T-N1.7-3B-p150")
    res = runner.invoke(app, ["check", url, "--record", str(tmp_path / "rec")])
    assert res.exit_code == 0, res.output
    assert sorted(p.name for p in (tmp_path / "rec").iterdir()) == ["demo.json", "health.json", "info.json",
                                                                    "predict.json"]
    res = runner.invoke(app, ["check", "--recorded", str(tmp_path / "rec"), "--json"])
    assert res.exit_code == 0 and json.loads(res.stdout)["ok"]


def test_a_refusal_fails_naming_the_field(live):
    _, url = live("GR00T-N1.7-3B-p150", refuse="state 'joint_position' must be (1, 7), got (1, 6)")
    res = runner.invoke(app, ["check", url, "--json"])
    out = json.loads(res.stdout)
    assert res.exit_code == 1 and not out["ok"] and out["sent"]
    assert out["errors"][0]["field"] == "state.joint_position" and "HTTP 400" in out["errors"][0]["problem"]


def test_a_refusal_naming_several_fields_carries_the_server_s_words_once(live):
    """Nate's QB2 test, finding 4: one long refusal was printed once per field it named (seven times)."""
    _, url = live("GR00T-N1.7-3B-p150", refuse="state 'joint_position' (1, 6) and 'eef_9d' (1, 8) are wrong")
    out = json.loads(runner.invoke(app, ["check", url, "--json"]).stdout)
    assert [e["field"] for e in out["errors"]] == ["state.joint_position", "state.eef_9d"]
    assert out["errors"][0]["got"] and out["errors"][1]["got"] is None


class _OwnSchema(_Fixture):
    """A server whose /info follows the contract but whose /demo and /predict use its own field names (`video`,
    `language`), refusing the contract's request with FastAPI's 422, as RLDX-1-PT's did on the QB2."""

    def do_POST(self):  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.bodies.append(body)
        if "video" in body:
            return self._send(200, json.loads((self.server.dir / "predict.json").read_text()))
        self._send(422, {"detail": [{"type": "missing", "loc": ["body", "video"], "msg": "Field required"},
                                    {"type": "missing", "loc": ["body", "language"], "msg": "Field required"},
                                    {"type": "extra_forbidden", "loc": ["body", "images"], "msg": "Extra inputs"},
                                    {"type": "extra_forbidden", "loc": ["body", "instruction"], "msg": "Extra inputs"}]})


@pytest.fixture()
def own_schema(tmp_path):
    rec = tmp_path / "own-schema"
    shutil.copytree(FIX / "GR00T-N1.7-3B-p150", rec)
    demo = json.loads((rec / "demo.json").read_text())
    req = demo["request"]
    demo["request"] = {"video": req.pop("images"), "language": req.pop("instruction"), **req}
    (rec / "demo.json").write_text(json.dumps(demo))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _OwnSchema)
    srv.dir, srv.refuse, srv.bodies = rec, None, []
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv, f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def test_a_server_off_the_contract_gets_one_card_from_check_and_bench(own_schema, box, tmp_path):
    """Nate's QB2 test, finding 4: RLDX-1-PT served and `spec` worked, then `check` printed "demo.request.images
    missing; demo.request.instruction missing", `bench` ended in a ContractError traceback, and `check -o` with the
    contract's request got HTTP 422. Each now says, in one card, that the server does not follow the contract."""
    srv, url = own_schema
    assert runner.invoke(app, ["spec", url]).exit_code == 0           # its /info does follow it
    (tmp_path / "obs.json").write_text(json.dumps(_doc("GR00T-N1.7-3B-p150", "demo")["request"]))
    for argv in (["check", url], ["bench", url, "-n", "2"], ["check", url, "-o", str(tmp_path / "obs.json")],
                 ["bench", url, "-n", "2", "-o", str(tmp_path / "obs.json")]):
        res = runner.invoke(app, argv + ["--json"])
        assert res.exit_code == 1 and isinstance(res.exception, SystemExit), (argv, res.exception)
        err = json.loads(res.stdout)["error"]
        assert err["cause"] == "GR00T-N1.7-3B-p150 does not follow the policy-server contract", (argv, err)
        assert "spec reads it" in err["consequence"]
        assert err["actions"][0]["label"].startswith("What a policy server must answer: https://github.com/")
        if "-o" in argv:
            assert err["detail"] == ("/predict: takes its own request format, not the contract's (HTTP 422): "
                                     "it wants video, language; it refuses images, instruction"), err["detail"]
        else:
            assert err["detail"] == "demo.request.images: missing\ndemo.request.instruction: missing", err["detail"]
        res = runner.invoke(app, argv)
        assert res.stderr.count("does not follow the policy-server contract") == 1 and "Traceback" not in res.output
        assert "✗ demo.request" not in res.stdout                     # the card, not the field list besides it


def test_a_served_bundle_off_the_contract_points_at_its_model_card(own_schema, box):
    _, url = own_schema
    box += _rows(("rldx-1-pt-p150", "changh95/RLDX-1-PT-p150", "policy", url))
    box[0].bundle = "changh95/RLDX-1-PT-p150"
    err = json.loads(runner.invoke(app, ["check", "rldx-1-pt-p150", "--json"]).stdout)["error"]
    assert "Its own request format, on its model card: https://huggingface.co/changh95/RLDX-1-PT-p150" in [
        a["label"] for a in err["actions"]]


def test_a_wrong_observation_is_not_sent(live, tmp_path):
    srv, url = live("GR00T-N1.7-3B-p150")
    req = _doc("GR00T-N1.7-3B-p150", "demo")["request"]
    del req["images"]["wrist_image_left"]
    (tmp_path / "obs.json").write_text(json.dumps(req))
    res = runner.invoke(app, ["check", url, "--observation", str(tmp_path / "obs.json")])
    assert res.exit_code == 1 and srv.bodies == []
    assert "images.wrist_image_left" in res.stdout and "missing camera" in res.stdout


def test_xvla_live_goes_out_in_its_own_shape(live):
    srv, url = live("xvla-base-p150")
    res = runner.invoke(app, ["check", url, "--json"])
    assert res.exit_code == 0, res.output
    body = srv.bodies[0]
    assert isinstance(body["images"], list) and len(body["images"]) == 3 and body["state"] == [0.0] * 8
    assert json.loads(res.stdout)["contract"] == "reduced"


def _bullets(lines: list[str], hang: int = 4) -> list[str]:
    """The `  · ` notes in printed lines, each read back as one line: a note's later lines hang `hang` spaces in."""
    notes: list[str] = []
    for ln in lines:
        if ln.startswith("  · "):
            notes.append(ln[4:])
        elif notes and ln.startswith(" " * hang) and ln[hang] != " " and not ln.lstrip().startswith(("·", "payload")):
            notes[-1] += " " + ln.strip()
    return notes


@pytest.mark.parametrize("cols", [110, 80])
def test_the_notes_of_spec_check_and_bench_wrap_between_words_at_the_terminal_s_width(live, cols):
    """e2e-new-4: X-VLA's notes were printed one line each, wider than the terminal, which broke them mid-word at 110
    columns ("no expected out|put"), and bench's control line too ("(pipelined|)"). They wrap like a card's text: no
    line wider than the terminal, a note's later lines hang under its text, and read back each note is whole. At 80
    columns spec's description and the action group's units are wrapped the same way."""
    _, url = live("xvla-base-p150")
    env = {"COLUMNS": str(cols)}
    for verb in (["spec", url], ["check", url], ["bench", url, "-n", "3", "--warmup", "0", "--control-hz", "20"]):
        human = runner.invoke(app, verb, env=env)
        notes = json.loads(runner.invoke(app, [*verb, "--json"], env=env).stdout)["notes"]
        assert human.exit_code == 0, human.output
        lines = human.stdout.splitlines()
        assert len(notes) >= 3 and _bullets(lines) == notes, verb[0]
        first = [i for i, ln in enumerate(lines) if ln.startswith("  · ")]
        assert [ln for ln in lines[first[0]:] if len(ln) > cols and not ln.lstrip().startswith(("payload", "→"))] == []
        hung = [ln for ln in lines[first[0]:] if ln.startswith("    ") and ln[4] != " "]
        assert any(len(n) + 4 > cols for n in notes) and hung, verb[0]                       # long ones, wrapped
        if verb[0] == "spec":   # the model's description and an action group's units are prose too
            assert [ln for ln in lines if len(ln) > cols and not ln.startswith("→")] == []
            assert ("actions 20 raw model space (ee6d: two slots of xyz 3, rotation 6, gripper 1), not robot units"
                    in " ".join(human.stdout.split()))
    i = next(i for i, ln in enumerate(lines) if ln.startswith("  control  "))
    j = next(j for j in range(i + 1, len(lines)) if not lines[j].startswith(" " * 14) or "at 20 Hz:" in lines[j])
    assert [ln for ln in lines if len(ln) > cols] == []
    assert re.fullmatch(r"control [\d.]+ fresh chunks/s of 30 actions; executing 30 per chunk keeps up with [\d.]+ actions/s "
                        r"\(pipelined\)", " ".join(" ".join(lines[i:j]).split()))


def test_spec_cli_prints_the_inputs(live):
    _, url = live("GR00T-N1.7-3B-p150")
    res = runner.invoke(app, ["spec", url])
    assert res.exit_code == 0, res.output
    for text in ("exterior_image_1_left", "2 frames [t-15, t] steps", "joint_position", "40 per chunk",
                 "51 tokens", f"tt robotics check {url}"):
        assert text in res.stdout
    js = json.loads(runner.invoke(app, ["spec", url, "--json"]).stdout)
    assert js["horizon"] == 40 and js["cameras"][1]["name"] == "wrist_image_left"


def test_spec_of_a_recording():
    res = runner.invoke(app, ["spec", "--recorded", str(FIX / "GR00T-N1.5-3B-p150"), "--json"])
    assert res.exit_code == 0, res.output
    s = json.loads(res.stdout)
    assert [c["name"] for c in s["cameras"]] == ["ego_view"] and s["horizon"] == 16
    assert s["url"].startswith("recorded:")
    assert runner.invoke(app, ["spec", "http://x", "--recorded", str(FIX / "GR00T-N1.5-3B-p150")]).exit_code == 2


def _rows(*rows):
    from tt_robotics.robotics.running import RunningModel

    return [RunningModel(name=n, model=m, role=role, group=None, chips=[3], endpoint=url, health="ready", why="",
                         uptime_s=10, container=f"tt-model-{n}", stack=None, started_by="tt") for n, m, role, url in rows]


@pytest.fixture()
def box(monkeypatch):
    """What `tt robotics status` sees, faked (tests never ask the real tt)."""
    from tt_robotics.robotics import running

    rows = []
    monkeypatch.setattr(running, "running", lambda probe=True: list(rows))
    return rows


def test_spec_with_no_policy_says_so_and_points_to_serve(box):
    res = runner.invoke(app, ["spec", "--json"])
    assert res.exit_code == 1
    out = json.loads(res.stdout)
    assert not out["ok"] and any("tt robotics serve" in a["label"] for a in out["error"]["actions"])


@pytest.mark.parametrize("verb", ["spec", "check", "bench"])
def test_the_no_policy_card_suggests_a_policy_that_becomes_ready_here(box, monkeypatch, verb):
    """tacit#6, Nate #3: every "No robotics policy is running" card said `tt robotics serve changh95/GR00T-N1.6-3B-p150`,
    which never finishes loading on a QuietBox 2. It names X-VLA, which serves there end to end."""
    monkeypatch.setenv("TT_ROBOTICS_HW", "p300x2")
    res = runner.invoke(app, [verb, "--json"])
    labels = [a["label"] for a in json.loads(res.stdout)["error"]["actions"]]
    assert res.exit_code == 1 and "tt robotics serve changh95/xvla-base-p150" in labels
    assert "GR00T" not in res.stdout + res.stderr


def test_model_names_resolve_through_tt_robotics_status(box, live):
    _, url = live("GR00T-N1.6-3B-p150")
    box += _rows(("cohost-vision", "tacit/cohost-vision", "perception", "http://127.0.0.1:21000"),
                 ("gr00t", "changh95/GR00T-N1.6-3B-p150", "policy", url))
    for name in (None, "gr00t", "changh95/GR00T-N1.6-3B-p150"):
        res = runner.invoke(app, ["spec", "--json"] + ([name] if name else []))
        assert res.exit_code == 0 and json.loads(res.stdout)["url"] == url, (name, res.output)
    res = runner.invoke(app, ["spec", "nothing-by-that-name", "--json"])
    assert res.exit_code == 1 and "nothing-by-that-name" in json.loads(res.stdout)["error"]["cause"]


def test_several_policies_exit_2_naming_them(box):
    box += _rows(("xvla", "changh95/xvla-base-p150", "policy", "http://127.0.0.1:21030"),
                 ("gr00t", "changh95/GR00T-N1.6-3B-p150", "policy", "http://127.0.0.1:21031"))
    res = runner.invoke(app, ["check", "--json"])
    out = json.loads(res.stdout)
    assert res.exit_code == 2 and out["error"]["cause"] == "Several policies run: name one"
    assert out["error"]["detail"] == "xvla, gr00t"


def test_spec_of_a_url_where_nothing_answers(box):
    res = runner.invoke(app, ["spec", "http://127.0.0.1:9", "--json"])
    assert res.exit_code == 1 and "No policy answers" in json.loads(res.stdout)["error"]["cause"]


@pytest.fixture()
def resetting():
    """A port that accepts and resets every connection, as a policy container does while its server is not up yet
    (docker's proxy takes the connection; httpx raises ReadError, not ConnectError: tacit#5)."""
    import socket
    import struct

    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(16)
    srv.settimeout(0.2)
    stop = threading.Event()

    def serve():
        while not stop.is_set():
            try:
                c, _ = srv.accept()
            except OSError:
                continue
            c.settimeout(1)
            try:
                c.recv(65536)
            except OSError:
                pass
            c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
            c.close()

    t = threading.Thread(target=serve, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.getsockname()[1]}"
    stop.set()
    t.join()
    srv.close()


@pytest.mark.parametrize("verb", ["spec", "check", "bench"])
def test_a_server_that_resets_the_connection_gets_the_card_not_a_traceback(box, resetting, verb):
    """tacit#5: `spec`, `check` and `bench` on a policy that is still starting printed ~300 lines of httpx traceback
    ending in ReadError. Every transport error is "no answer": the card, exit 1."""
    res = runner.invoke(app, [verb, resetting, "--json"])
    assert res.exit_code == 1 and isinstance(res.exception, SystemExit), res.exception
    err = json.loads(res.stdout)["error"]
    assert err["cause"] == f"No policy answers at {resetting}" and "ReadError" in err["evidence"]
    res = runner.invoke(app, [verb, resetting])
    assert res.exit_code == 1 and "Traceback" not in res.output and f"No policy answers at {resetting}" in res.stderr


def test_a_policy_status_calls_starting_is_said_to_be_starting(box, resetting):
    """tacit#5: when `status` says the model at that address is starting, the card says so and when to try again."""
    box += _rows(("gr00t-n1.6-3b-p150", "changh95/GR00T-N1.6-3B-p150", "policy", resetting))
    box[0].health = "starting"
    for argv in (["spec", resetting], ["check", "gr00t-n1.6-3b-p150"], ["bench"]):
        res = runner.invoke(app, argv + ["--json"])
        err = json.loads(res.stdout)["error"]
        assert res.exit_code == 1 and err["cause"] == "gr00t-n1.6-3b-p150 is still starting", (argv, err)
        assert [a["label"] for a in err["actions"]] == [
            "Try again when tt robotics status shows it ready: tt robotics status",
            "Follow its boot: tt robotics logs gr00t-n1.6-3b-p150 --follow"]
    box[0].health = "down"
    res = runner.invoke(app, ["spec", resetting, "--json"])
    assert json.loads(res.stdout)["error"]["cause"] == f"No policy answers at {resetting}"


def test_api_spec_of_a_policy_still_starting_is_503(api, box, resetting):
    """The web UI's Spec tab asks again every 5 s on a 503 "starting"; a reset while it boots is that, not a 502."""
    box += _rows(("gr00t", "changh95/GR00T-N1.6-3B-p150", "policy", resetting))
    box[0].health = "starting"
    r = api.get("/api/robotics/spec", params={"model": resetting})
    assert r.status_code == 503 and r.json()["error"]["code"] == "starting"
    assert r.json()["error"]["message"] == "gr00t is still starting."


class _Answers(_Fixture):
    """A contract server (one bundle's recording) whose answers a test sets per endpoint: `answers["demo"] = (503,
    {...})`; an endpoint not named answers from the recording."""

    def do_GET(self):  # noqa: N802
        a = self.server.answers.get(self.path.strip("/"))
        return self._send(*a) if a else super().do_GET()

    def do_POST(self):  # noqa: N802
        self.server.bodies.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        a = self.server.answers.get("predict")
        self._send(*a) if a else self._send(200, json.loads((self.server.dir / "predict.json").read_text()))


@pytest.fixture()
def answering():
    servers = []

    def start(bundle: str = "GR00T-N1.7-3B-p150", **answers):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), _Answers)
        srv.dir, srv.refuse, srv.bodies, srv.answers = FIX / bundle, None, [], answers
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
        return srv, f"http://127.0.0.1:{srv.server_address[1]}"

    yield start
    for s in servers:
        s.shutdown()
        s.server_close()


STILL_LOADING = 503, {"detail": "model is still starting"}


def _booting(start, **more):
    """GR00T N1.7 after its HTTP server is up and before its model is loaded: /health and /info say `starting`, /demo
    and /predict answer 503, as the contract allows while a server starts."""
    info = {**_doc("GR00T-N1.7-3B-p150", "info"), "status": "starting"}
    return start(health=(200, {"status": "starting", "model": info.get("model"), "device": None}), info=(200, info),
                 demo=STILL_LOADING, predict=STILL_LOADING, **more)


@pytest.mark.parametrize("verb", ["spec", "check", "bench"])
def test_a_policy_that_answers_while_its_model_loads_is_said_to_be_starting(box, answering, verb):
    """Nate's QB2 test, finding 6 (tacit#5): `serve --detach`, then at once `bench`. Once its HTTP server is up and
    before the model has loaded, bench said "does not follow the policy-server contract" (its /demo answered 503).
    spec, check and bench all say it is still starting, and when to try again."""
    _, url = _booting(answering)
    argv = [verb, url] + (["-n", "2"] if verb == "bench" else [])
    res = runner.invoke(app, argv + ["--json"])
    assert res.exit_code == 1 and isinstance(res.exception, SystemExit), res.exception
    err = json.loads(res.stdout)["error"]
    assert err["cause"] == "GR00T-N1.7-3B-p150 is still starting", err
    assert err["actions"][0]["label"] == "Try again when tt robotics status shows it ready: tt robotics status"
    res = runner.invoke(app, argv)
    assert "is still starting" in res.stderr and "does not follow" not in res.output and "Traceback" not in res.output
    box += _rows(("gr00t-n1.7-3b-p150", "changh95/GR00T-N1.7-3B-p150", "policy", url))     # status knows its name
    err = json.loads(runner.invoke(app, [verb, "gr00t-n1.7-3b-p150", "--json"] + argv[2:]).stdout)["error"]
    assert err["cause"] == "gr00t-n1.7-3b-p150 is still starting"
    assert "Follow its boot: tt robotics logs gr00t-n1.7-3b-p150 --follow" in [a["label"] for a in err["actions"]]


def test_api_spec_of_a_policy_whose_info_answers_503_is_starting(api, box, answering):
    _, url = answering(info=STILL_LOADING)
    r = api.get("/api/robotics/spec", params={"model": url})
    assert r.status_code == 503 and r.json()["error"]["code"] == "starting"


@pytest.mark.parametrize("where", ["info", "demo", "predict"])
def test_a_503_from_any_endpoint_is_starting_not_off_the_contract(box, answering, where):
    """The contract lets a server answer 503 while it starts, on any endpoint, also after /health said ok."""
    _, url = answering(**{where: STILL_LOADING})
    for argv in (["check", url], ["bench", url, "-n", "2", "--warmup", "1"]):
        res = runner.invoke(app, argv + ["--json"])
        err = json.loads(res.stdout)["error"]
        assert res.exit_code == 1 and err["cause"].endswith("is still starting"), (argv, err)
        assert "does not follow" not in res.output


def test_an_info_that_fails_is_a_failing_server_and_no_info_is_off_the_contract(box, answering, api):
    """An HTTP error from /info is a failing server; a server with no /info at all (404) is not on the contract."""
    _, url = answering(info=(500, {"detail": "Internal Server Error"}))
    for argv in (["spec", url], ["check", url], ["bench", url, "-n", "2"]):
        err = json.loads(runner.invoke(app, argv + ["--json"]).stdout)["error"]
        assert err["cause"] == f"{url} answered /info with HTTP 500", (argv, err)
    assert api.get("/api/robotics/spec", params={"model": url}).json()["error"]["code"] == "server_error"
    _, url = answering(info=(404, {"detail": "Not Found"}))
    err = json.loads(runner.invoke(app, ["check", url, "--json"]).stdout)["error"]
    assert err["cause"] == f"{url} does not follow the policy-server contract"


def test_a_demo_that_fails_is_a_check_failure_not_off_the_contract(box, answering):
    """An HTTP error from /demo is a failing server, not a document of another shape."""
    _, url = answering(demo=(500, {"detail": "Internal Server Error"}))
    res = runner.invoke(app, ["check", url])
    assert res.exit_code == 1 and "does not follow" not in res.output
    assert "/demo" in res.stdout and "HTTP 500" in res.stdout
    err = json.loads(runner.invoke(app, ["bench", url, "-n", "2", "--json"]).stdout)["error"]
    assert err["cause"] == "The bench could not run" and "HTTP 500" in err["detail"]


def test_an_answer_that_disagrees_with_info_is_a_check_failure_with_the_full_report(box, answering, tmp_path):
    """A /predict answer whose action_horizon is not /info's took the contract's request and answered in its shape:
    a model bug check exists to catch, reported with the actions, the timing and the payload, not the
    off-contract card."""
    predict = _doc("GR00T-N1.7-3B-p150", "predict")
    _, url = answering(predict=(200, {**predict, "action_horizon": predict["action_horizon"] + 1}))
    res = runner.invoke(app, ["check", url, "--print"])
    assert res.exit_code == 1 and "does not follow" not in res.output
    assert "response.action_horizon" in res.stdout and "wrong horizon" in res.stdout
    for text in ("actions ", "timing ", "payload "):
        assert text in res.stdout, text
    assert "curl -sS -X POST" in res.stdout
    out = json.loads(runner.invoke(app, ["check", url, "--json"]).stdout)
    assert out["off_contract"] == [] and out["error"]["cause"].startswith("Check failed")


def test_an_answer_of_another_shape_is_off_the_contract_and_says_what_still_works(box, answering):
    """An answer the contract's schema rejects is off the contract; the request went through, so the card says spec
    reads it and bench times it, not that it refuses the contract's requests."""
    predict = _doc("GR00T-N1.7-3B-p150", "predict")
    _, url = answering(predict=(200, {"action": predict["actions"], "timing_ms": predict["timing_ms"]}))
    res = runner.invoke(app, ["check", url, "--json", "--print"])
    err = json.loads(res.stdout)["error"]
    assert res.exit_code == 1 and err["cause"] == "GR00T-N1.7-3B-p150 does not follow the policy-server contract"
    assert "which this server does not take" not in err["consequence"]
    assert "takes the contract's request" in err["consequence"] and "bench times it" in err["consequence"]
    assert "curl -sS -X POST" in res.stderr                          # --print still gives the request it took


# ------------------------------------------------------------------------------------------------ the reference server

@pytest.fixture(scope="module")
def reference(tmp_path_factory):
    pytest.importorskip("tt_robotics_sim")
    from tt_robotics_sim import generate_demos, train_policy
    from tt_robotics_sim.serve import make_server

    root = tmp_path_factory.mktemp("ref")
    prog = json.loads((REPO / "sim" / "examples" / "sort2.json").read_text())
    ds = generate_demos(prog, n=4, seed=0, out_dir=root / "demos", workers=1)
    res = train_policy(ds.path, root / "policy.pt", epochs=1)
    srv = make_server(res["policy_path"], port=0, onnx=False)
    threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def test_the_cpu_reference_server_passes_check(reference):
    r = check.run(connect(reference))
    assert r.ok, r.errors
    assert r.contract == "full" and r.matches_expected and r.max_abs_err < 1e-4
    assert r.timing_ms["device"] is not None and r.timing_ms["server"] >= r.timing_ms["device"]
    s = describe(connect(reference).info())
    assert s.cameras == [] and s.state[0].name == "obs" and s.fps == 30
    assert any("CPU reference server" in n for n in s.notes)


# ------------------------------------------------------------------------------------------------ bench

def test_percentiles_interpolate_between_ranks():
    from tt_robotics.robotics.policy.bench import percentiles

    p = percentiles([10.0, 20.0, 30.0, 40.0, 50.0])
    assert p == {"p50": 30.0, "p95": 48.0, "max": 50.0, "mean": 30.0, "n": 5}
    assert percentiles([]) is None


def test_the_control_rate_follows_the_documented_formula():
    from tt_robotics.robotics.policy.bench import control

    c = control(50.0, horizon=16, control_hz=20)
    assert c["requery_hz"] == 20.0 and c["supported_control_hz"] == 320.0 and c["execute"] == 16
    a = c["at_hz"]
    assert a["stale_actions"] == 1 and a["fresh_actions"] == 15 and a["keeps_up"]
    assert a["blocking_hz"] == round(16 / (16 / 20 + 0.05), 2) and a["chunk_s"] == 0.8
    slow = control(5000.0, horizon=30, execute=8, control_hz=10)       # X-VLA-like: 5 s per chunk
    assert slow["supported_control_hz"] == 1.6 and not slow["at_hz"]["keeps_up"]
    assert slow["at_hz"]["stale_actions"] == 50 and slow["at_hz"]["fresh_actions"] == 0
    assert "pausing 5000 ms" in slow["explain"]


def test_bench_the_reference_server(reference):
    from tt_robotics.robotics.policy import bench

    b = bench.run(connect(reference), n=12, warmup=1)
    assert b.errors == 0 and b.latency_ms["client"]["n"] == 12
    assert b.latency_ms["device"]["p50"] <= b.latency_ms["server"]["p50"] <= b.latency_ms["client"]["p50"]
    assert b.control["at_hz"]["control_hz"] == 30          # the server's fps
    paced = bench.run(connect(reference), n=6, rate_hz=20, warmup=0)
    assert 18 <= paced.achieved_hz <= 20.5


def test_bench_a_recording_says_so():
    from tt_robotics.robotics.policy import bench

    b = bench.run(connect(recorded=FIX / "GR00T-N1.7-3B-p150"), n=3, warmup=0, control_hz=15)
    assert b.latency_ms["server"]["p50"] == 108.11 and b.latency_ms["device"]["p50"] == 66.28
    assert b.latency_ms["client"] is None and any("recording" in n for n in b.notes)
    assert b.control["latency_ms"] == 108.11 and b.control["at_hz"]["stale_actions"] == 2


def test_bench_without_a_demo_asks_for_an_observation(tmp_path):
    from tt_robotics.robotics.policy import bench

    shutil.copytree(FIX / "GR00T-N1.6-3B-p150", tmp_path / "rec")
    (tmp_path / "rec" / "demo.json").unlink()
    with pytest.raises(bench.BenchError, match="--observation"):
        bench.run(connect(recorded=tmp_path / "rec"), n=1)


def test_bench_cli_json(live):
    _, url = live("GR00T-N1.6-3B-p150")
    res = runner.invoke(app, ["bench", url, "-n", "5", "--warmup", "0", "--execute", "8", "--json"])
    assert res.exit_code == 0, res.output
    out = json.loads(res.stdout)
    assert out["n"] == 5 and out["horizon"] == 16 and out["control"]["execute"] == 8
    assert set(out["latency_ms"]) == {"client", "server", "device"} and out["loaded"] is None
    human = runner.invoke(app, ["bench", url, "-n", "3", "--warmup", "0", "--control-hz", "20"])
    assert human.exit_code == 0 and "latency ms" in human.stdout and "at 20 Hz" in human.stdout


# ------------------------------------------------------------------------------------------------ the API

@pytest.fixture()
def api(monkeypatch):
    """The Integrate router on a bare app (core's robotics.api.routers() mounts it in the real one); the job
    runner is faked: it records the argv it would run."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from tt_robotics import jobs
    from tt_robotics.robotics.policy.api import router

    ran = []

    class FakeJob:
        def __init__(self, argv, kind):
            self.argv, self.kind = argv, kind

        def to_dict(self):
            return {"id": "job_1", "kind": self.kind, "argv": self.argv, "cli": " ".join(self.argv)}

    monkeypatch.setattr(jobs, "run_command", lambda argv, kind: ran.append((argv, kind)) or FakeJob(argv, kind),
                        raising=False)
    a = FastAPI()
    a.include_router(router)
    c = TestClient(a)
    c.ran = ran
    return c


def test_api_routes_are_under_api_robotics(api):
    paths = api.app.openapi()["paths"]
    assert {"/api/robotics/spec", "/api/robotics/check", "/api/robotics/bench"} <= set(paths)


def test_api_spec_of_a_live_policy(api, live):
    _, url = live("GR00T-N1.7-3B-p150")
    r = api.get("/api/robotics/spec", params={"model": url})
    assert r.status_code == 200
    s = r.json()
    assert s["horizon"] == 40 and [c["name"] for c in s["cameras"]] == ["exterior_image_1_left", "wrist_image_left"]
    assert s["command"] == f"tt robotics spec {url}"


def test_api_spec_errors_name_the_next_step(api, box):
    r = api.get("/api/robotics/spec")
    assert r.status_code == 404 and r.json()["error"]["code"] == "no_policy"
    assert "serve" in r.json()["error"]["detail"]["next_step"]
    r = api.get("/api/robotics/spec", params={"model": "http://127.0.0.1:9"})
    assert r.status_code == 502 and r.json()["error"]["code"] == "unreachable"


def test_api_check_and_bench_run_the_command_the_page_shows(api):
    r = api.post("/api/robotics/check", json={"model": "http://127.0.0.1:21030"})
    assert r.status_code == 200 and r.json()["job"]["kind"] == "check"
    argv, kind = api.ran[-1]
    assert argv == ["tt", "robotics", "check", "http://127.0.0.1:21030", "--json"]
    obs = {"images": {}, "state": {"obs": [0.0]}, "instruction": "x"}
    api.post("/api/robotics/check", json={"model": "gr00t", "observation": obs})
    argv, _ = api.ran[-1]
    i = argv.index("--observation")
    assert json.loads(Path(argv[i + 1]).read_text()) == obs and argv[-1] == "--json"
    r = api.post("/api/robotics/bench", json={"n": 20, "rate_hz": 5, "control_hz": 20})
    argv, kind = api.ran[-1]
    assert kind == "bench" and argv[2:] == ["bench", "--requests", "20", "--rate", "5", "--control-hz", "20", "--json"]
    assert api.post("/api/robotics/bench", json={"n": 0}).status_code == 422


def test_bench_under_load_side_by_side(reference, monkeypatch):
    """--load: the same measurement again while perception requests run and the CPU is busy (faked perception:
    tests never call the real co-host)."""
    from tt_robotics.robotics.policy import bench, load

    calls = []

    async def ok():
        calls.append(1)

    async def down():
        raise ConnectionError("refused")

    monkeypatch.setattr(load, "perception_calls", lambda frame: {"rfdetr": ok, "vggt": down, "gaze": ok})
    monkeypatch.setattr(load, "healthy", lambda name: "/health answered 503" if name == "gaze" else None)
    b = bench.run(connect(reference), n=8, warmup=1, load=load.Load(cpu=1))
    assert b.load and b.loaded["errors"] == 0 and b.loaded["latency_ms"]["client"]["n"] == 8
    s = b.loaded["load"]
    assert s["cpu_processes"] == 1 and s["perception"]["requests"]["rfdetr"] >= 1
    assert s["loadavg_1m_before"] is not None and s["loadavg_1m"] is not None
    assert "refused" in s["perception"]["not_answering"]["vggt"] and "vggt" not in s["perception"]["requests"]
    assert s["perception"]["not_answering"]["gaze"] == "/health answered 503" and not s["perception"]["stopped_because"]
    assert b.loaded["control"]["horizon"] == b.control["horizon"]


def test_bench_cli_load_flag_reaches_the_api_command(api):
    api.post("/api/robotics/bench", json={"model": "gr00t", "load": True})
    argv, _ = api.ran[-1]
    assert argv[2:] == ["bench", "gr00t", "--requests", "50", "--load", "--json"]


async def _job_done(job, timeout=60.0):
    import asyncio
    import time as _t

    t0 = _t.monotonic()
    while not job.done and _t.monotonic() - t0 < timeout:
        await asyncio.sleep(0.05)
    return job.to_dict()


async def test_check_as_a_job_through_the_real_runner(live):
    """POST /check's job: core's runner runs `tt robotics check URL --json`; the result is the CheckResult, and a
    failing check fails the job with a card that names the fields."""
    from tt_robotics import jobs
    from tt_robotics.db import init_db

    init_db()
    _, url = live("GR00T-N1.6-3B-p150")
    job = jobs.run_command(["tt", "robotics", "check", url, "--json"], "check")
    assert job.cli == f"tt robotics check {url}"
    snap = await _job_done(job)
    assert snap["status"] == "done", snap["error"]
    assert snap["result"]["ok"] and snap["result"]["actions"]["waist"] == [16, 3]
    _, bad = live("GR00T-N1.7-3B-p150", refuse="state 'joint_position' must be (1, 7), got (1, 6)")
    snap = await _job_done(jobs.run_command(["tt", "robotics", "check", bad, "--json"], "check"))
    assert snap["status"] == "failed"
    assert snap["error"]["cause"].startswith("Check failed: 1 problem(s)")
    assert "state.joint_position: refused by the server (HTTP 400)" in snap["error"]["detail"]


def test_a_loaded_measurement_stops_at_its_time_limit():
    """Under load every query slows down; the loaded run is bounded by time and says what completed."""
    import time as _t

    from tt_robotics.robotics.policy import bench
    from tt_robotics.robotics.policy.client import Reply

    class Slow:
        def predict(self, body):
            _t.sleep(0.2)
            return Reply(200, {"timing_ms": {"total": 199.0, "device": 150.0}}, 200.0)

    t0 = _t.monotonic()
    m = bench.measure(Slow(), {}, n=100, warmup=0, max_s=0.5)
    assert _t.monotonic() - t0 < 1.5
    assert m["stopped_early"] and 2 <= m["n"] <= 4 and m["latency_ms"]["client"]["n"] == m["n"]
    assert not bench.measure(Slow(), {}, n=2, warmup=0)["stopped_early"]


def test_load_defaults_to_half_the_cores_and_a_time_limit():
    import os

    from tt_robotics.robotics.policy.load import Load

    ld = Load()
    assert ld.cpu == max(1, (os.cpu_count() or 2) // 2) and ld.seconds == 60.0


def test_a_perception_model_that_stops_answering_stops_the_loaded_run(reference, monkeypatch):
    """At most one request in flight per model; the first failure during the run stops the measurement at once and
    the result says which model stopped answering."""
    import asyncio
    import time as _t

    from tt_robotics.robotics.policy import bench, load

    state = {"n": 0, "in_flight": 0, "max_in_flight": 0}

    async def flaky():
        state["in_flight"] += 1
        state["max_in_flight"] = max(state["max_in_flight"], state["in_flight"])
        try:
            state["n"] += 1
            await asyncio.sleep(0.05)
            if state["n"] > 30:                 # about 1.5 s in: after the 1 s settle, mid-measurement
                raise ConnectionError("co-host gone")
        finally:
            state["in_flight"] -= 1

    monkeypatch.setattr(load, "perception_calls", lambda frame: {"vggt": flaky})
    monkeypatch.setattr(load, "healthy", lambda name: None)
    t0 = _t.monotonic()
    b = bench.run(connect(reference), n=8000, warmup=0, load=load.Load(cpu=1, seconds=60))
    assert _t.monotonic() - t0 < 20
    s = b.loaded["load"]["perception"]
    assert s["stopped_because"].startswith("vggt stopped answering (ConnectionError: co-host gone")
    assert b.loaded["stopped_early"] and b.loaded["n"] < 8000 and b.n == 8000 and state["max_in_flight"] == 1


def test_an_adapted_server_s_printed_payload_says_it_is_in_the_server_s_format(live):
    """The --print payload is what goes over the wire: for X-VLA its own format, which --observation does not take."""
    _, url = live("xvla-base-p150")
    res = runner.invoke(app, ["check", url, "--print", "--json"])
    out = json.loads(res.stdout)
    assert res.exit_code == 0 and out["payload_format"] == "server"
    assert "--observation takes the contract's format" in res.stderr
    _, g = live("GR00T-N1.6-3B-p150")
    out = json.loads(runner.invoke(app, ["check", g, "--print", "--json"]).stdout)
    assert out["payload_format"] == "contract"


@pytest.mark.parametrize("bundle", ["GR00T-N1.5-3B-p150", "xvla-base-p150"])
def test_the_command_spec_suggests_for_a_recording_runs(bundle):
    """qa F15: spec --recorded DIR ended with `tt robotics check recorded:DIR`, which fails; the suggestion must be a
    command that works when typed."""
    import shlex

    res = runner.invoke(app, ["spec", "--recorded", str(FIX / bundle)])
    assert res.exit_code == 0, res.output
    hint = [ln for ln in res.stdout.splitlines() if ln.startswith("→ ")][-1].removeprefix("→ ")
    assert hint == f"tt robotics check --recorded {FIX / bundle}"
    words = shlex.split(hint)
    assert words[:2] == ["tt", "robotics"]
    ran = runner.invoke(app, words[2:])
    assert ran.exit_code == 0, ran.output


def test_the_command_a_failed_check_suggests_runs(tmp_path):
    """The failure card of a check names `spec` for the same policy, as a command that works (recording or URL)."""
    import shlex

    from tt_robotics.cli.policy import _check_card, command_for
    from tt_robotics.robotics.policy.check import CheckResult

    rec = FIX / "GR00T-N1.6-3B-p150"
    card = _check_card(CheckResult(ok=False, url=f"recorded:{rec}", errors=[
        {"field": "state.waist", "problem": "wrong state width", "expected": 3, "got": 2}]))
    (action,) = card.actions
    assert action == f"tt robotics spec --recorded {rec}"
    assert runner.invoke(app, shlex.split(action)[2:]).exit_code == 0
    assert command_for("check", "http://127.0.0.1:20000") == "tt robotics check http://127.0.0.1:20000"
    assert command_for("spec", "recorded:/a dir/x") == "tt robotics spec --recorded '/a dir/x'"
