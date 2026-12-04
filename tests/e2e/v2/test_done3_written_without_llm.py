# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""DECISIONS 40 on the real stack: a skill processed while the language model does not answer says so on step 01 (its
steps are the timeline's drafts, its title a placeholder), and keeps saying so until step 01 runs again with the model
answering.

Runs only with QA_D40=1, because it starts and stops an app instance of its own (QA's, on QA_D40_PORT with a fresh
home; it never starts or stops a model). The first start points TT_ROBOTICS_LLM_URL at a closed port, so the LLM refuses
while vision and speech answer as usual; the second start is the same home with the real LLM. With QA_D40_UI=1 it also
runs `web/e2e/v2/d40.qa.ts` against each state (step 01's panel, light and dark).
"""
from __future__ import annotations

import os
import shutil
import socket
import subprocess
import time
from pathlib import Path

import httpx
import pytest

import qa

pytestmark = [
    pytest.mark.done(3),
    pytest.mark.skipif(os.environ.get("QA_D40") != "1", reason="starts and stops its own app instance: set QA_D40=1"),
]

PORT = int(os.environ.get("QA_D40_PORT", 18716))
URL = f"http://127.0.0.1:{PORT}"
SAMPLE = os.environ.get("QA_D40_SAMPLE", "smp_vase")
NOTE = ("Written without the language model (it did not answer): the steps are the timeline's drafts and the title is a "
        "placeholder. Run step 01 again when the model answers.")


def _closed_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class Instance:
    """QA's own `tt-robotics serve` on PORT; only this test starts or stops it."""

    def __init__(self, binary: str, home: Path, log: Path):
        self.binary, self.home, self.log, self.proc = binary, home, log, None

    def start(self, extra: dict[str, str]) -> None:
        env = {**os.environ, "TT_ROBOTICS_HOME": str(self.home), "TT_ROBOTICS_SEED": "0", **extra}
        env.pop("TT_ROBOTICS_FAULT", None)
        with self.log.open("a") as out:
            out.write(f"\n--- {qa.utc_stamp()} start {' '.join(f'{k}={v}' for k, v in extra.items()) or '(real LLM)'}\n")
            out.flush()
            self.proc = subprocess.Popen([self.binary, "serve", "--port", str(PORT)], env=env, stdout=out,
                                         stderr=subprocess.STDOUT, start_new_session=True)
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                pytest.fail(f"the app instance exited with {self.proc.returncode}; see {self.log}")
            if qa.app_up(URL):
                return
            time.sleep(1)
        pytest.fail(f"the app instance on {URL} did not answer in 120 s; see {self.log}")

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=30)
        self.proc = None


@pytest.fixture(scope="module")
def instance():
    binary = os.environ.get("QA_TT_ROBOTICS") or shutil.which("tt-robotics")
    if not binary:
        pytest.skip("no tt-robotics binary to serve the instance (set QA_TT_ROBOTICS)")
    if qa.app_up(URL):
        pytest.fail(f"something already answers on {URL}; pick another QA_D40_PORT")
    home = Path(os.environ.get("QA_D40_HOME") or Path.home() / ".cache" / "tt-robotics-qa" / f"home-d40-{qa.utc_stamp()}")
    (home / "data").mkdir(parents=True, exist_ok=True)
    src = Path(os.environ.get("QA_D40_SAMPLES") or Path(os.environ.get("QA_TT_ROBOTICS_HOME", Path.home() / ".tt-robotics")) / "data")
    for part in ("samples", "models"):   # the downloaded samples, read-only: no second download
        if (src / part).exists() and not (home / "data" / part).exists():
            (home / "data" / part).symlink_to(src / part)
    inst = Instance(binary, home, home / "serve.log")
    yield inst
    inst.stop()


def _process(cli, sid: str, rec, label: str) -> None:
    env = qa.cli_env({"TT_ROBOTICS_URL": URL, "TT_ROBOTICS_HOME": str(qa.EMPTY_HOME)})
    with rec.time(f"process ({label})", 1800):
        p = cli.run(["skill", "process", sid, "--json"], timeout=1800, env=env)
    rec.save(f"process_{label}.txt", f"$ {cli.via} skill process {sid} --json\nexit {p.returncode}\n--- stdout\n{p.stdout}\n--- stderr\n{p.stderr}")
    assert p.returncode == 0, f"`{cli.via} skill process {sid}` ({label}): exit {p.returncode}\n{p.stderr[-800:]}"


