# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Robot v2 API (CONTRACT 3) with tiny parameters: jobs, artifacts on disk, the queue, pipeline state."""
from __future__ import annotations

import io
import time
import zipfile

import pytest
from fastapi.testclient import TestClient

from tt_robotics import config
from tt_robotics.people import consent
from tt_robotics.storage import new_id, save_skill

pytest.importorskip("tt_robotics_sim")

PROGRAM = [{"op": "pick", "object": "bracket"}, {"op": "place", "target": "left bin"},
           {"op": "pick", "object": "bolt"}, {"op": "place", "target": "right bin"}]
TINY_TRAIN = {"steps": 20, "seeds": 1, "batch": 64, "val_every": 10, "sim_val_every": 10, "sim_val_episodes": 1,
              "sim_val_workers": 1}


def _skill() -> str:
    sid = new_id("sk")
    save_skill({"id": sid, "title": "Sort two parts", "status": "ready", "steps": [], "robot": {"program": PROGRAM},
                "consent": consent(True, by="the expert"),
                "created_at": "2026-11-30T00:00:00Z"}, create=True)
    return sid


@pytest.fixture(scope="module")
def api():
    from tt_robotics.app import app
    with TestClient(app) as client:
        yield client


def _wait(api, job_id, timeout=300):
    t0 = time.time()
    while time.time() - t0 < timeout:
        j = api.get(f"/api/jobs/{job_id}").json()
        if j["status"] in ("done", "failed", "cancelled"):
            return j
        time.sleep(0.2)
    raise AssertionError(f"job {job_id} did not finish: {j}")


@pytest.fixture(scope="module")
def pipeline(api):
    """task check -> dataset -> train -> eval -> export on one skill, once for the module."""
    from tt_robotics_sim import task as T

    sid = _skill()
    out = {"skill_id": sid}
    # DECISIONS 36: four episodes must not depend on luck: privileged observations, nominal scene.
    assert api.put(f"/api/v2/robot/{sid}/task", json=T.v1_spec(PROGRAM, sid)).status_code == 200
    r = api.post(f"/api/v2/robot/{sid}/task/check", json={"episodes": 2}).json()
    out["check"] = _wait(api, r["job_id"])
    # 8 demonstrations: DART keeps about 5, so training's 2 never hang on one episode (DECISIONS 36).
    r = api.post(f"/api/v2/robot/{sid}/datasets", json={"episodes": 8, "workers": 2}).json()
    out["dataset_id"] = r["dataset_id"]
    out["dataset_job"] = _wait(api, r["job_id"])
    r = api.post(f"/api/v2/robot/datasets/{out['dataset_id']}/train", json=TINY_TRAIN).json()
    out["run_id"] = r["run_id"]
    out["train_job"] = _wait(api, r["job_id"])
    r = api.post("/api/v2/robot/evals", json={"skill_id": sid, "target": out["run_id"], "splits": ["test-id"],
                                              "episodes": 2, "workers": 2, "baseline": "scripted"}).json()
    out["eval_id"] = r["eval_id"]
    out["eval_job"] = _wait(api, r["job_id"])
    r = api.post("/api/v2/robot/exports", json={"source": out["dataset_id"], "format": "lerobot-v21"}).json()
    out["export_id"] = r["export_id"]
    out["export_job"] = _wait(api, r["job_id"])
    return out


def test_task_get_put_and_validation(api):
    sid = _skill()
    spec = api.get(f"/api/v2/robot/{sid}/task").json()
    assert spec["version"] == 1 and spec["program"] == PROGRAM and spec["skill_id"] == sid
    spec["scene"]["spawn"]["x"] = [0.33, 0.49]
    saved = api.put(f"/api/v2/robot/{sid}/task", json=spec).json()
    assert saved["scene"]["spawn"]["x"] == [0.33, 0.49]
    assert (config.SKILLS / sid / "robot" / "task.json").exists()
    assert api.get(f"/api/v2/robot/{sid}/task").json()["scene"]["spawn"]["x"] == [0.33, 0.49]
    bad = api.put(f"/api/v2/robot/{sid}/task", json={**spec, "version": 7})
    assert bad.status_code == 400 and bad.json()["error"]["code"] == "bad_task"
    assert api.get("/api/v2/robot/sk_missing00/task").status_code == 404


def test_task_check_job(pipeline):
    j = pipeline["check"]
    assert j["status"] == "done" and j["kind"] == "task_check"
    assert set(j["result"]["splits"]) == {"train", "val", "test_id"} and j["result"]["ok"]   # v1 spec: no test_ood
    assert all(r["n"] == 2 and len(r["ci"]) == 2 for r in j["result"]["splits"].values())


