# Status: robot
State: running
Updated: 2026-11-30T21:36:10+00:00

## Works
- M1 and M2 merged on main (M2: a0124f4); the export order fix and the ZeroMQ bridge merged (3bfd8d8).
  main c27a157 merged into v2/robot.
- The 21:07 fix, on its own commit 7079943: a malformed export is 400 in every environment; only a
  well-formed request for a missing format package is 501 (test hides onnx and mcap_ros2). Backend green
  without the optional packages (203 passed, 4 skipped) and with them (206 passed, 1 skipped).
- cc1ef15 (M3): ZeroMQ bridge with the loopback equality test; sim green in both environments (148+2s root,
  146+4s own project), contract 81 passed. Details in handoff.md.

## Next
- M3, in this order: human-demonstration export (S0) as LeRobot v3/v2.1 and ROS 2 MCAP from a skill
  (written and tested, set aside until this merge: both hands per frame only where tracked, gaze, detections,
  steps, /tf_static twin->camera; LeRobot itself loads the v3 and converted v2.1 datasets; backend
  `POST /exports {source: sk_...}` with DECISIONS 34, consent and a 409 when there is no twin);
  DECISIONS 38 (replay one evaluated episode for Watch, named in CONTRACT.md and docs/API.md); Isaac
  scripts headed "not run: no GPU"; GR00T baseline and open-loop check reported "not run" (DECISIONS 37);
  SIM_CARD, docs/API.md, evidence/robot/m3.md; disk: delete intermediate datasets/runs in data/ once the
  evidence cites what it keeps.

## Blockers
None.

## For the lead
- The root pyproject `robot` extra needs `"pyzmq>=25"` for `tacit sim serve|check` (exit 7 without it).

## Needs the user
None.
