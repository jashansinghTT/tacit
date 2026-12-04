# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import threading

import numpy as np
import pytest

pytest.importorskip("zmq")

from tt_robotics_sim import task  # noqa: E402
from tt_robotics_sim.bridge.client import BridgeTimeout, RemoteEnv, RemoteError, check  # noqa: E402
from tt_robotics_sim.bridge.env import EpisodeEnv, run_policy  # noqa: E402
from tt_robotics_sim.bridge.protocol import ProtocolError, decode, encode  # noqa: E402
from tt_robotics_sim.bridge.server import BridgeServer  # noqa: E402
from tt_robotics_sim.policy import PolicyController  # noqa: E402


def _spec(program):
    return {**task.v1_spec(program), "horizon_s_per_task": 3.0}       # short episodes for the tiny policy


@pytest.fixture()
def server(sort2):
    srv = BridgeServer(_spec(sort2), "tcp://127.0.0.1:0")
    th = threading.Thread(target=srv.serve_forever, kwargs={"poll_ms": 50}, daemon=True)
    th.start()
    yield srv
    srv.close()
    th.join(timeout=5)


def test_a_remote_episode_is_the_local_one_bit_for_bit(server, sort2, tiny_policy):
    path = tiny_policy["train"]["policy_path"]
    local = run_policy(EpisodeEnv(_spec(sort2)), PolicyController(path), seed=3_000_001)
    remote_env = RemoteEnv(server.endpoint)
    remote = run_policy(remote_env, PolicyController(path), seed=3_000_001)
    remote_env.close()
    for k in ("obs", "state", "action"):
        assert local[k].dtype == remote[k].dtype == np.float32
        assert np.array_equal(local[k], remote[k]), k
    assert local["info"] == remote["info"] and len(local["action"]) > 10


def test_scripted_actions_match_too(server, sort2):
    local, remote = EpisodeEnv(_spec(sort2)), RemoteEnv(server.endpoint)
    a = local.reset(3_000_005, "val")
    b = remote.reset(3_000_005, "val")
    assert all(np.array_equal(x, y) for x, y in zip(a, b))
    for k in range(20):
        act = np.array([0.4, 0.05 * np.sin(k / 3), 0.25, 0.0, float(k > 10)], dtype=np.float32)
        x, y = local.step(act), remote.step(act)
        assert np.array_equal(x[0], y[0]) and np.array_equal(x[1], y[1]) and x[2:] == y[2:]
    remote.close()


def test_remote_errors_come_back_and_the_server_keeps_serving(server):
    env = RemoteEnv(server.endpoint)
    with pytest.raises(RemoteError, match="reset the environment first"):
        env.step(np.zeros(5, dtype=np.float32))
    env.reset(3_000_000)
    with pytest.raises(RemoteError, match="5 finite numbers"):
        env.step(np.zeros(3, dtype=np.float32))
    with pytest.raises(RemoteError, match="split must be one of"):
        env.reset(3_000_000, "holdout")
    obs, state = env.reset(3_000_000)                           # still serving
    assert obs.shape == (25,) and state.shape == (15,)
    assert server.errors == 3
    env.close()


def test_a_silent_endpoint_times_out_clearly():
    env = RemoteEnv("tcp://127.0.0.1:9", timeout_s=0.3)
    with pytest.raises(BridgeTimeout, match="no reply from tcp://127.0.0.1:9 to 'reset' within 0.3 s"):
        env.reset(1)
    with pytest.raises(BridgeTimeout):                          # the socket was rebuilt: it can ask again
        env.info()


def test_check_reports_the_contract(server):
    r = check(server.endpoint, steps=10)
    assert r["ok"] and r["steps"] == 10 and r["obs"] == "float32[25]" and r["state"] == "float32[15]"
    assert r["bytes_per_step"] > 25 * 4 + 15 * 4 and r["round_trip_ms"]["p50"] > 0
    assert r["observation"] == "privileged" and len(r["task_hash"]) == 12


def test_protocol_rejects_malformed_messages():
    head, arrays = decode(encode({"op": "x"}, {"a": np.arange(6, dtype=np.float32).reshape(2, 3)}))
    assert head["op"] == "x" and arrays["a"].shape == (2, 3)
    frames = encode({"op": "x"}, {"a": np.zeros(3, dtype=np.float32)})
    with pytest.raises(ProtocolError, match="names 1 arrays but 0 parts"):
        decode(frames[:1])
    with pytest.raises(ProtocolError, match="bytes for shape"):
        decode([frames[0], b"\0" * 5])
    with pytest.raises(ProtocolError, match="version"):
        decode([b'{"v": 2, "arrays": []}'])
    with pytest.raises(ProtocolError, match="JSON header"):
        decode([b"\x80not json"])
    with pytest.raises(ProtocolError, match="only float32"):
        decode([b'{"v": 1, "arrays": [{"name": "a", "dtype": "float64", "shape": [1]}]}', b"\0" * 8])
