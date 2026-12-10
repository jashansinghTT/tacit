# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import json
import threading

import numpy as np
import pytest

pytest.importorskip("onnxruntime")

from tt_robotics_sim.client import ParityError, PolicyClient, PolicyServerLost, RemoteController  # noqa: E402
from tt_robotics_sim.features import ACT_DIM, CHUNK, OBS_DIM  # noqa: E402
from tt_robotics_sim.policy import PolicyController  # noqa: E402
from tt_robotics_sim.serve import export_onnx, make_server, parity_observations  # noqa: E402


@pytest.fixture(scope="module")
def onnx_policy(tmp_path_factory, tiny_policy):
    out = tmp_path_factory.mktemp("onnx") / "policy.onnx"
    side = export_onnx(tiny_policy["train"]["policy_path"], out)
    return out, side


@pytest.fixture()
def server(tiny_policy):
    srv = make_server(tiny_policy["train"]["policy_path"], port=0)
    th = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    th.start()
    yield srv, f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def test_onnx_matches_torch(onnx_policy, tiny_policy):
    path, side = onnx_policy
    assert path.exists() and side["parity"]["max_abs_err"] < 1e-5
    assert len(side["parity"]["obs"]) == 8 and side["onnx"]["sha256"]
    # The exported chunk is what PolicyController computes in torch.
    ctl = PolicyController(tiny_policy["train"]["policy_path"])
    obs = np.asarray(side["parity"]["obs"][3], dtype=np.float32)
    assert np.allclose(ctl.predict(obs), np.asarray(side["parity"]["reference"][3]), atol=1e-5)
    assert json.loads((path.parent / "policy.onnx.json").read_text())["observation"]["dim"] == OBS_DIM


def test_server_endpoints(server):
    srv, url = server
    c = PolicyClient(url)
    h = c.health()
    assert h["ok"] and h["backend"] == "onnxruntime"
    info = c.info()
    assert info["action"]["horizon"] == CHUNK and info["observation"]["dim"] == OBS_DIM and info["program"]
    out = c.predict(parity_observations(1)[0])
    assert out.shape == (CHUNK, ACT_DIM) and 0 <= out[:, 4].min() and out[:, 4].max() <= 1
    import httpx
    bad = httpx.post(f"{url}/predict", json={"obs": [1, 2, 3]})
    assert bad.status_code == 400 and "obs must be" in bad.json()["error"]
    assert c.parity_check()["ok"]
    c.close()


def test_the_server_follows_the_policy_server_contract(server):
    """docs/POLICY-SERVER.md: /health status, structured /info inputs, /demo with its expected output, /reset."""
    import httpx

    srv, url = server
    h = httpx.get(f"{url}/health").json()
    assert h["status"] == "ok" and h["device"] == "cpu" and h["model"] == "tt-robotics-reference" and h["ok"]
    info = httpx.get(f"{url}/info").json()
    inp = info["inputs"]
    assert inp["cameras"] == [] and inp["state_groups"] == {"obs": OBS_DIM} and inp["fps"] == 30
    assert inp["action_groups"] == {"tcp_delta": 3, "yaw_delta": 1, "gripper": 1} and inp["action_horizon"] == CHUNK
    assert "device" in info["outputs"]["timing_ms"] and any("CPU reference server" in n for n in info["notes"])
    assert "demo" not in info
    demo = httpx.get(f"{url}/demo").json()
    out = httpx.post(f"{url}/predict", json=demo["request"]).json()
    for g, rows in demo["expected"]["actions"].items():
        assert np.allclose(out["actions"][g], rows, atol=1e-4)
    assert demo["request"]["instruction"].startswith("pick bracket, then place left bin")
    assert out["timing_ms"]["device"] == out["timing_ms"]["infer"] <= out["timing_ms"]["total"]
    assert httpx.post(f"{url}/reset", json={}).json() == {"status": "reset"}


def test_contract_requests_are_refused_naming_the_field(server):
    import httpx

    srv, url = server
    obs = [float(v) for v in parity_observations(1)[0]]
    ok = httpx.post(f"{url}/predict", json={"images": {}, "state": {"obs": [obs]}, "instruction": "x"})
    assert ok.status_code == 200 and len(ok.json()["actions"]["gripper"]) == CHUNK
    cases = [({"images": {}, "state": {"obs": obs[:-1]}, "instruction": "x"}, "state 'obs' must be"),
             ({"images": {}, "state": {"joints": obs}, "instruction": "x"}, "exactly the groups ['obs']"),
             ({"images": {"wrist": "x"}, "state": {"obs": obs}, "instruction": "x"}, "unexpected cameras ['wrist']")]
    for body, text in cases:
        r = httpx.post(f"{url}/predict", json=body)
        assert r.status_code == 400 and text in r.json()["detail"], r.json()


