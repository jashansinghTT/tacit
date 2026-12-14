# 683.4: what `tt model check` should send to a robotics bundle

`tt model check` is tt-model's `check` (tt-model-manager; tt only forwards `tt model …` to it). Today, for a task it
cannot exercise (robotics among them), it sends a health check and says so (`tt-model check --help`, tt-model
d121c50). Under v3 D1 the robotics check lives in TT-Robotics (`tt robotics check`); tt-cli adds nothing
robotics-specific. So 683.4 is NOT RUN here: making `tt model check` send the same request is a tt-model-manager
change, for its maintainers (Needs you).

What it should send, so both commands agree (the policy-server contract, docs/POLICY-SERVER.md):

1. `GET /demo` on the served bundle. 404: fall back to today's health check and say the bundle ships no demo.
2. `POST /predict` with exactly `demo.request` as the body (`Content-Type: application/json`).
3. Check the answer as `tt robotics check` does: every group of `/info` `inputs.action_groups` present with
   `inputs.action_horizon` rows of its width, finite values; when `demo.expected.actions` is there, Pearson
   correlation over all values >= `demo.expected.gates.smoke_pcc_min_actions` (default 0.999). Report
   `timing_ms.total` and `timing_ms.device`.
4. `--print`: write `demo.request` to a file and print
   `curl -sS -X POST http://HOST:PORT/predict -H 'Content-Type: application/json' --data-binary @FILE`
   (the request is hundreds of KB of base64 frames; it does not fit on a command line).

`tt robotics check MODEL --print --json` produces that request file and curl today; its `payload` field is the body
`tt model check` would send, byte for byte, so the two can be compared in a test once tt-model has it.
