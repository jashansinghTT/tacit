# Status: app
State: running
Updated: 2026-11-30T22:25:13+00:00

## Works
- The card is complete: slices 1-9 and the follow-ups are on main (handoff.md). Release v2.0.0b1 = 8174a34 (tt pinned).
- Ready to merge: v2/app at 1d50ada (one commit on main f9416c0): the root `robot` extra gains pyzmq>=25 (tacit sim
  serve|check from the installed package); test_packaging checks the robot extra carries the sim's `data` and `serve`
  extras. Dry-run resolve of .[robot] adds pyzmq 27.3.0. backend 215 passed + 1 skipped; contract + sim 239 passed,
  9 skipped; ruff clean.

## Next
- After this merges the card is complete unless qa or ui2 find something. Note: pyzmq is not in release 8174a34;
  it lands with the next release, if the lead makes one.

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
