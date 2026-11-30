# Status: ui2
State: done
Updated: 2026-11-30T23:47:14+00:00

## Works
- Card's slices on main: c27a157 (Lessons, player), aaabea3 (Skill -> Lesson/Audit, Settings), 1f15719 (cut).
- Polish from qa's review ready at 9d692c3 (on main ba46631): About credits the sample footage and links the
  third-party notices (shipped as /notices.txt); version shown as typed; Settings one height (658px on every tab);
  SOP text capped at 70ch. Gates: typecheck, lint 0; vitest 57/57; build with dist/notices.txt, dist clean; mock smoke
  119/119 on TACIT_E2E_PORT=5739 (one earlier run: ui's primitives phone-width test failed at load 16, passed alone
  12/12 and in the full rerun).

## Decisions (mine)
- Trainee chosen on Lessons and remembered per browser (tacit.trainee); sessions send the name (CONTRACT 2b);
  the player asks for a name the first time it must save something, then carries on.
- Progress records of one person and lesson merge by name (old u_sam ids and name-based x_ ids both exist).
- Captions in a strip under the video, not over it: over a ~576px video they covered the expert's hands.
- One language control for lesson text, narration and tutor (v1 had two).
- Answered quiz choices shown as text with tags, not disabled radios (disabled text reads at 2:1).
- Old test ids kept where ui's and qa's specs use them.
- Playwright: e2e here runs on the shared config with TACIT_E2E_PORT=5739 (ui's change; no server reuse).

## Next
- Polish in review at 9d692c3 (handoff.md); the worktree equals that commit.

## Blockers
None.

## For the lead
- Merge 9d692c3 (qa's polish items 1-4; 5 left as you said). Main has moved to 2196588 since ba46631 with no web/
  changes; a dry-run merge of 9d692c3 into it has no conflicts.

## Needs the user
None.
