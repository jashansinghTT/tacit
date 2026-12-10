# DEVSTACK-683 `tt robotics check`: human pass

Same shell setup as 681-human.md; raw output in `human-pass-raw.txt`.

| # | Done means | What I did | Result |
|---|---|---|---|
| 683.1 | With a GR00T bundle served, passes and reports action shape and timing | No GR00T starts on this box (N1.7 and N1.6 stall at load: `bundles-on-qb2.md`). The CPU reference server: 18:43:57Z `tt-robotics check http://127.0.0.1:21040 --print` -> ✓, actions tcp_delta 10x3, yaw_delta 10x1, gripper 10x1, finite, expected matches (PCC 1.0, gate 0.9999), timing client 0.68 ms, server 0.337 ms, device 0.259 ms (CPU). X-VLA on chip 3: see `bundles-on-qb2.md`. | reference server: PASS; GR00T: NOT RUN (does not start here) |
| 683.2 | A wrong observation fails naming the field | 18:44:18Z: reference server, state of 20 values -> `✗ state.obs wrong state width; expected 25; got 20`; recorded N1.7 /info: no wrist camera -> `✗ images.wrist_image_left missing camera`; 256x256 frames -> `✗ images.exterior_image_1_left[0]/[1] wrong frame size ... got 256x256`; joint_position of 6 -> `✗ state.joint_position wrong state width; expected 7; got 6`. Each exit 1, "nothing was sent". A server's own refusal is mapped to the field it names (`test_a_refusal_fails_naming_the_field`). | PASS |
| 683.3 | `--print` emits a curl that works when pasted | 18:44:08Z pasted the printed `curl -sS -X POST http://127.0.0.1:21040/predict -H 'Content-Type: application/json' --data-binary @…/predict-127.0.0.1-21040.json` into the shell: exit 0, `{"actions": {"tcp_delta": [[0.00089…` | PASS |
| 683.4 | `tt model check` on a robotics bundle sends the same request | `tt model check` is tt-model's (tt-model-manager); for robotics it health-checks only. Under v3 D1 tt-cli adds nothing robotics-specific, so this needs a tt-model-manager change; what it should send is written in `tt-model-check.md` (`check --print --json`'s `payload` is that body). | NOT RUN: Needs you (tt-model-manager) |
| 683.5 | Tests use recorded `/demo` and `/predict` | `backend/tests/test_policy.py` runs the check on every bundle's `demo.json`/`predict.json`, a live fixture server, the refusal path, the curl, `--record`/`--recorded`. | PASS |
