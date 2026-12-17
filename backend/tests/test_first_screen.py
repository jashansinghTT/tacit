# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt robotics` with no arguments: the first screen (v3 D40, ACCEPTANCE U4), and the address lines `ui`, `demo open`
and `demo up` end with. The box is the one recorded for `status` (test_robotics_status.py): the reference stack on
chips 0-2 and X-VLA on chip 3."""
from __future__ import annotations

import json

import pytest
from typer.testing import CliRunner

from test_robotics_status import box  # noqa: F401  (the recorded box)
from tt_robotics import commands, config
from tt_robotics import stack as lifecycle
from tt_robotics.cli import app, demo
from tt_robotics.cli import first_screen as fs
from tt_robotics.robotics import running

runner = CliRunner()
SSH = {"SSH_CONNECTION": "198.51.100.7 58956 192.0.2.10 22", "USER": "maria"}
URL = "http://127.0.0.1:8710"


def _invoke(*args, env=None):
    return runner.invoke(app, list(args), env={"COLUMNS": "200", "SSH_CONNECTION": "", "TT_ROBOTICS_FRONTEND": "tt",
                                               **(env or {})})


def _app(monkeypatch, **app):
    """The app `status` reports (however it finds it: core's one home, D38), from the real status document."""
    from tt_robotics.cli import run
    real = run.status_dict

    def status_dict(rows):
        out = real(rows)
        out["app"].update(app)
        return out
    monkeypatch.setattr(run, "status_dict", status_dict)


@pytest.fixture()
def app_up(monkeypatch):
    """An app answers at :8710."""
    _app(monkeypatch, running=True, url=URL, version="2.1.0b1")


# ------------------------------------------------------------------------------------------- the ssh line
def test_the_ssh_line_names_this_box_as_the_shell_reached_it():
    assert fs.ssh_tunnel(URL, SSH) == "ssh -L 8710:127.0.0.1:8710 maria@192.0.2.10"
    assert fs.ssh_tunnel("http://localhost:8711", {**SSH, "SSH_CONNECTION": "198.51.100.8 4000 192.0.2.11 2222"}) == \
        "ssh -L 8711:127.0.0.1:8711 -p 2222 maria@192.0.2.11"
    assert fs.ssh_tunnel(URL, {"USER": "maria"}) is None                       # not over SSH: nothing to forward
    assert fs.ssh_tunnel("http://192.0.2.10:8710", SSH) is None               # not on loopback: open it as it is
    assert fs.ssh_tunnel(None, SSH) is None and fs.ssh_tunnel(URL, {**SSH, "SSH_CONNECTION": "garbage"}) is None


def test_tunnel_note_says_what_to_open(monkeypatch):
    monkeypatch.setenv("SSH_CONNECTION", SSH["SSH_CONNECTION"])
    monkeypatch.setenv("USER", "maria")
    assert fs.tunnel_note(URL) == f"From your laptop: ssh -L 8710:127.0.0.1:8710 maria@192.0.2.10, then open {URL}"
    monkeypatch.delenv("SSH_CONNECTION")
    assert fs.tunnel_note(URL) is None


# ------------------------------------------------------------------------------------- three things to try
def _status(models=(), free=(0, 1, 2, 3), app_running=False):
    return {"models": [{"name": n, "role": r, "stack": s} for n, r, s in models], "free_chips": list(free),
            "app": {"running": app_running}}


def test_a_serving_policy_is_looked_at_checked_and_measured():
    steps = commands.first_steps(_status([("vision", "perception", "reference"), ("xvla-base-p150", "policy", None)]))
    assert [s["command"] for s in steps] == ["tt robotics spec xvla-base-p150", "tt robotics check xvla-base-p150",
                                             "tt robotics bench xvla-base-p150"]
    assert all(s["why"] and s["argv"][:2] == ["tt", "robotics"] for s in steps)


def test_with_no_policy_list_serve_then_the_reference_app():
    assert [s["command"] for s in commands.first_steps(_status())] == [
        "tt robotics list", "tt robotics serve MODEL", "tt robotics demo up"]
    busy = commands.first_steps(_status(free=()))
    assert "no chip is free" in busy[1]["why"]
    # the reference app's models and app run: its first step, with a video when one is on the box
    ref = _status([("hamer", "perception", "reference")], free=(), app_running=True)
    assert commands.first_steps(ref)[2]["command"] == "tt robotics demo ingest VIDEO"
    assert commands.first_steps(ref, "/data/my clip.mp4")[2]["command"] == "tt robotics demo ingest '/data/my clip.mp4'"
    # its models without its app (or the app without its models) is not ready for a video: demo up does both
    assert commands.first_steps(_status([("hamer", "perception", "reference")]))[2]["command"] == "tt robotics demo up"
    assert commands.first_steps(_status(app_running=True))[2]["command"] == "tt robotics demo up"


def test_the_commands_to_try_exist():
    """Every command the first screen can suggest is a real verb (`tt robotics PATH`)."""
    from typer.main import get_command
    root = get_command(app)
    cases = (_status(), _status([("p", "policy", None)]), _status([("h", "perception", "reference")], app_running=True))
    for st in cases:
        for s in commands.first_steps(st):
            cmd = root
            for word in s["argv"][2:]:
                if not hasattr(cmd, "commands") or word not in cmd.commands:
                    break
                cmd = cmd.commands[word]
            assert not hasattr(cmd, "commands") and cmd is not root, s["command"]
    assert {"status", "home", "ui"} <= set(root.commands)   # the screen's other commands (D44: `home`)


# ------------------------------------------------------------------------------------------ the screen
def test_no_arguments_prints_the_first_screen_not_the_help(box, app_up):  # noqa: F811
    res = _invoke(env=SSH)
    assert res.exit_code == 0, res.output
    out = res.stdout
    assert "Usage:" not in out and out.startswith("TT-Robotics ")
    lines = out.splitlines()
    # one line per model group, by chip: the co-hosts' members together
    groups = [ln.split() for ln in lines if ln.startswith("  chip")]
    assert [g[:3] for g in groups] == [["chip", "0", "vision"], ["chip", "1", "speech"], ["chip", "2", "llm"],
                                       ["chip", "3", "xvla-base-p150"]]
    assert "HaMeR, Gaze-LLE, RF-DETR, VGGT-1B" in out and lines[[g[2] for g in groups].index("xvla-base-p150") + 3]
    assert "  Free chips: none · health and endpoints: tt robotics status" in lines
    assert f"  {URL}" in lines
    assert f"  From your laptop: ssh -L 8710:127.0.0.1:8710 maria@192.0.2.10, then open {URL}" in lines
    tried = [ln.split("  ")[1] for ln in lines[lines.index("Try") + 1:] if ln.startswith("  tt robotics")]
    assert tried == ["tt robotics spec xvla-base-p150", "tt robotics check xvla-base-p150",
                     "tt robotics bench xvla-base-p150"]
    assert lines[-1] == "Every command: tt robotics --help"


def test_the_first_screen_opens_no_chip_and_probes_nothing(box, app_up, monkeypatch):  # noqa: F811
    """No health probe (a 2 s time-out each), no catalog read from the network: what `tt model ps` and docker say."""
    probed = []
    monkeypatch.setattr(running, "_get", lambda url: probed.append(url) or ("ok", None))
    res = _invoke()
    assert res.exit_code == 0, res.output
    assert probed == [] and not [c for c in box.calls if c[:2] == ["model", "list"]]
    assert [c for c in box.calls if c[:2] == ["model", "ps"]] == [["model", "ps", "--json", "--no-probe"]]


def test_without_ssh_there_is_no_ssh_line(box, app_up):  # noqa: F811
    res = _invoke()
    assert res.exit_code == 0 and "ssh -L" not in res.output and f"  {URL}" in res.stdout.splitlines()


def test_nothing_running_and_no_app(box, monkeypatch):  # noqa: F811
    box.ps([])
    _app(monkeypatch, running=False, url=None, version=None)
    res = _invoke(env=SSH)
    assert res.exit_code == 0, res.output
    lines = res.stdout.splitlines()
    assert "  Nothing yet. Free chips: 0, 1, 2, 3" in lines
    assert "  Not running. Start it: tt robotics ui" in lines and "ssh -L" not in res.stdout
    tried = [ln.split("  ")[1] for ln in lines[lines.index("Try") + 1:] if ln.startswith("  tt robotics")]
    assert tried == ["tt robotics list", "tt robotics serve MODEL", "tt robotics demo up"]


def test_when_tt_cannot_be_read_the_screen_says_so_and_still_orients(box, monkeypatch):  # noqa: F811
    monkeypatch.setenv("TT_ROBOTICS_TT", "/nonexistent/tt")
    res = _invoke()
    assert res.exit_code == 0, res.output
    assert "  Not read: " in res.stdout and "tt robotics list" in res.stdout


def test_run_without_tt_the_commands_are_typed_as_tt_robotics(box, app_up):  # noqa: F811
    res = _invoke(env={"TT_ROBOTICS_FRONTEND": ""})
    assert res.exit_code == 0 and "tt-robotics spec xvla-base-p150" in res.stdout and "tt robotics" not in res.stdout


def test_json_is_the_same_screen_as_one_document(box, app_up):  # noqa: F811
    res = _invoke("--json", env=SSH)
    assert res.exit_code == 0, res.output
    d = json.loads(res.stdout)
    assert sorted(d) == ["app", "commands", "commit", "error", "free_chips", "newcomer", "old_home", "running", "ssh",
                         "try", "version"]
    assert [(g["name"], g["chips"], g["role"], g["stack"]) for g in d["running"]] == [
        ("vision", [0], "perception", "reference"), ("speech", [1], "perception", "reference"),
        ("llm", [2], None, "reference"), ("xvla-base-p150", [3], "policy", None)]
    assert d["running"][0]["models"] == ["HaMeR", "Gaze-LLE", "RF-DETR", "VGGT-1B"]
    assert {k: d["app"][k] for k in ("running", "url", "version", "home", "command")} == {
        "running": True, "url": URL, "version": "2.1.0b1", "home": None, "command": "tt robotics ui"}
    assert d["ssh"] == "ssh -L 8710:127.0.0.1:8710 maria@192.0.2.10"
    assert d["try"][0]["argv"] == ["tt", "robotics", "spec", "xvla-base-p150"]
    assert d["newcomer"] is False          # X-VLA is someone's own serve, not the reference app's
    assert d["free_chips"] == [] and d["error"] is None and d["commands"]["help"] == "tt robotics --help"


def test_newcomer_while_only_the_reference_app_runs():
    from tt_robotics.cli.first_screen import newcomer
    assert newcomer([]) and newcomer([{"name": "hamer", "stack": "reference"}, {"name": "llm", "stack": "reference"}])
    assert not newcomer([{"name": "hamer", "stack": "reference"}, {"name": "xvla-base-p150", "stack": None}])


def test_another_home_s_app_is_named_with_how_to_replace_it_and_reached_over_ssh(box, monkeypatch):  # noqa: F811
    """D38 (core's detection): an app of another home answers on :8710. The screen says whose it is in status's words,
    and the ssh line still shows over SSH (lead 19:25Z: whenever an app answers)."""
    _app(monkeypatch, running=True, url=URL, version="2.0.0b2", home="/home/maria/.tacit", this_home=False,
         command="tt robotics ui --replace")
    lines = _invoke(env=SSH).stdout.splitlines()
    i = lines.index(f"  {URL}")
    assert lines[i + 1].startswith("  TT-Robotics 2.0.0b2 from /home/maria/.tacit, not this home's (")   # status's
    assert lines[i + 1].endswith("`tt robotics ui --replace` replaces it")
    assert lines[i + 2] == f"  From your laptop: ssh -L 8710:127.0.0.1:8710 maria@192.0.2.10, then open {URL}"
    d = json.loads(_invoke("--json", env=SSH).stdout)
    assert d["app"]["home"] == "/home/maria/.tacit" and d["app"]["this_home"] is False and d["ssh"]


def test_this_home_s_app_of_another_version_is_named(box, monkeypatch):  # noqa: F811
    _app(monkeypatch, running=True, url=URL, version="2.0.0b2", this_home=True)
    lines = _invoke().stdout.splitlines()
    assert f"  {URL}  (TT-Robotics 2.0.0b2)" in lines and not any("not this home's" in ln for ln in lines)


def test_an_old_home_is_named_with_the_home_command_only_when_it_is_here(box, app_up, monkeypatch, tmp_path):  # noqa: F811
    """D44: `tt robotics home` is named on the first screen only when an old ~/.tacit is here (and not read)."""
    from tt_robotics import _legacy
    old = tmp_path / ".tacit"
    monkeypatch.setattr(_legacy, "_old_home", old)
    assert "An old home" not in _invoke().stdout and json.loads(_invoke("--json").stdout)["old_home"] is None  # gone
    old.mkdir()
    res = _invoke()
    assert res.stdout.splitlines()[1] == (f"An old home, {old}, is here and is not read: tt robotics home says how to "
                                          "move it in")
    assert "is not read" not in res.stderr          # said once, on the screen, not again by home_notice
    d = json.loads(_invoke("--json").stdout)
    assert d["old_home"] == str(old) and d["commands"]["home"] == "tt robotics home"
    monkeypatch.setattr(_legacy, "_old_home", None)   # a checkout, or no old home
    assert "An old home" not in _invoke().stdout


def test_get_first_is_the_same_document_with_tt_robotics_commands(box, app_up):  # noqa: F811
    """D43: GET /api/robotics/first returns what `tt robotics --json` prints; the web UI writes `tt robotics …`."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from tt_robotics.robotics import api as robotics_api
    web = FastAPI()
    for r in robotics_api.routers():
        web.include_router(r)
    got = TestClient(web).get("/api/robotics/first")
    assert got.status_code == 200
    d = got.json()
    cli = json.loads(_invoke("--json").stdout)
    assert {k: v for k, v in d.items() if k != "ssh"} == {k: v for k, v in cli.items() if k != "ssh"}
    assert [t["command"] for t in d["try"]] == ["tt robotics spec xvla-base-p150", "tt robotics check xvla-base-p150",
                                                "tt robotics bench xvla-base-p150"]
    plain = runner.invoke(app, ["--json"], env={"COLUMNS": "200", "TT_ROBOTICS_FRONTEND": ""})
    assert json.loads(plain.stdout)["try"][0]["command"] == "tt-robotics spec xvla-base-p150"   # the CLI as typed
    assert TestClient(web).get("/api/robotics/first").json()["try"][0]["command"] == "tt robotics spec xvla-base-p150"


def test_json_goes_after_a_command():
    res = _invoke("--json", "list")
    assert res.exit_code == 2 and "tt robotics list --json" in res.output


def test_help_is_still_the_full_help():
    res = _invoke("--help")
    assert res.exit_code == 0 and "Usage:" in res.stdout and "Running on this box" not in res.stdout
    assert "--json" not in res.stdout       # the first screen's --json is not a root option to advertise


# --------------------------------------------------------------------------- ui, demo open and demo up end alike
def test_ui_ends_with_the_ssh_line(monkeypatch):
    monkeypatch.setattr(demo, "start_ui", lambda ui, port, **kw: {"url": URL, "started": False, "pid": 4242})
    res = _invoke("ui", env=SSH)
    assert res.exit_code == 0 and res.stdout == f"{URL}\n"
    assert f"From your laptop: ssh -L 8710:127.0.0.1:8710 maria@192.0.2.10, then open {URL}" in res.stderr
    assert "ssh -L" not in _invoke("ui").stderr


def test_demo_open_ends_with_the_ssh_line(monkeypatch):
    from tt_robotics.cli import client
    monkeypatch.setattr(client, "app_url", lambda: URL)
    health = {"home": "/home/maria/.tt-robotics", "version": "2.1.0b1"}
    monkeypatch.setattr("tt_robotics.cli.verbs.call", lambda *a, **k: health)
    res = _invoke("demo", "open", env=SSH)
    assert res.exit_code == 0 and res.stdout == f"{URL}\n"
    assert f"ssh -L 8710:127.0.0.1:8710 maria@192.0.2.10, then open {URL}" in res.stderr


def test_demo_up_ends_with_the_ssh_line_and_the_first_step(monkeypatch, tmp_path):
    def up(recipe, ui, **kw):
        ui.say(f"The reference app is running: {URL}")
        return {"already_running": True, "url": URL, "started": [], "reused": ["vision", "speech", "llm"]}
    monkeypatch.setattr(lifecycle, "up", up)
    monkeypatch.setattr("tt_robotics.cli.stack._unverified_to_start", lambda recipe, with_optional: [])   # never the box's docker
    monkeypatch.setattr(config, "SAMPLES", tmp_path)
    res = _invoke("demo", "up", env=SSH)
    assert res.exit_code == 0, res.output
    err = res.stderr.splitlines()
    assert err[-2].strip() == f"From your laptop: ssh -L 8710:127.0.0.1:8710 maria@192.0.2.10, then open {URL}"
    assert err[-1] == "Next: tt robotics demo ingest VIDEO"
    (tmp_path / "vase.mp4").write_bytes(b"\0")
    (tmp_path / "samples.json").write_text(json.dumps([{"id": "smp_vase", "video": "/media/samples/vase.mp4"}]))
    res = _invoke("demo", "up", "--json")
    assert res.stderr.splitlines()[-1] == f"Next: tt robotics demo ingest {tmp_path / 'vase.mp4'}"
    assert json.loads(res.stdout)["url"] == URL


def test_the_app_command_is_the_one_status_gives(box, app_up, monkeypatch):  # noqa: F811
    """core's one home (D38): with another home's app answering, status says `ui --replace`; the first screen keeps
    status's command and only writes it as the CLI or the page types it."""
    from tt_robotics.cli import run
    from tt_robotics.cli.first_screen import gather
    real = run.status_dict

    def another_home(rows):
        out = real(rows)
        out["app"]["command"] += " --replace"
        return out
    monkeypatch.setattr(run, "status_dict", another_home)
    assert json.loads(_invoke("--json").stdout)["app"]["command"] == "tt robotics ui --replace"
    plain = runner.invoke(app, ["--json"], env={"COLUMNS": "200", "TT_ROBOTICS_FRONTEND": ""})
    assert json.loads(plain.stdout)["app"]["command"] == "tt-robotics ui --replace"
    monkeypatch.delenv("TT_ROBOTICS_FRONTEND", raising=False)
    assert gather("tt robotics")["app"]["command"] == "tt robotics ui --replace"     # GET /first's
