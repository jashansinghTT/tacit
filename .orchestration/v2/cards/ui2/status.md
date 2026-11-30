# Status: ui2
State: done
Updated: 2026-11-30T23:01:07+00:00

## Works
- Slice 1 (Lessons, the player) on main as c27a157; slice 2 (Skill -> Lesson, Skill -> Audit, Settings) as aaabea3.
- Slice 3 ready for review at e4dd88c: b1d64a7 removes PERSONAS and the tour state, the X-Tacit-User header, the
  exchange API/types/queries/mock and the unused v1 lesson API; e4dd88c merges main 1376045 (orchestration only).
- Tests at b1d64a7 (same code as e4dd88c): typecheck, lint exit 0; vitest 57/57; build green, dist 0 mock, 0 Google
  Fonts, 0 X-Tacit-User or exchange strings; mock smoke 114/114 with axe light+dark (evidence/ui2/slice3-e2e.txt).
- With this slice the card's merge gate is met (handoff.md, "The card").

## Decisions (mine)
- Trainee chosen on Lessons and remembered per browser (tacit.trainee); sessions send the name (CONTRACT 2b);
  the player asks for a name the first time it must save something, then carries on.
- Progress records of one person and lesson merge by name (old u_sam ids and name-based x_ ids both exist).
- Captions in a strip under the video, not over it: over a ~576px video they covered the expert's hands.
- One language control for lesson text, narration and tutor (v1 had two).
- Answered quiz choices shown as text with tags, not disabled radios (disabled text reads at 2:1).
- Old test ids kept where ui's and qa's specs use them.
- Playwright: my runs used an untracked local config on :5739 (kept outside the worktree), because the shared config
  reuses any server on :5719. Once ui's TACIT_E2E_PORT lands on main (lead 22:56), e2e here runs with
  TACIT_E2E_PORT=5739 on the shared config instead.

## Next
- Slice 3 (e4dd88c) is in the lead's gate (lead 22:56, on a free :5719); the worktree is left untouched until it
  merges. After it merges the card is done.
- When ui's TACIT_E2E_PORT is on main: run e2e with TACIT_E2E_PORT=5739 and drop the local config.

## Blockers
None.

## For the lead
- Merge e4dd88c (slice 3, the end of the card).
- Findings routed by you (22:25): the audit narrative vs its step table to app, flows.spec ids to qa.

## Needs the user
None.
