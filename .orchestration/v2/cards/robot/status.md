# Status: robot
State: running
Updated: 2026-11-30T23:34:54+00:00

## Works
- Every slice of the card is merged on main: M1 (f7fd487), M2 (a0124f4), the export fix and the ZeroMQ bridge
  (3bfd8d8), M3 (d817ba0), the --source human stretch, DECISIONS 39 (a446617). main merged into v2/robot (clean).
- Evidence: evidence/robot/m1.md, m2.md, m3.md, stretch.md (+ their directories).
- Disk: robot data in this worktree is 56 MB (each run's chosen policy, manifests and summaries kept).

## Next
- Now (lead 23:34Z, time-boxed 30 min): redeploying the same run reports the port as foreign while our own
  old server is still exiting; wait (bounded) for its exit and the port before deciding.
- Nothing on the card. Not built and answered 501 with the next step, should any be wanted: replay and gr00t
  eval targets through v2, gr00t exports, camera datasets, video in exports, training on a TT chip (M4, not in
  this card); --source human for multi-task skills whose steps do not map one per task.

## Blockers
None.

## For the lead
- The card is complete; set to done after merging main. Waiting for anything else you want from robot.

## Needs the user
None.
