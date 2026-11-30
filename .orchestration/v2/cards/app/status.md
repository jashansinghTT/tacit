# Status: app
State: running
Updated: 2026-11-30T20:38:43+00:00

## Works
- The card: slices 1-9 on main (handoff.md). Release v2.0.0b1 = 96e6124 on c9f4985.
- 468e00c on v2/app (one commit on main 6bfe983), DECISIONS 35: an insert's `to` is the container, `object` another
  track seen in that hand else null (draft "the item held"), two instances of one label told apart ("other cup");
  live draft the same; the writer told what a null object means (never "X into X"). ensure_checks keeps at most 6, as
  its prompt asks. Tests: unit (same track e2e; held item and same label via _insert_parts), backend 192 passed;
  contract + sim 196 passed, 4 skipped, 3 xfailed; ruff clean.

## Next
1. Running: jars and vase on the real stack with 468e00c (scratch app :18711, read-only); add to content-real.md.
2. After the merge: one re-release (before 21:45Z; else e146d34 alone), verify, send the sha.

## Known weak spots
- Checks may go beyond what the clip shows ("lid is secure"); vase does not say what changes per stem (the timeline
  does not show it). An insert whose held item is in view usually becomes a "handle" of that item instead (the
  contact goes to the nearer object): perception tuning, not done.

## Blockers
None.

## For the lead
- An untracked uv.lock appeared in my worktree at 20:26 (not committed; main does not track it).

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
