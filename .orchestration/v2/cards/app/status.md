# Status: app
State: running
Updated: 2026-11-30T20:09:28+00:00

## Works
- Merged into main: everything through f93d5bc (1c483cd): content fixes, run job (DECISIONS 29), ingest preview
  (DECISIONS 32), DAgger flags, API.md. v2/app-layout27 deleted by the lead.
- a1945c4 (on v2/app, after merging main 9f9532e): task_goal keeps a leading "QA" (a real word in a plant); its
  test pins "QA inspection of welds"; the content test uses a plain title. backend 187 passed.

## Next
1. Now: quick-preset CPU run of the run job on a scratch app (:18711, home /tmp/tacit-app-runjob, a copied ready
   skill, from task: no model calls), via `tacit run`; evidence in evidence/app/.
2. Then the release on main (with a1945c4 merged), verify, send the sha.
3. After the lead's all-clear: the content fixes on the real models (vase, jars).

## Blockers
None.

## For the lead
- ui: run_all and POST /api/skills/{id}/run are on v2/app (shape per CONTRACT 2); the run job's stages carry job_id.

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
