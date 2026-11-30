# Status: app
State: running
Updated: 2026-11-30T21:43:25+00:00

## Works
- The card is complete: slices 1-9 and the follow-ups are on main (handoff.md).
- Release on main 47d84b4: v2.0.0b1 = 8174a3465cc331b8c42a170502685dc2a4873f5d (local tag, never pushed); verified via
  git+file uv tool install: version, /api/health, /, /lessons, the Lessons and Lesson chunks, /api/learn/* (release.md).
- Ready to merge: v2/app at b929323 (one commit on main 1f32c9e): preview key `audit` (Skill -> Audit) renders
  `tt tacit audit run <skill> <video> [--worker NAME]` = commands.audit_run; `audit run` in GRAMMAR (contract test
  checks it); API.md. backend 208 passed + 1 skipped; contract + sim 222 passed, 6 skipped; ruff clean.

## Next
- Waiting for the lead: merge b929323; anything else.

## For the lead
- ui's mock web/src/lib/mock/pipeline2.ts:102 still says "LeRobot, GR00T, MCAP or ONNX" (ui's file; the live page
  reads the API's text).

## Known weak spots
- Checks may go beyond the clip ("lid fits snugly"); jars step 3 title says bottle where the instruction says jar; a
  why may say more than the clip shows. An insert whose held item is in view usually becomes a "handle" of that item
  (the contact goes to the nearer object): perception tuning, not done.

## Blockers
None.

## For the lead
- An untracked uv.lock appeared in my worktree at 20:26 (not committed; main does not track it).

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
