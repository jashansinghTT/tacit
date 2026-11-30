import json
import threading

import numpy as np
import pytest

pytest.importorskip("onnxruntime")

from tacit_sim.client import ParityError, PolicyClient, PolicyServerLost, RemoteController  # noqa: E402
from tacit_sim.features import ACT_DIM, CHUNK, OBS_DIM  # noqa: E402
from tacit_sim.policy import PolicyController  # noqa: E402
from tacit_sim.serve import export_onnx, make_server, parity_observations  # noqa: E402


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


def test_parity_refuses_a_different_model(server, tmp_path, tiny_policy):
    from tacit_sim import train_policy

    srv, url = server
    other = train_policy(tiny_policy["demos"].path, tmp_path / "other.pt", epochs=1, seed=7)["policy_path"]
    from tacit_sim.serve import Backend
    srv.backend = Backend(other)          # the server now runs another model under the same /info
    with pytest.raises(ParityError):
        PolicyClient(url).parity_check()


def test_controller_falls_back_then_holds_then_gives_up(server, sort2):
    from tacit_sim.env import SimEnv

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