def _ui(sid: str, expect: str, rec) -> None:
    if os.environ.get("QA_D40_UI") != "1":
        return
    env = {**os.environ, "TT_ROBOTICS_E2E_BASE": URL, "QA_D40_SKILL": sid, "QA_D40_EXPECT": expect,
           "QA_RUN_STAMP": f"d40-{expect}"}
    env.pop("QA_MOCK", None)
    p = subprocess.run(["npx", "playwright", "test", "-c", "e2e/v2/qa.config.ts", "d40", "--reporter=line"],
                       cwd=qa.REPO / "web", env=env, capture_output=True, text=True, timeout=600)
    rec.save(f"ui_{expect}.txt", p.stdout[-6000:] + p.stderr[-2000:])
    assert p.returncode == 0, f"step 01's panel ({expect}):\n{p.stdout[-2000:]}"


def test_a_skill_written_without_the_llm_says_so_until_step_01_runs_with_it(instance, cli, rec):
    if not cli.via:
        pytest.skip("no tt tacit or tt-robotics to run the step's command")
    # 1. The LLM refuses (a closed port); vision and speech answer as usual.
    instance.start({"TT_ROBOTICS_LLM_URL": f"http://127.0.0.1:{_closed_port()}"})
    with httpx.Client(base_url=URL, timeout=60) as api:
        sid = qa.ok_json(api.post("/api/skills", json={"source": "sample", "sample_id": SAMPLE}), "POST /api/skills")["skill_id"]
        rec.note(f"skill {sid} from {SAMPLE} on {URL} (home {instance.home})")
        _process(cli, sid, rec, "llm-refused")
        sk = qa.ok_json(api.get(f"/api/skills/{sid}"), f"GET /api/skills/{sid}")
        step = qa.ok_json(api.get(f"/api/skills/{sid}/pipeline"), "GET /api/skills/{id}/pipeline")[0]
        rec.save("refused.json", {"skill": {k: sk.get(k) for k in ("id", "status", "title", "written_without")},
                                  "steps": [s.get("title") for s in sk.get("steps", [])], "step": step})
        assert sk["status"] == "ready", f"degraded processing still ends ready (DECISIONS 22): {sk['status']}"
        assert sk.get("written_without") == ["llm"], f"the skill records that the writer fell back: {sk.get('written_without')}"
        assert step["key"] == "skill" and step["summary"] == NOTE, f"step 01 says so plainly: {step.get('summary')!r}"
        assert step["command"] == f"tt tacit skill process {sid}", f"the step's own re-run is the way out: {step.get('command')}"
        draft_title = sk["title"]
    _ui(sid, "note", rec)
    instance.stop()

    # 2. The same home with the LLM answering: running step 01 again clears it.
    instance.start({})
    with httpx.Client(base_url=URL, timeout=60) as api:
        sk = qa.ok_json(api.get(f"/api/skills/{sid}"), f"GET /api/skills/{sid}")
        assert sk.get("written_without") == ["llm"], "nothing rewrites the skill on its own at startup (DECISIONS 40)"
        _process(cli, sid, rec, "llm-answering")
        sk = qa.ok_json(api.get(f"/api/skills/{sid}"), f"GET /api/skills/{sid}")
        step = qa.ok_json(api.get(f"/api/skills/{sid}/pipeline"), "GET /api/skills/{id}/pipeline")[0]
        rec.save("answering.json", {"skill": {k: sk.get(k) for k in ("id", "status", "title", "written_without")},
                                    "steps": [s.get("title") for s in sk.get("steps", [])], "step": step})
        assert sk.get("written_without") == [], f"a run with the model answering clears it: {sk.get('written_without')}"
        assert step["summary"] != NOTE and "steps · 3D check" in (step["summary"] or ""), f"step 01's usual summary: {step['summary']!r}"
        assert sk["title"] != draft_title, f"the placeholder title {draft_title!r} is replaced by the writer's"
    _ui(sid, "cleared", rec)
