# Status: core

State: review
Updated: 2026-12-10 18:45 UTC

## Works

- Slice 1 (DEVSTACK-675) merged into main (a35ea54): command layout, `demo`, aliases, `ui`, `logs JOB`, renderer
  writes `tt robotics …`, `tt robotics list` + GET /api/robotics/models.
- Slice 2 (DEVSTACK-676) on `v3/core` 5cb12ec, in review: `tt robotics serve` (tt serve with the same flags; next
  steps only after a real start), `jobs.run_command(argv, kind)` (policy/train's shape; works from sync endpoints),
  POST /api/robotics/serve (409 confirm_required / already_running, 404, 400). Handoff: `handoff.md`.
- Suites on 5cb12ec (worktree venv): backend 288 passed / 1 skipped, contract 91 passed.
- Human pass A 18:39Z (`evidence/core/676-human-a.{sh,txt}`, `676-human.md`): dry run identical to `tt serve`,
  same tt-model command; tt's confirmation shown and declined (nothing served); `--json` refusal card; API refusals.

## Next

1. After review: step 4, `status`/`stop`/`logs NAME` (677): health by probing each endpoint (never docker's health
   field), busy via a persisted last-ok time, co-host members as rows; GET /status, POST /stop, GET /logs/{name}
   per ui's IA. Then steps 5-6 (demo on `stacks/reference.yaml`, `serve --stack`, GET /stacks; tt-model lookup D16).
2. 676.1 real serve on a chip: see Blockers.

## Blockers

- 676.1 (a real serve to a ready card) needs a free chip: chips 0-2 run the reference stack, and this session's
  permission guard refused stopping the running speech co-host to re-serve it (18:39Z); chip 3 is policy's/train's.
  Asked the lead for a chip-3 window or policy's X-VLA serve through `tt robotics serve`.

## For the lead

- CONTRACT 3 additions in handoff.md (run_command as built; POST /serve errors).
- Out of my scope, still `tt tacit …`: sim/ messages, docs/*.md other than LIFECYCLE, tests/e2e/v2, web pages.

## Needs the user

- tt-cli: `tt model list`/`tt serve` probe with tt-smi without a timeout (draft in `tickets/tt-cli-smi-timeout.md`).
