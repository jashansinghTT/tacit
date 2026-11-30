# Status: app
State: running
Updated: 2026-11-30T22:21:41+00:00

## Works
- The card is complete: slices 1-9 and the follow-ups are on main (handoff.md). Release v2.0.0b1 = 8174a34 (tt pinned).
- Ready to merge: v2/app at b24dbf7 (one commit on main 713ef76): a job interrupted by an app restart gets a log line
  ("Interrupted: the app stopped while this job ran; run its command again", error), its running stage failed, and a
  card citing that line whose consequence names what did not finish ("“Train” did not finish; Export did not run.").
  Test extends the restart test; API.md. backend 208 passed + 1 skipped; contract + sim 222 passed, 6 skipped.

## Next
- Waiting for the lead: merge b24dbf7; anything else.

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
