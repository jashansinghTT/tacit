# Status: ui2
State: running
Updated: 2026-11-30T22:46:08+00:00

## Works
- Slice 1 merged by the lead (c27a157).
- Slice 2 ready for review at 412c874: Settings, Skill -> Lesson, Skill -> Audit, the shared footage credit, "Up next"
  (commits 6c22111..5474f0b), with main 7d3cb14 (ui's slice 4) merged in at 412c874; TwinTab.tsx resolved by keeping
  the deletion (lead 22:34).
- Tests at 412c874: typecheck, lint exit 0; vitest 57/57; build green, dist 0 mock strings, 0 Google Fonts, no static
  three.js in the Skill chunk; mock smoke 114/114 incl. axe light+dark on every new view (evidence/ui2/slice2/e2e.txt).
  Real backend (scratch :18721, before the merge): Settings real data dir and `tt model ps`; the real audit job ran the
  exact previewed command.

## Decisions (mine)
- Trainee chosen on Lessons and remembered per browser (tacit.trainee); sessions send the name (CONTRACT 2b);
  the player asks for a name the first time it must save something, then carries on.
- Progress records of one person and lesson merge by name (old u_sam ids and name-based x_ ids both exist).
- Captions in a strip under the video, not over it: over a ~576px video they covered the expert's hands.
- One language control for lesson text, narration and tutor (v1 had two).
- Answered quiz choices shown as text with tags, not disabled radios (disabled text reads at 2:1).
- Old test ids kept where ui's and qa's specs use them.
- Playwright runs here use an untracked config on :5739: the shared config reuses any server on :5719.

## Next
- Slice 2 in review at 412c874 (handoff.md); the worktree equals that commit.
- Then slice 3, its own commit: remove PERSONAS/X-Tacit-User (lib/store.ts, lib/api/client.ts, index.ts, queries.ts,
  mock) and the exchange client, types, queries and mock now that ui's cut is on main. Keep App.tsx's exchange
  redirects and the served "MiniMax Music 3" model in the mock box.

## Blockers
None.

## For the lead
- Merge 412c874 (slice 2 + main 7d3cb14).
- Findings routed by you (22:25): the audit narrative vs its step table goes to app, flows.spec ids to qa.

## Needs the user
None.