def test_parity_refuses_a_different_model(server, tmp_path, tiny_policy):
    from tt_robotics_sim import train_policy

    srv, url = server
    other = train_policy(tiny_policy["demos"].path, tmp_path / "other.pt", epochs=1, seed=7)["policy_path"]
    from tt_robotics_sim.serve import Backend
    srv.backend = Backend(other)          # the server now runs another model under the same /info
    with pytest.raises(ParityError):
        PolicyClient(url).parity_check()


def test_controller_falls_back_then_holds_then_gives_up(server, sort2):
    from tt_robotics_sim.env import SimEnv

    srv, url = server
    env = SimEnv(sort2, seed=3)
    ctl = RemoteController(PolicyClient(url, timeout_s=0.05), max_misses=12)
    for _ in range(3):
        pos, yaw, grip = ctl.act(env)
        env.step_ee(pos, yaw, grip)
    srv.stall_s = 0.2                     # every query now times out
    for _ in range(12):
        pos, yaw, grip = ctl.act(env)
        env.step_ee(pos, yaw, grip)
    assert ctl.fallbacks == 12
    assert ctl.holds >= 12 - (CHUNK - 1)  # once the received chunks run out, the arm holds
    with pytest.raises(PolicyServerLost):
        ctl.act(env)
    assert ctl.client.timeouts == 13


def test_remote_episodes_match_local_ones(server, sort2, tiny_policy):
    from tt_robotics_sim import task
    from tt_robotics_sim.evaluate import evaluate

    srv, url = server
    spec = {**task.default_spec(sort2), "horizon_s_per_task": 3.0}     # short: the tiny policy only times out
    local = evaluate(spec, tiny_policy["train"]["policy_path"], splits=["test_id"], episodes=2, workers=1)
    remote = evaluate(spec, url, splits=["test_id"], episodes=2, workers=1)
    # ONNX Runtime and torch agree to about 1e-6; the closed loop amplifies that only slightly here.
    assert [r["seed"] for r in remote["episodes"]] == [r["seed"] for r in local["episodes"]]
    assert [r["success"] for r in remote["episodes"]] == [r["success"] for r in local["episodes"]]
    assert srv.requests > 0


def test_soak_counts_everything(server, sort2):
    from tt_robotics_sim import task
    from tt_robotics_sim.client import soak

    srv, url = server
    seen = []
    spec = {**task.default_spec(sort2), "horizon_s_per_task": 3.0}
    res = soak(url, spec, seconds=3, on_episode=lambda n, row, st: seen.append(n))
    assert res["episodes"] >= 1 and seen[-1] == res["episodes"]
    assert res["errors"] == 0 and res["timeouts"] == 0 and res["lost"] == 0
    assert res["parity"]["ok"] and res["queries"] > 50
    assert res["latency_ms"]["p50"] <= res["latency_ms"]["p99"]
    assert res["success"]["n"] == res["episodes"]


def test_a_dead_server_fails_the_episode_not_the_run(sort2):
    from tt_robotics_sim.client import PolicyClient
    from tt_robotics_sim.runner import run_episode

    r = run_episode(sort2, "remote", 3_000_000, remote_client=PolicyClient("http://127.0.0.1:9", timeout_s=0.05),
                    max_seconds=5)
    assert not r["success"] and r["reason"] == "policy server unavailable"
    assert r["remote"]["fallbacks"] >= 30


def test_without_onnx_the_server_serves_torch_and_says_so(monkeypatch, tmp_path, tiny_policy):
    import shutil
    import sys

    from tt_robotics_sim.control import Unsupported
    from tt_robotics_sim.exports import export

    pol = tmp_path / "best.pt"
    shutil.copyfile(tiny_policy["train"]["policy_path"], pol)
    monkeypatch.setitem(sys.modules, "onnx", None)               # as in an install without the serve extra
    srv = make_server(pol, port=0)
    th = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    th.start()
    try:
        c = PolicyClient(f"http://127.0.0.1:{srv.server_address[1]}")
        assert c.health()["backend"] == "torch"
        info = c.info()
        assert "serving with torch" in info["note"]
        assert c.parity_check()["ok"]                            # still checked, against torch itself
        c.close()
    finally:
        srv.shutdown()
        srv.server_close()
    with pytest.raises(Unsupported, match="onnx package"):
        export(tmp_path, "onnx", tmp_path / "out")
