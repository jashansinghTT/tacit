# Handoff: robot, export refusal order (the 21:07 fix), with the ZeroMQ bridge riding along

Branch `v2/robot` at `7079943` (main 2f4a58c merged in). Two commits on top of main:

- `7079943` Refuse a malformed export with 400 whatever is installed. `create_export` now checks the format,
  the source kind and that the source exists before it asks whether onnx/mcap_ros2 is installed, so a
  malformed request is 400 (or 404) in every environment and only a well-formed request for a format that
  cannot be written here is 501. New test `test_export_without_the_format_package` hides both packages
  (monkeypatched find_spec): ds as onnx -> 400, tr_nothere -> 404, a real run as onnx -> 501, a real dataset
  as mcap -> 501.
- `cc1ef15` (M3, first item) Serve a task's episodes over ZeroMQ, equal bit for bit to running them in
  process: `tacit_sim.bridge` (protocol, EpisodeEnv, BridgeServer, RemoteEnv, check), `tacit-sim sim
  serve|check`, `tacit sim serve <skill> | check --endpoint` (exit 7 without pyzmq). Tests: loopback equality
  with a trained policy, scripted actions, remote errors (server keeps serving), silent-endpoint timeout,
  the check contract, protocol rejection.

## Tests (at 7079943, run in this worktree)

| Suite | Command | Result |
|---|---|---|
| backend, without onnx/onnxruntime/mcap_ros2/pyzmq | `PYTHONPATH=backend:sim ~/tacit/.venv/bin/python -m pytest backend/tests` | 203 passed, 4 skipped |
| backend, my env (robot extra) | `.venv/bin/python -m pytest backend/tests` | 206 passed, 1 skipped |
| sim, root env | `cd sim && TACIT_LEROBOT_PYTHON=../.venv-lerobot/bin/python ../.venv/bin/python -m pytest tests` | 148 passed, 2 skipped (GR00T live) |
| sim, own locked project (MuJoCo 4.0.1) | `cd sim && uv run --frozen pytest tests` | 146 passed, 4 skipped (2 LeRobot load without TACIT_LEROBOT_PYTHON, 2 GR00T live) |
| contract | `.venv/bin/python -m pytest tests/contract` | 81 passed |

The sim runs had my uncommitted M3 work in the tree (additive: new ROS 2 message definitions, a scalar
column for one-dimensional LeRobot features) with its new test file left out; that work is now set aside
and the worktree is exactly 7079943.

## For the lead

- The root pyproject's `robot` extra (app's file) has no `pyzmq`, so an install with only that extra
  gets exit 7 from `tacit sim serve|check` (with the next step). One line: add `"pyzmq>=25"` to it.
