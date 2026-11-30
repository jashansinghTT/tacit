# Status: app
State: running
Updated: 2026-11-30T21:18:42+00:00

## Works
- The card is complete: slices 1-9 and every follow-up are on main (v2/app = main 2f4a58c, nothing unmerged);
  handoff.md is current (merges 4a737c1, b7fe34f).
- Release v2.0.0b1 = 96e6124 on c9f4985; the next one is ready to go.

## Next
- Standing by for the lead's release go (after robot's export-order fix is on main; deadline 22:15Z): then
  deploy/release.sh --force on that main (with ui slice 3), verify the git install, send the sha.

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
