# Status: app
State: running
Updated: 2026-11-30T21:12:39+00:00

## Works
- The card: slices 1-9 on main (handoff.md). DECISIONS 35 + consent card + next_step merged (4a737c1).
- Release v2.0.0b1 = 96e6124 on c9f4985 (the next one waits for the lead's go).
- Ready to merge: v2/app at 1fab1e4 = main 548828f + one commit: the export step says "LeRobot, ROS 2 MCAP or ONNX"
  (no GR00T, DECISIONS 37); pinned in test_jobs. backend 204 passed; contract + sim 220 passed, 4 skipped (the DAgger
  xfails are gone: robot M2 has the flags).

## Next
- On the lead's go (after robot's export-order fix merges; deadline 22:15Z): deploy/release.sh --force on that main
  (with ui slice 3), verify the git install, send the sha.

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
