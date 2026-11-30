# Status: app
State: running
Updated: 2026-11-30T23:02:58+00:00

## Works
- The card is complete: slices 1-9 and the follow-ups are on main (handoff.md).
- Release v2.0.0b1 = 3bdf2bc5dd8816b09dbe5842cdb48832c4099bc3 on main 1376045 (local tag, never pushed); verified via
  git+file install: /, /lessons, /skills/<id>?tab=audit|lesson, 61/61 assets, the APIs (release.md).
- Ready to merge: v2/app at 45fa8e7 (one commit on main 3a3090c; the worktree equals it): an audit's narrative is
  written from its step table (done in order, out of order, not found, slowest step, gaze misses); the LLM adds one
  coaching sentence from those facts only, dropped if it claims out of order or skipped steps the table lacks; no LLM:
  the facts alone. 4 tests (incl. a table with nothing out of order); API.md. backend 219 passed + 1 skipped;
  contract + sim 239 passed, 9 skipped; ruff clean.

## Next
- Waiting for the lead: merge 45fa8e7; anything else from qa or ui2.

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
