# Status: core

State: review
Updated: 2026-12-10 19:15 UTC

## Works

- Slice 1 (DEVSTACK-675) on main (a35ea54): layout, `demo`, aliases, `ui`, renderer, `list` + GET /models.
- Slice 2 (DEVSTACK-676) on main (617c7f1): `serve`, `jobs.run_command`, POST /serve. 676.1 PASS through policy's
  X-VLA serve with `tt robotics serve` (18:57Z, evidence/policy/serve-xvla.log).
- Slice 3 (DEVSTACK-677) on `v3/core` 2fed08b, in review: `status` (one row per model incl. co-host members, probed
  health ready/busy/starting/down with reasons, app, free chips), `stop NAME`, `logs NAME`, GET /status, POST /stop,
  GET /logs/{name}. Suites: backend 308 passed / 1 skipped, contract 91. Human pass `evidence/core/677-human.*`:
  677.1, .2, .4, .5 PASS. Handoff: `handoff.md`.

## Next

1. After review: steps 5-6 together (stack file): `stacks/reference.yaml`, `demo up/down` through tt-model deploy,
   `serve/stop --stack` (674, 676.2, 677.3), GET /api/robotics/stacks, tt-model lookup per D16, remove
   `deploy/stack.sh`, `pull-models.sh`, `stack.yaml` and hard-coded paths, docs/LIFECYCLE.md.

## Blockers

None for code. The cold `demo down`/`up` human pass (679.1-679.3) must stop and start the stack: the session's guard
refused stopping a running model at 18:39Z; asked the lead how that pass is to be run.

## For the lead

- Vision co-host (chip 0) unresponsive since 19:02:40Z (100% CPU, every port times out; three apps were calling it,
  :18714 not ours). Untouched. Your call, or tell me to restart it through tt.
- CONTRACT 2/3 updated in ~/tacit for running/status/stop/logs and POST /serve + the runner (uncommitted, yours).

## Needs the user

- tt-cli: `tt model list`/`tt serve` probe with tt-smi without a timeout (draft in `tickets/tt-cli-smi-timeout.md`).
