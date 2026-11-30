# Status: ui2
State: blocked
Updated: 2026-11-30T22:26:53+00:00

## Works
- Slice 1 merged by the lead (c27a157). main (713ef76, with app's audit preview, health `data`, box `ps_command`)
  merged into v2/ui2 at c13292a.
- Slice 2 built and committed (head 5474f0b): Settings (6c22111), the footage credit as a shared line (5fa6c76),
  Skill -> Lesson and Skill -> Audit on Vesper replacing LegacySkillTabs and the v1 tabs (996c1a7), their tests
  and ui's specs moved off the v1 views (2ffca41), "Up next" on the lesson to pick up next (5474f0b, lead's ask).
- Tests at 5474f0b: typecheck, lint exit 0; vitest 48/48; build green, dist 0 mock strings, 0 Google Fonts.
  Mock smoke 110/110 (axe light+dark on every new view). Real backend (my scratch :18721, main's backend code): Settings shows the real data
  dir and `tt model ps`; the audit preview renders `tt tacit audit run sk_44d07d71 jars-run.mp4 --worker 'QA
  Worker'` and the real audit job ran that same command (decode 3.6 s, perceive 24.6 s, align 0.3 s, report 2.0 s).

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
- Lead (22:25): ui's slice 4 merges first; slice 2 (5474f0b) then conflicts on web/src/components/skill/TwinTab.tsx
  (deleted here, modified by ui). When the lead sends the main sha: merge main, keep the deletion, re-run gates
  (typecheck, lint, vitest, build, full mock smoke) and set review with the new sha.
- Dry run against v2/ui 2a59cd6 (git merge-tree): TwinTab.tsx is the only conflict; after deleting it nothing
  imports it. ui moved TWIN_LAYERS/TwinLayers into ./twinView; my new 3D views (Skill -> Lesson, the player) import
  TwinViewer lazily and need neither, so three.js stays out of the Skill page's main chunk.
- Then slice 3: remove PERSONAS/X-Tacit-User (lib/store.ts, lib/api/client.ts, index.ts, queries.ts, mock) and the
  exchange client, types, queries and mock. Keep App.tsx's exchange redirects (old links) and the served
  "MiniMax Music 3" model in the mock box (a real model, not the cut intro music).

## Blockers
- Waiting for the lead's sha of main with ui's slice 4 (lead 22:25), then merge and re-gate slice 2.

## For the lead
- Ready for your sha: the merge resolves by keeping my TwinTab deletion (only conflict in a dry run against
  v2/ui 2a59cd6); no view of mine needs TWIN_LAYERS.
- Findings routed by you (22:25): the audit narrative vs its step table goes to app, flows.spec ids to qa.

## Needs the user
None.