def test_dataset_job_and_manifest(api, pipeline):
    j = pipeline["dataset_job"]
    assert j["status"] == "done" and [s["name"] for s in j["stages"]] == ["generate", "validate"]
    m = api.get(f"/api/v2/robot/datasets/{pipeline['dataset_id']}").json()
    for k in ("id", "skill_id", "task_hash", "episodes", "kept", "generator", "frames", "robot_hours", "size_bytes",
              "formats", "lerobot_validated", "path", "created_at"):
        assert k in m, k
    assert m["status"] == "done" and m["episodes"] == 8 and m["lerobot_validated"]
    assert m["generator"]["n"] == 8 and m["skill_id"] == pipeline["skill_id"]
    d = config.SKILLS / pipeline["skill_id"] / "robot" / "datasets" / pipeline["dataset_id"]
    assert (d / "manifest.json").exists() and (d / "lerobot" / "meta" / "info.json").exists()


def test_train_job_run_and_metrics(api, pipeline):
    assert pipeline["train_job"]["status"] == "done", pipeline["train_job"].get("error")
    run = api.get(f"/api/v2/robot/runs/{pipeline['run_id']}").json()
    for k in ("id", "dataset_id", "policy", "config", "device", "seeds", "best", "files", "status", "created_at"):
        assert k in run, k
    assert run["status"] == "done" and run["device"] == "cpu" and run["best"]["sim_val"]["n"] == 1
    rows = api.get(f"/api/v2/robot/runs/{pipeline['run_id']}/metrics").json()["rows"]
    assert rows[-1]["step"] == 20 and set(rows[0]) == {"seed", "step", "loss", "val_loss", "lr", "sim_val_k",
                                                      "sim_val_n", "samples_per_s"}
    assert pipeline["train_job"]["result"]["run_id"] == pipeline["run_id"]


def test_eval_job_is_paired_with_intervals(api, pipeline):
    assert pipeline["eval_job"]["status"] == "done", pipeline["eval_job"].get("error")
    ev = api.get(f"/api/v2/robot/evals/{pipeline['eval_id']}").json()
    assert ev["target"] == pipeline["run_id"] and ev["baseline"] == "scripted"
    s = ev["splits"][0]
    assert s["name"] == "test_id" and s["n"] == 2 and len(s["ci"]) == 2
    assert s["baseline"]["n"] == 2 and s["paired"]["mcnemar_p"] <= 1.0
    assert isinstance(s["failures"], dict) and isinstance(s["time_to_success_s"], list)
    csv = api.get(ev["episodes_url"])
    assert csv.status_code == 200 and csv.text.startswith("split,arm,seed,success")


def test_export_job_and_download(api, pipeline):
    assert pipeline["export_job"]["status"] == "done", pipeline["export_job"].get("error")
    ex = api.get(f"/api/v2/robot/exports/{pipeline['export_id']}").json()
    assert ex["format"] == "lerobot-v21" and ex["validation"]["ok"]
    assert all({"path", "bytes", "sha256"} <= set(f) for f in ex["files"])
    assert any(f["path"] == "meta/episodes_stats.jsonl" for f in ex["files"])
    z = api.get(f"/api/v2/robot/artifacts/{pipeline['export_id']}/download")
    assert z.status_code == 200
    assert "meta/info.json" in zipfile.ZipFile(io.BytesIO(z.content)).namelist()
    best = api.get(f"/api/v2/robot/artifacts/{pipeline['run_id']}/download")
    assert best.status_code == 200 and len(best.content) > 100_000
    assert api.get(f"/api/v2/robot/artifacts/{pipeline['run_id']}/download?file=../../skill.json").status_code == 404


def test_overview_and_pipeline_state(api, pipeline):
    from tt_robotics.robot.api import pipeline_state

    sid = pipeline["skill_id"]
    ov = api.get(f"/api/v2/robot/{sid}").json()
    assert ov["program"] == PROGRAM and ov["task"]["check"]["ok"]
    assert [d["id"] for d in ov["datasets"]] == [pipeline["dataset_id"]]
    assert ov["runs"][0]["id"] == pipeline["run_id"] and ov["evals"][0]["id"] == pipeline["eval_id"]
    assert set(ov["presets"]) == {"quick", "realistic"}
    st = pipeline_state(sid)
    assert list(st) == ["task", "dataset", "train", "eval", "export", "deploy"]
    for v in st.values():
        assert {"status", "job_id", "summary", "runs_on", "cli", "run"} <= set(v)
        assert set(v["cli"]) == {"verb", "args", "opts"}
    assert st["dataset"]["status"] == "done" and "kept" in st["dataset"]["summary"]
    assert st["train"]["cli"] == {"verb": "train", "args": [pipeline["dataset_id"]], "opts": {"steps": 20000, "seeds": 3}}
    assert st["train"]["run"]["path"] == f"/api/v2/robot/datasets/{pipeline['dataset_id']}/train"
    assert st["eval"]["run"]["params"]["target"] == pipeline["run_id"]
    assert st["deploy"]["run"] == {"method": "POST", "path": "/api/v2/robot/deploy",
                                   "params": {"run_id": pipeline["run_id"], "target": "cpu", "port": 21031}}


