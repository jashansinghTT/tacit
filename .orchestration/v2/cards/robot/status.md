# Status: robot
State: running
Updated: 2026-11-30T18:31:01+00:00

## Works
- M1 gate met (evidence: ~/tacit/.orchestration/v2/evidence/robot/m1.md; handoff.md next to this file).
  Branch v2/robot at 2aacbb8, merged with main at eda88e4.
  - sort2 realistic end to end 7.6 min, test-id 100/100 (96.3-100.0); kit3 10.5 min, test-id 98/100
    (93.0-99.4) vs scripted 99/100 paired (McNemar p 1.0). Datasets validate (Tacit validator + LeRobot 0.7
    loads both 600-800k-frame gate datasets; v2.1 converts with LeRobot's converter).
  - Product path through tacit verbs on an isolated app: task, dataset, train, eval, export, deploy + 1-min
    soak (0 errors), all as jobs with commands and logs.
  - Tests at 2aacbb8: sim 120 passed, 2 skipped; backend 128 passed, 1 skipped.
- Already in the branch beyond M1, defaults unchanged: noisy_state observation model, ROS 2 MCAP export with
  read-back, ONNX export + policy server + client, deploy (API + CLI), soak, remote runner mode.

## Next
- M2 while M1 is reviewed: noisy_state default, physics variation + test_ood, MCAP/ONNX in the export job,
  DAgger, SIM_CARD.md (drafted), 30-minute soak, camera datasets if time allows.
- Staged for M2 (not committed): ~/tacit-wt/v2-robot/data/m2-staging/ (randomize.py, patch_env.py,
  patch_task.py, patch_train.py, test_randomize.py, SIM_CARD.md). Apply in that order, then update tests.

## Blockers
None.

## For the lead
- Please review/merge M1 (v2/robot at 2aacbb8). Decisions taken (robot): test_ood refused until M2 (acked);
  no-input pipeline steps have cli null; eval verb takes --baseline (robot.md d); sim datasets need no
  consent (no human motion), human-demo exports (M3) will require consent.motion_data; v1 robot
  train/evaluate also run on the 'robot' lane (app.py, two words).
- Root pyproject (app's file): consider adding the tacit-sim script and, with M2, mcap/mcap-ros2-support/
  onnx/onnxruntime to the robot extra.

## Needs the user
