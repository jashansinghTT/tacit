# Status: ui2
State: running
Updated: 2026-11-30T21:06:20+00:00

## Works
- main (6bfe983) merged into v2/ui2 (fast-forward).
- Slice 1 built (uncommitted, being committed now): Lessons (/lessons: cards + "Who is learning?" + Progress tab)
  and the Lesson player (/lessons/:id: rail, Watch/Practise, captions strip, 3D toggle, Ask the expert chat,
  quiz with a "Passed · date" record). Reflex glove, intro music, certificate art, personas gone from lessons.
- Tests at this point: typecheck, lint green; vitest 43/43 (8 new); mock e2e smoke 65/65 incl. lessons.spec 18/18
  (axe light+dark on /lessons, ?tab=progress, the player, practise, quiz results).

## Next
- Build + dist checks, commit, screenshots light/dark to evidence/ui2/, self-review, handoff for slice 1.
- Then Settings (Box, Data tabs), then Skill -> Lesson and Skill -> Audit once ui's Skill page is on main.

## Blockers
None.

## For the lead
None yet.

## Needs the user
None.