def test_pipeline_state_of_a_fresh_skill():
    from tt_robotics.robot.api import pipeline_state

    st = pipeline_state(_skill())
    assert st["task"]["status"] == "idle" and st["task"]["cli"]["verb"] == "task check"
    assert st["dataset"]["run"]["params"]["preset"] == "realistic"
    for key in ("train", "eval", "export", "deploy"):          # nothing to run them on yet
        assert st[key]["cli"] is None and st[key]["run"] is None, key
    assert st["train"]["summary"] == "Build a dataset first"


def test_jobs_carry_their_command_and_log(pipeline):
    sid, ds = pipeline["skill_id"], pipeline["dataset_id"]
    assert pipeline["dataset_job"]["cli"] == f"tt robotics demo dataset build {sid} --episodes 8 --workers 2"
    assert pipeline["dataset_job"]["argv"][:5] == ["tt", "robotics", "demo", "dataset", "build"]
    assert pipeline["train_job"]["cli"] == (f"tt robotics demo train {ds} --steps 20 --seeds 1 --batch 64 --val-every 10 "
                                            "--sim-val-every 10 --sim-val-episodes 1")
    assert pipeline["eval_job"]["cli"] == (f"tt robotics demo eval {pipeline['run_id']} --skill {sid} --split test-id "
                                           "--episodes 2 --baseline scripted --workers 2")
    assert pipeline["export_job"]["cli"] == f"tt robotics demo export {ds} --format lerobot-v21"
    assert pipeline["check"]["cli"] == f"tt robotics demo task check {sid} --episodes 2"
    texts = [line["text"] for line in pipeline["train_job"]["log_tail"]]
    assert any("simulated validation" in t for t in texts)
    assert [s["label"] for s in pipeline["dataset_job"]["stages"]] == ["Generate demonstrations",
                                                                     "Validate the LeRobot dataset"]


def test_cancel_stops_a_dataset_build(api):
    sid = _skill()
    r = api.post(f"/api/v2/robot/{sid}/datasets", json={"episodes": 400, "workers": 2}).json()
    t0 = time.time()
    while api.get(f"/api/jobs/{r['job_id']}").json()["status"] != "running" and time.time() - t0 < 60:
        time.sleep(0.1)
    time.sleep(1.0)
    assert api.post(f"/api/jobs/{r['job_id']}/cancel").status_code == 200
    j = _wait(api, r["job_id"], timeout=60)
    assert j["status"] == "cancelled"
    assert api.get(f"/api/v2/robot/datasets/{r['dataset_id']}").json()["status"] == "cancelled"


@pytest.mark.parametrize("method, path, body, status", [
    ("post", "/api/v2/robot/datasets/{ds}/train", {"device": "tt:0"}, 501),
    ("post", "/api/v2/robot/datasets/{ds}/train", {"policy": "gr00t"}, 501),
    ("post", "/api/v2/robot/datasets/{ds}/train", {"steps": "many"}, 400),
    ("post", "/api/v2/robot/exports", {"source": "{ds}", "format": "gr00t"}, 501),
    ("post", "/api/v2/robot/exports", {"source": "{ds}", "format": "onnx"}, 400),          # onnx exports a run
    ("post", "/api/v2/robot/exports", {"source": "{sk}", "format": "onnx"}, 400),          # a skill: lerobot/mcap
    ("post", "/api/v2/robot/exports", {"source": "{sk}", "format": "lerobot", "include_video": True}, 501),
    ("post", "/api/v2/robot/exports", {"source": "{ds}", "format": "tarball"}, 400),
    ("post", "/api/v2/robot/evals", {"skill_id": "{sk}", "target": "gr00t"}, 501),
    ("post", "/api/v2/robot/evals", {"skill_id": "{sk}", "target": "scripted", "splits": ["holdout"]}, 400),
    ("post", "/api/v2/robot/evals", {"skill_id": "{sk}", "target": "tr_nothere"}, 400),
    ("post", "/api/v2/robot/{sk}/datasets", {"cameras": ["exterior"]}, 501),
    ("post", "/api/v2/robot/{sk}/datasets", {"episodes": 1}, 400),
])
def test_refusals_use_the_error_envelope(api, pipeline, method, path, body, status):
    fill = {"ds": pipeline["dataset_id"], "sk": pipeline["skill_id"]}
    path = path.format(**fill)
    body = {k: (v.format(**fill) if isinstance(v, str) else v) for k, v in body.items()}
    r = getattr(api, method)(path, json=body)
    assert r.status_code == status, r.text
    e = r.json()["error"]
    assert e["code"] in ("unsupported", "bad_request") and e["message"]
    if status == 501:
        assert e["detail"]["next_step"]


