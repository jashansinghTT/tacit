# Status: app
State: running
Updated: 2026-11-30T20:16:19+00:00

## Works
- Merged into main: everything through f93d5bc (1c483cd).
- Ready to merge: v2/app at 9a01359 (4 commits on main 9f9532e):
  - a1945c4 task_goal keeps a leading "QA" (test pins "QA inspection of welds").
  - 93efab4 GET /api/box answers while a co-host reports total: null (null memory = 0; test).
  - 7c8bd21 cli's H-step findings: the tt-model row shows once in a cold up (H6); up's cards say tt launch tacit /
    tt launch stop tacit under TACIT_FRONTEND=tt (H16); down names a running recipe group up did not start (H17).
  - 9a01359 tacit run prints its next steps once (seen in the real run).
- Quick CPU run of the run job: pass, 2 m 07 s, exit 0, one log, 4 child jobs (evidence/app/run-job-cpu.md).
- Tests on 9a01359: backend 189 passed; contract + sim 196 passed, 4 skipped, 3 xfailed; ruff clean.

## Next
1. Running: content check on the real models (vase "Place flowers in a vase", jars "Check candle jars"; scratch app
   :18711, read-only calls); evidence in evidence/app/.
2. After the merge: release on main, verify the git install, send the sha.

## Blockers
None.

## For the lead
- ui: run_all and POST /api/skills/{id}/run are on v2/app (shape per CONTRACT 2); the run job's stages carry job_id.

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
