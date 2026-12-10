# Status: data

State: running
Updated: 2026-12-10 19:53 UTC

## Works

- Worktree ~/tacit-wt/v3-data on v3/data at main 4b94092. Own .venv (uv, Python 3.12; fastapi 0.165.0 +
  opentelemetry-api 1.45.3, the pair main's venv uses), MediaPipe models copied from v3-policy's data/models.
- Read PLAN, DECISIONS (D1-D29), CONTRACT, ACCEPTANCE, LEAD, task, inbox.

## Next

1. Baseline suite counts (running).
2. `dataset validate PATH (--model MODEL | --spec FILE)`: LeRobot v2.1/v3 and ROS 2 MCAP against a policy's spec
   (policy's recorded /info fixtures on v3/policy; my own small fixtures in tests/fixtures/datasets/).
3. `dataset convert`, `finetune` (job shape, exit 7 for GR00T-class), API.

## Blockers

None.

## For the lead

Nothing yet.

## Needs the user

Nothing yet.
