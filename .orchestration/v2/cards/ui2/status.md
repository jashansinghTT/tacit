# Status: ui2
State: running
Updated: 2026-11-30T21:36:16+00:00

## Works
- Slice 1 ready for review at 034afb5 (handoff.md): Lessons (/lessons: cards, "Who is learning?", Progress tab)
  and the Lesson player (/lessons/:id: rail, Watch/Practise, captions strip, lazy 3D, Ask the expert chat, quiz
  with a "Passed · date" record). Reflex glove, intro music, certificate art, personas in lessons and the Team page
  are gone. main (2f4a58c, ui slice 3) merged in; App.tsx conflict resolved there.
- Tests at 034afb5: typecheck, lint, build green; vitest 48/48 (8 new); mock smoke 98/98 incl. lessons.spec 18/18
  (axe light+dark on every lessons view); dist: 0 mock strings, 0 Google Fonts. Real stack: learn.spec 6/6 against
  my scratch backend (:18721, own TACIT_HOME, TACIT_SEED=0, the lead's models read-only).
- Evidence: evidence/ui2/slice1/ (18 screenshots light/dark, review.md, e2e.txt), evidence/ui2/real/.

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
- Slice 2 after review: Skill -> Lesson, Skill -> Audit, Settings (General, Box, Data, About); replace LegacySkillTabs.

## Blockers
None.

## For the lead
- Please add POST /api/pipeline/preview key "audit" (app, steps.py): params {video, worker} ->
  commands.audit_run(skill_id, basename(video), worker), so Skill -> Audit shows its command as the form changes
  (as DECISIONS 32 did for ingest). The UI falls back to the job's cli until it exists.
- For ui: shared files touched are App.tsx (lessons routes), mock/server.ts and mock/state.ts (learn sessions keep
  the trainee; a quiz adds a progress row); deleted files are all in ui's cut list (Learn, Team, team.tsx,
  features/reflex, mock/learn.ts).

## Needs the user
None.
