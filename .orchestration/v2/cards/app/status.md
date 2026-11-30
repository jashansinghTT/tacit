# Status: app
State: running
Updated: 2026-11-30T21:38:14+00:00

## Works
- The card is complete: slices 1-9 and the follow-ups are on main (handoff.md).
- Ready to merge: v2/app at b151ea2 (one commit on main 2f4a58c, from b7fe34f): POST /api/skills (upload, sample,
  live) stores a non-blank title as typed and sets title_locked, as the CLI's PATCH does (qa H9: Start gave "Check
  Candle Jars"). Test posts "check candle jars", processes it and reads it back; also live, upload, and no title.
  backend 205 passed; contract + sim 220 passed, 4 skipped.
- Release v2.0.0b1 = 96e6124 on c9f4985; the next one is ready to go.

## Next
- On the lead's go (robot's export-order fix and b151ea2 on main; deadline 22:15Z): deploy/release.sh --force on that
  main, verify the git install, send the sha.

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
