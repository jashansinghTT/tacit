# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.
"""Device-free check of the X-VLA contract patch: import the patched server (code/tt/server/app.py), give it a fake
policy instead of its lifespan (no device, no weights), and run `tt robotics check`'s library against it.

    python -I xvla_patch_check.py PATCHED_CODE_DIR TT_ROBOTICS_BACKEND_DIR
"""
import sys
import types

sys.path[:0] = [sys.argv[1], sys.argv[2]]

import torch  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from tt.server import app as xs  # noqa: E402  (the patched bundle server)
from tt_robotics.robotics.policy import check, contract  # noqa: E402
from tt_robotics.robotics.policy.adapter import adapt  # noqa: E402
from tt_robotics.robotics.policy.client import PolicyClient, Reply  # noqa: E402


class FakePolicy:
    def __init__(self):
        self.config = types.SimpleNamespace(num_denoising_steps=1)
        self.calls = []

    def predict_action_chunk(self, batch):
        self.calls.append({k: tuple(v.shape) for k, v in batch.items()})
        return torch.linspace(-1, 1, 30 * 20).reshape(1, 30, 20)

    def reset(self):
        pass


def tokenizer(text, max_length, **_):
    return {"input_ids": torch.zeros(1, max_length, dtype=torch.long)}


policy = FakePolicy()
xs.STATE.update(ready=True, policy=policy, tokenizer=tokenizer, resize_with_pad=lambda t, h, w: torch.zeros(1, 3, h, w),
                lang_tokens=32, default_steps=1, chunk_size=30, n_action_steps=30, action_dim=20, max_state_dim=20,
                state_dim_default=8, num_views=3, num_domains=30, action_mode="ee6d", device_id=3)
http = TestClient(xs.app)          # no `with`: the lifespan (device, weights) does not run


class Transport:
    url = "http://xvla-patched.test"

    def get(self, path):
        r = http.get(path)
        return Reply(r.status_code, r.json(), 1.0)

    def post(self, path, body):
        r = http.post(path, json=body)
        return Reply(r.status_code, r.json(), 1.0)

    def close(self):
        pass


c = adapt(PolicyClient(Transport()))
print("client:", type(c).__name__, "contract:", c.contract)
print("info follows the contract:", contract.validate("info", http.get("/info").json()) == [])
print("demo follows the contract:", contract.validate("demo", http.get("/demo").json()) == [])
r = check.run(c)
print("check ok:", r.ok, "| shapes:", r.actions, "| timing:", r.timing_ms, "| errors:", r.errors)
print("batch the policy saw:", policy.calls[-1])
legacy = http.post("/predict", json={"images": [xs._dummy_png_b64()], "instruction": "push the T"}).json()
print("legacy request still answers the old shape:", isinstance(legacy["actions"], list), len(legacy["actions"]),
      sorted(legacy["timing_ms"]))
bad = http.post("/predict", json={"images": {"image": xs._dummy_png_b64(), "wrist": "x"}, "state": {"state": [0.0]},
                                  "instruction": "x"})
print("unknown camera refused:", bad.status_code, bad.json()["detail"])
sys.exit(0 if r.ok and c.contract == "full" else 1)
