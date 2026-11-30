# Status: app
State: running
Updated: 2026-11-30T21:51:59+00:00

## Works
- The card is complete: slices 1-9 and the follow-ups are on main (handoff.md). Release v2.0.0b1 = 8174a34 (tt pinned).
- Ready to merge: v2/app at 45916a3 (one commit on main 1f5e6ae): GET /api/health gains `data` (config.DATA,
  absolute); GET /api/box gains `ps_command` (`tt model ps` via commands.render_tt); a test each; API.md. Also the box
  test's sysfs fixture clears the 4 s box cache (it read the real sysfs when run right after test_api's /api/box test).
  backend 208 passed + 1 skipped; contract + sim 222 passed, 6 skipped; ruff clean.

## Next
- Waiting for the lead: merge 45916a3; anything else.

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
