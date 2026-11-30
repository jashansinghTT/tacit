# Status: ui2
State: running
Updated: 2026-11-30T23:35:18+00:00

## Works
- Card done (lead, 23:01): merge gate met. On main: slice 1 Lessons + the Lesson player (c27a157), slice 2 Skill ->
  Lesson, Skill -> Audit and Settings (aaabea3), slice 3 the personas, X-Tacit-User and exchange client removed
  (1f15719). v2/ui2 is at 1f15719 (fast-forward), worktree clean.
- Final gates (lead's, at 1f15719's code): typecheck, lint, vitest 57, build (0 mock, fonts, mp4 or X-Tacit-User in
  dist), mock smoke 114; main web and contract 83 green.
- Evidence: evidence/ui2/slice1/, slice2/ (light and dark, self-reviews), real/ and slice2/real/ (real backend runs).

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
- Polish from qa's review (lead 23:34, time-boxed 30 min, from main ba46631): About credits the sample footage and
  links the third-party notices (shipped in dist as /notices.txt); version shown as typed (2.0.0b1); Settings one
  height across tabs; SOP lines about 70ch. e2e with TACIT_E2E_PORT=5739. Then gates and review with the sha.

## Blockers
None.

## For the lead
- None. Scratch backend data (~/.cache/tacit-ui2/home, copies of qa's skills) removed; no servers of mine running.

## Needs the user
None.
