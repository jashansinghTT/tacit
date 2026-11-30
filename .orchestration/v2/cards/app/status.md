# Status: app
State: running
Updated: 2026-11-30T21:08:46+00:00

## Works
- The card: slices 1-9 on main (handoff.md). Release v2.0.0b1 = 96e6124 on c9f4985.
- Ready to merge: v2/app at 08114d0, 3 commits on main 6bfe983:
  - 468e00c DECISIONS 35: insert `to` = container, `object` = another track in that hand else null; told apart
    ("other cup"); live draft; writer rule for a null object; ensure_checks keeps at most 6.
  - c734d1c a second tracker track of the container (rest boxes IoU >= 0.5) is not the held item (real jars run).
  - 08114d0 ConsentRequired card ("Nothing was exported.", consent command + PATCH); 409 consent_required carries
    next_step; client.call shows next_step for every error code.
- Real stack (evidence/app/content-real.md): jars step 1 now "Insert item into jar: Insert the item held in your right
  hand into the candle jar in front of you"; vase unchanged (1 step, stems, vase).
- Tests on 08114d0: backend 194 passed; contract + sim 196 passed, 4 skipped, 3 xfailed.

## Next
- After the merge: the one re-release (before 21:45Z), verify the git install, send the sha.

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