def test_export_without_the_format_package(api, pipeline, monkeypatch):
    """Without onnx/mcap_ros2 installed, a malformed export is still 400 and only a well-formed one is 501."""
    import importlib.util

    real = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, "find_spec",
                        lambda name, *a, **k: None if name in ("onnx", "mcap_ros2") else real(name, *a, **k))
    post = lambda body: api.post("/api/v2/robot/exports", json=body)   # noqa: E731
    assert post({"source": pipeline["dataset_id"], "format": "onnx"}).status_code == 400     # onnx exports a run
    assert post({"source": "tr_nothere", "format": "onnx"}).status_code == 404
    for body in ({"source": pipeline["run_id"], "format": "onnx"}, {"source": pipeline["dataset_id"], "format": "mcap"}):
        r = post(body)
        assert r.status_code == 501, r.text
        e = r.json()["error"]
        assert e["code"] == "unsupported" and "not installed" in e["message"] and e["detail"]["next_step"]


def _demonstrated_skill(twin: bool = True) -> str:
    """A processed skill with the files perception leaves: tracks.json and twin.json (one hand, 20 frames)."""
    from tt_robotics.storage import tracks_path, twin_path, write_json

    sid = _skill()
    hand = [[0.0, 0.0, 0.0]] + [[0.02 * (j % 4 + 1), 0.0, 0.01 * (j // 4) - 0.02] for j in range(20)]
    frames = [{"t": round(i * 0.1, 1), "body": None, "gaze": {"origin": [0, 0.4, 0.1], "target": [0.1, 0, -0.2], "label": "vase"},
               "hands": {"left": None, "right": [[x + 0.01 * i, y, z] for x, y, z in hand]}, "objects": []}
              for i in range(20)]
    if twin:
        write_json(twin_path(sid), {"fps": 10, "frames": frames, "up": [0, 1, 0],
                                    "camera": {"f": 900.0, "cx": 640.0, "cy": 360.0, "position": [0, 0.3, 1.0]}})
    write_json(tracks_path(sid), {"fps": 10.0, "width": 1280, "height": 720,
                                  "frames": [{"t": f["t"], "objects": [{"label": "vase", "score": 0.9,
                                                                        "box": [10.0, 20.0, 50.0, 90.0]}]} for f in frames]})
    return sid


@pytest.mark.parametrize("fmt", ["lerobot", "mcap"])
def test_export_the_experts_demonstration(api, fmt):
    """A skill exports as the expert's own demonstration (research S0): hands, gaze, objects, steps; no video."""
    if fmt == "mcap":
        pytest.importorskip("mcap_ros2")
    sid = _demonstrated_skill()
    r = api.post("/api/v2/robot/exports", json={"source": sid, "format": fmt})
    assert r.status_code == 200, r.text
    j = _wait(api, r.json()["job_id"], timeout=120)
    assert j["status"] == "done", j.get("error")
    assert j["cli"] == f"tt robotics demo export {sid} --format {fmt}"
    ex = api.get(f"/api/v2/robot/exports/{r.json()['export_id']}").json()
    assert ex["source"] == sid and ex["format"] == fmt and ex["validation"]["ok"]
    assert ex["demonstration"] == {"frames": 20, "fps": 10.0, "side": "right", "tracked": {"hand": 1.0, "gaze": 1.0}}
    paths = [f["path"] for f in ex["files"]]
    assert ("meta/info.json" in paths) if fmt == "lerobot" else (paths == ["demonstration.mcap"])
    assert not any(p.endswith(".mp4") for p in paths)
    if fmt == "mcap":
        assert {t["topic"]: t["messages"] for t in ex["topics"]}["/tt_robotics/hand/right/wrist"] == 20


def test_a_demonstration_export_refuses_what_it_cannot_honestly_write(api):
    from tt_robotics.storage import load_skill

    post = lambda body: api.post("/api/v2/robot/exports", json=body)   # noqa: E731
    assert post({"source": "sk_nothere", "format": "lerobot"}).status_code == 404
    no_twin = _demonstrated_skill(twin=False)
    r = post({"source": no_twin, "format": "lerobot"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_ready"
    assert r.json()["error"]["detail"]["next_step"] == f"tt robotics demo skill process {no_twin}"
    sid = _demonstrated_skill()
    save_skill({**load_skill(sid), "consent": consent(False)})
    r = post({"source": sid, "format": "lerobot"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "consent_required"
    save_skill({**load_skill(sid), "consent": consent(True, by="the expert"), "status": "draft"})
    r = post({"source": sid, "format": "lerobot"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "skill_not_ready"


def _watch(api, ws_path: str) -> list[dict]:
    msgs = []
    with api.websocket_connect(ws_path) as ws:
        while True:
            msgs.append(ws.receive_json())
            if msgs[-1]["type"] in ("done", "error"):
                return msgs


def test_watch_replays_the_evaluated_episode(api, pipeline):
    """DECISIONS 38: Watch re-runs an eval's episode (split, seed, variation, noise, policy) and says it matches."""
    import csv

    ev = pipeline["eval_id"]
    text = api.get(f"/api/v2/robot/artifacts/{ev}/download?file=episodes.csv").text
    rows = list(csv.DictReader(io.StringIO(text)))
    assert {r["arm"] for r in rows} == {"target", "baseline"}
    for row in rows:
        r = api.post(f"/api/v2/robot/evals/{ev}/watch",
                     json={"split": row["split"], "seed": int(row["seed"]), "arm": row["arm"], "realtime": False})
        assert r.status_code == 200, r.text
        w = r.json()
        assert w["ws"] == f"/ws/robot/{w['run_id']}" and w["episode"]["seed"] == int(row["seed"])
        msgs = _watch(api, w["ws"])
        assert msgs[0]["type"] == "meta" and msgs[0]["episode"] == {"eval_id": ev, "split": row["split"],
                                                                    "seed": int(row["seed"]), "arm": row["arm"]}
        done = msgs[-1]
        assert done["type"] == "done" and done["steps"] == int(row["steps"]), done
        assert done["trial"]["matches"] and done["trial"]["message"] == "matches the evaluated trial", done["trial"]
        assert sum(m["type"] == "state" for m in msgs) == done["steps"] + 1


def test_watch_refuses_what_it_cannot_replay_faithfully(api, pipeline):
    from tt_robotics.robot import runs

    ev = pipeline["eval_id"]
    post = lambda body, e=ev: api.post(f"/api/v2/robot/evals/{e}/watch", json=body)   # noqa: E731
    assert post({"seed": 3_000_000}, "ev_nothere").status_code == 404
    assert post({"seed": "first"}).status_code == 400
    r = post({"split": "test_id", "seed": 7})
    assert r.status_code == 400 and "no target episode on test_id with seed 7" in r.json()["error"]["message"]
    # An eval from before task.json was kept replays against the current task only while it is the same task.
    d = runs.find(ev)[1]
    kept = (d / "task.json").read_text()
    (d / "task.json").unlink()
    try:
        assert post({"seed": 3_000_000, "realtime": False}).status_code == 200
        sid = pipeline["skill_id"]
        spec = api.get(f"/api/v2/robot/{sid}/task").json()
        changed = {**spec, "horizon_s_per_task": spec["horizon_s_per_task"] + 1}
        assert api.put(f"/api/v2/robot/{sid}/task", json=changed).status_code == 200
        try:
            r = post({"seed": 3_000_000})
            assert r.status_code == 409 and "the task changed since" in r.json()["error"]["message"]
        finally:
            assert api.put(f"/api/v2/robot/{sid}/task", json=spec).status_code == 200
    finally:
        (d / "task.json").write_text(kept)


def _mimic_skill(program, n_steps: int = 3) -> str:
    """A processed skill whose twin shows the expert doing the task `n_steps` times: reach, close, carry, release."""
    import numpy as np

    from tt_robotics.storage import twin_path, write_json

    sid = new_id("sk")
    frames, steps = [], []
    rest, release = np.array([0.0, 0.15, -0.3]), np.array([0.2, 0.02, -0.4])
    for k in range(n_steps):
        grasp = np.array([-0.2 + 0.05 * k, 0.0, -0.35])
        for i in range(40):
            tc = i / 10
            if tc < 1.5:
                w, ap = rest + (grasp - rest) * tc / 1.5, 0.06
            elif tc < 1.8:
                w, ap = grasp, 0.015
            elif tc < 3.4:
                a = (tc - 1.8) / 1.6
                w, ap = grasp + (release - grasp) * a + [0, 0.12 * np.sin(np.pi * a), 0], 0.015
            else:
                w, ap = release + (rest - release) * (tc - 3.4) / 0.6, 0.06
            lm = np.zeros((21, 3))
            for j, z in zip((5, 9, 13, 17), (-0.03, -0.01, 0.01, 0.03)):
                lm[j:j + 4] = [[0.09 + 0.025 * q, 0, z] for q in range(4)]
            lm[4] = lm[8] + [0.0, 0.0, -ap]
            frames.append({"t": round(k * 4 + tc, 2), "body": None, "gaze": None, "objects": [],
                           "hands": {"left": None, "right": (lm + w).tolist()}})
        steps.append({"index": k + 1, "title": "Put the part in the bin", "t_start": k * 4 + 1.5, "t_end": k * 4 + 3.5})
    save_skill({"id": sid, "title": "Put the part in the bin", "status": "ready", "steps": steps,
                "robot": {"program": program}, "consent": consent(True, by="the expert"),
                "created_at": "2026-11-30T00:00:00Z"}, create=True)
    write_json(twin_path(sid), {"fps": 10, "frames": frames, "camera": {"position": [0.0, 0.4, 1.0]}})
    return sid


@pytest.mark.parametrize("source", ["human", "mix"])
def test_a_dataset_from_the_experts_own_motion(api, source):
    """--source human: demonstrations generated from the expert's recorded reach and carry (research S2)."""
    from tt_robotics_sim import task as T

    sid = _mimic_skill(PROGRAM[:2])
    assert api.put(f"/api/v2/robot/{sid}/task", json=T.v1_spec(PROGRAM[:2], sid)).status_code == 200
    r = api.post(f"/api/v2/robot/{sid}/datasets", json={"episodes": 4, "workers": 2, "source": source})
    assert r.status_code == 200, r.text
    j = _wait(api, r.json()["job_id"])
    assert j["status"] == "done", j.get("error")
    assert j["cli"] == f"tt robotics demo dataset build {sid} --episodes 4 --workers 2 --source {source}"
    m = api.get(f"/api/v2/robot/datasets/{r.json()['dataset_id']}").json()
    assert m["source"] == source and m["lerobot_validated"] and m["kept"] >= 2
    assert "human" in m["by_source"] and (("scripted" in m["by_source"]) == (source == "mix"))
    assert m["human"]["skill_id"] == sid and len(m["human"]["by_cycle"]) == 3


def test_a_dataset_from_the_experts_motion_refuses_without_a_usable_demonstration(api):
    no_twin = _skill()
    r = api.post(f"/api/v2/robot/{no_twin}/datasets", json={"episodes": 4, "source": "human"})
    assert r.status_code == 409 and r.json()["error"]["detail"]["next_step"] == f"tt robotics demo skill process {no_twin}"
    mismatched = _mimic_skill(PROGRAM)                 # 3 steps, 2 pick-and-place tasks
    r = api.post(f"/api/v2/robot/{mismatched}/datasets", json={"episodes": 4, "source": "human"})
    assert r.status_code == 409 and "do not line up" in r.json()["error"]["message"]
    assert r.json()["error"]["detail"]["next_step"] == f"tt robotics demo dataset build {mismatched} --source scripted"


def test_queue_runs_cpu_jobs_one_at_a_time(api):
    sid = _skill()
    a = api.post(f"/api/v2/robot/{sid}/datasets", json={"episodes": 3, "workers": 1}).json()
    b = api.post(f"/api/v2/robot/{sid}/datasets", json={"episodes": 3, "workers": 1}).json()
    _wait(api, a["job_id"])
    _wait(api, b["job_id"])
    ma = api.get(f"/api/v2/robot/datasets/{a['dataset_id']}").json()
    mb = api.get(f"/api/v2/robot/datasets/{b['dataset_id']}").json()
    first, second = sorted((ma, mb), key=lambda m: m["started_at"])
    assert first["finished_at"] <= second["started_at"]


def test_v1_robot_routes_unchanged(api):
    sid = _skill()
    r = api.get(f"/api/robot/{sid}").json()
    assert r["program"] == PROGRAM and r["policy"]["status"] == "untrained"


def _free_port() -> int:
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_deploy_serves_checks_and_stops(api, pipeline):
    pytest.importorskip("onnxruntime")
    from tt_robotics.robot import deploy
    from tt_robotics.robot.api import pipeline_state

    port = _free_port()
    r = api.post("/api/v2/robot/deploy", json={"run_id": pipeline["run_id"], "port": port}).json()
    j = _wait(api, r["job_id"], timeout=120)
    assert j["status"] == "done", j.get("error")
    assert j["cli"] == f"tt robotics demo deploy {pipeline['run_id']} --port {port}"
    d = api.get("/api/v2/robot/deploy").json()
    assert d["run_id"] == pipeline["run_id"] and d["healthy"] and d["url"] == f"http://127.0.0.1:{port}"
    assert d["parity"]["ok"] and d["parity"]["max_abs_err"] <= 1e-4
    assert 0 < d["latency_ms"]["p50"] <= d["latency_ms"]["p99"]
    st = pipeline_state(pipeline["skill_id"])["deploy"]
    assert st["status"] == "done" and "parity" in st["summary"]
    pid = deploy.current()["pid"]
    stopped = api.delete("/api/v2/robot/deploy").json()
    assert stopped["healthy"] is False and stopped["stopped_at"]
    assert not deploy._alive(pid)
    assert api.post("/api/v2/robot/deploy/soak", json={"minutes": 1}).status_code == 409   # nothing deployed
    bad = api.post("/api/v2/robot/deploy", json={"run_id": pipeline["run_id"], "target": "tt:0"})
    assert bad.status_code == 501 and bad.json()["error"]["detail"]["next_step"]


class _Launched(Exception):
    """start() got past the port check and launched the new server."""


def _old_server(port: int, linger_s: float):
    """A process that passes for our policy server on `port`. On SIGTERM it exits at once, but a forked child keeps
    its socket for `linger_s`: the port outlives the process check, as it can when the app runs niced under load."""
    import subprocess
    import sys

    code = ("import os, signal, socket, time\n"
            "s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)\n"
            f"s.bind(('127.0.0.1', {port})); s.listen()\n"
            "def bye(*_):\n"
            "    if os.fork() == 0:\n"
            f"        time.sleep({linger_s}); os._exit(0)\n"
            "    os._exit(0)\n"
            "signal.signal(signal.SIGTERM, bye)\n"
            "print('ready', flush=True)\n"
            "while True: time.sleep(1)\n")
    proc = subprocess.Popen([sys.executable, "-c", code, "tt_robotics_sim.serve"], stdout=subprocess.PIPE)
    assert proc.stdout.readline().strip() == b"ready"
    return proc


def test_redeploy_waits_for_its_own_server_to_let_go_of_the_port(pipeline, monkeypatch, tmp_path):
    """qa on 3bdf2bc: deploying a run twice stopped our own server, then called the port foreign because its
    socket outlived the process check. Now the port of our own deployment gets time to be released."""
    import subprocess

    from tt_robotics.robot import deploy
    from tt_robotics.storage import write_json

    monkeypatch.setattr(deploy, "state_path", lambda: tmp_path / "deploy.json")
    port = _free_port()
    old = _old_server(port, linger_s=2.0)
    write_json(tmp_path / "deploy.json", {"id": "dp_old", "run_id": pipeline["run_id"], "port": port, "pid": old.pid,
                                          "url": f"http://127.0.0.1:{port}"})

    def launched(*a, **k):
        raise _Launched

    monkeypatch.setattr(subprocess, "Popen", launched)
    said: list[str] = []
    t0 = time.monotonic()
    try:
        with pytest.raises(_Launched):
            deploy.start(pipeline["run_id"], port, log=said.append)
    finally:
        old.wait(timeout=10)
    assert said == [f"Stopping the deployment of {pipeline['run_id']} first"]
    assert time.monotonic() - t0 >= 1.0                    # it waited for the old socket, then went ahead


def test_a_port_tt_robotics_never_used_is_still_refused_at_once(pipeline, monkeypatch, tmp_path):
    import socket

    from tt_robotics.robot import deploy

    monkeypatch.setattr(deploy, "state_path", lambda: tmp_path / "deploy.json")       # nothing deployed
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        port = s.getsockname()[1]
        t0 = time.monotonic()
        with pytest.raises(RuntimeError, match=f"port {port} is in use by something TT-Robotics did not start"):
            deploy.start(pipeline["run_id"], port, log=lambda m: None)
        assert time.monotonic() - t0 < 2.0


def test_unedited_run_params_preview_the_steps_own_command(api, pipeline):
    """POST /api/pipeline/preview with a step's own run.params gives that step's command (DECISIONS 25)."""
    sid = pipeline["skill_id"]
    steps = {s["key"]: s for s in api.get(f"/api/skills/{sid}/pipeline").json()}
    for key in ("task", "dataset", "train", "eval", "export", "deploy"):
        st = steps[key]
        assert st["run"], key
        pv = api.post("/api/pipeline/preview", json={"skill_id": sid, "key": key, "params": st["run"]["params"]}).json()
        assert pv["command"] == st["command"], (key, pv, st["command"])
        assert pv["unrendered"] == [] and pv["missing"] == [], key


def test_a_step_run_from_its_panel_shows_the_previewed_command(api, pipeline):
    """Running a step with its own params (export: quick): the job's command is the step's command."""
    sid = pipeline["skill_id"]
    st = {s["key"]: s for s in api.get(f"/api/skills/{sid}/pipeline").json()}["export"]
    r = api.post(st["run"]["path"], json=st["run"]["params"]).json()
    j = _wait(api, r["job_id"])
    assert j["cli"] == st["command"]


def test_mcap_and_onnx_exports(api, pipeline):
    pytest.importorskip("mcap_ros2")
    pytest.importorskip("onnxruntime")
    r = api.post("/api/v2/robot/exports", json={"source": pipeline["dataset_id"], "format": "mcap"}).json()
    assert _wait(api, r["job_id"])["status"] == "done"
    ex = api.get(f"/api/v2/robot/exports/{r['export_id']}").json()
    assert ex["validation"]["ok"] and ex["validation"]["detail"]["files_read_back"] == len(ex["files"])
    assert {t["topic"] for t in ex["topics"]} >= {"/joint_states", "/tf", "/tt_robotics/joint_command"}
    assert all(t["messages"] > 0 for t in ex["topics"])
    r = api.post("/api/v2/robot/exports", json={"source": pipeline["run_id"], "format": "onnx"}).json()
    j = _wait(api, r["job_id"])
    assert j["status"] == "done" and j["cli"] == f"tt robotics demo export {pipeline['run_id']} --format onnx"
    ex = api.get(f"/api/v2/robot/exports/{r['export_id']}").json()
    assert ex["validation"]["ok"] and ex["validation"]["detail"]["max_abs_err"] <= 1e-4
    assert {f["path"] for f in ex["files"]} == {"policy.onnx", "policy.onnx.json"}


def test_train_with_dagger(api, pipeline):
    body = {**TINY_TRAIN, "steps": 10, "dagger": 1, "dagger_episodes": 2, "dagger_steps": 6}
    r = api.post(f"/api/v2/robot/datasets/{pipeline['dataset_id']}/train", json=body).json()
    j = _wait(api, r["job_id"])
    assert j["status"] == "done", j.get("error")
    run = api.get(f"/api/v2/robot/runs/{r['run_id']}").json()
    assert len(run["dagger"]) == 1 and run["dagger"][0]["student_rollouts"]["n"] > 0
    assert any("DAgger round 1" in line["text"] for line in j["log_tail"])


def test_cancelling_a_v1_training_never_leaves_it_training(api):
    sid = _skill()
    r = api.post(f"/api/robot/{sid}/train", json={"demos": 400, "epochs": 30}).json()
    t0 = time.time()
    while api.get(f"/api/jobs/{r['job_id']}").json()["status"] != "running" and time.time() - t0 < 120:
        time.sleep(0.1)
    time.sleep(1.0)
    assert api.post(f"/api/jobs/{r['job_id']}/cancel").status_code == 200
    j = _wait(api, r["job_id"], timeout=120)
    assert j["status"] == "cancelled"
    pol = api.get(f"/api/robot/{sid}").json()["policy"]
    assert pol["status"] == "untrained" and "cancelled" in pol["note"]


def test_export_needs_the_experts_consent(api, pipeline):
    from tt_robotics.storage import load_skill
    sk = load_skill(pipeline["skill_id"])
    save_skill({**sk, "consent": consent(False)})
    try:
        r = api.post("/api/v2/robot/exports", json={"source": pipeline["dataset_id"], "format": "npz"})
        assert r.status_code == 409 and r.json()["error"]["code"] == "consent_required"
    finally:
        save_skill({**load_skill(pipeline["skill_id"]), "consent": consent(True, by="the expert")})


def test_robot_steps_wait_for_the_processed_skill(api):
    """DECISIONS 34: an unprocessed skill gets no robot number, not even from a placeholder program."""
    from tt_robotics.robot.api import pipeline_state

    sid = new_id("sk")
    save_skill({"id": sid, "title": "Not processed", "status": "draft", "steps": [], "robot": {},
                "consent": consent(True, by="the expert"), "created_at": "2026-11-30T00:00:00Z"}, create=True)
    st = pipeline_state(sid)
    for key in ("task", "dataset", "train", "eval", "export", "deploy"):
        assert st[key]["status"] == "waiting" and st[key]["run"] is None and st[key]["cli"] is None, key
        assert st[key]["summary"] == "Needs 01: process the video"
    for method, path, body in [("post", f"/api/v2/robot/{sid}/task/check", {"episodes": 2}),
                               ("post", f"/api/v2/robot/{sid}/datasets", {"episodes": 2}),
                               ("put", f"/api/v2/robot/{sid}/task", {"version": 1, "program": PROGRAM}),
                               ("post", "/api/v2/robot/evals", {"skill_id": sid, "target": "scripted"})]:
        r = getattr(api, method)(path, json=body)
        assert r.status_code == 409, (path, r.text)
        e = r.json()["error"]
        assert e["code"] == "skill_not_ready" and e["detail"]["next_step"] == f"tt robotics demo skill process {sid}"
    steps = {s["key"]: s for s in api.get(f"/api/skills/{sid}/pipeline").json()}
    assert steps["task"]["status"] == "waiting" and steps["task"]["run"] is None
