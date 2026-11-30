# Handoff: ui2, slice 1 (Lessons and the Lesson player)

Branch `v2/ui2` in `~/tacit-wt/v2-ui2`, main (2f4a58c, with ui slice 3) merged in at 034afb5; the one conflict
(`web/src/App.tsx`: ui's new routes next to mine) is resolved in that merge, so `git merge --no-ff v2/ui2` on
main is clean. Web only. Design brief checklist step 11, first half (Lessons, the player); Skill → Lesson,
Skill → Audit and Settings (step 12) come in slice 2.

## What is in it

| Commit | What |
|---|---|
| 77a7bb2 | Lessons (`/lessons`): TT Studio catalog cards, "Who is learning?" (names on the box + "Add a name", in localStorage `tacit.trainee`), one primary action, Progress tab (replaces Team; records of one person and lesson merged; filter to the trainee). Player (`/lessons/:id`): rail (lesson, trainee, steps, quiz), toolbar (Watch \| Practise, language, lazy 3D), video with a captions strip, transport, speed and overlay chips, narration and auto-advance switches, the step with its why block (expert's words or "Inferred"), tips and safety; Practise (camera, live match, one hint, saved progress); quiz with a "Passed · date" record; "Ask the expert" as a TT Studio chat (sheet below 1440px, rail → select below 1024px). Sessions carry the trainee's name; a name is asked the first time something must be saved and the action carries on after. Cut: Reflex glove, intro music, certificate art, personas in lessons, Team page. |
| e00dd85 | `e2e/lessons.spec.ts`, 18 tests on the mock incl. axe light and dark on every view. |
| 8f4db94 | Practice stops the camera when its socket closes, so the "start again" error shows (found on a real backend). |
| c51a382 | `e2e/learn.spec.ts` (real stack, own config) moved to the new UI: a "QA Trainee", old links, practice saved by name, both tutor paths, quiz → Progress. Glove tests removed. |
| 9ea316b | Answered quiz choices at full contrast with "Your answer"/"Right answer"; the result scrolls into view and is a status. |
| 034afb5 | Merge main. |

## Shared files touched (small, for ui)

- `web/src/App.tsx`: `/lessons` and `/lessons/:skillId` no longer in a legacy island; `Learn` → `Lessons`.
- `web/src/lib/mock/server.ts`, `web/src/lib/mock/state.ts`: learn sessions keep `trainee`; a finished quiz
  adds a progress row (`db.progress`), which `/api/learn/progress` returns first.
- Deleted, all from ui's cut list (checklist 13) and used only by the old lesson pages: `pages/Learn.tsx`,
  `pages/Team.tsx`, `features/learn/team.tsx`, `features/reflex/*`, `lib/mock/learn.ts`.
- Test ids kept where the old suites used them (`page-learn`, `page-lesson`, `lesson-title`, `rail-step-N` with
  `aria-current="step"`, `tutor-*`, `practice-start|hint|stop`, `quiz`, `quiz-submit`, `quiz-result`), so ui's
  smoke/screenshots specs and qa's flows F4 keep their hooks. Mode buttons are now `mode-watch|mode-practise`
  (were `seg-*`), the 3D control `lesson-view`.

## How to check it

```
source ~/tacit/.orchestration/v2/env.sh; cd ~/tacit-wt/v2-ui2/web
npm run typecheck && npm run lint && npm test && npm run build        # vitest 48/48 (8 new)
grep -l 'mockFetch\|tacit.mock\|page-primitives' dist/assets/*.js | wc -l; grep -rl fonts.googleapis dist/ | wc -l   # 0, 0
npx playwright test --project=smoke                                     # full mock suite, incl. lessons.spec 18/18
# real stack (writes only under "QA Trainee"): LEARN_BASE=<web on a real backend> npx playwright test -c e2e/learn.config.ts
```

Results at 034afb5: typecheck, lint, build green; vitest 48/48; mock smoke 98/98 (incl. lessons.spec 18/18) (log
`evidence/ui2/slice1/e2e.txt`). Real stack: `learn.spec.ts` 6/6 against my scratch backend (:18721, its own
`TACIT_HOME` from copies of qa's real-model skills, `TACIT_SEED=0`, the lead's models called read-only), with
screenshots in `evidence/ui2/real/`.

Evidence: `evidence/ui2/slice1/*.png` (every view, light and dark, 1440 plus 1280 and 900), the self-review
against design.md in `evidence/ui2/slice1/review.md` (one accepted deviation: captions in a strip under the
video, so they never cover the expert's hands).

Note for anyone running Playwright from a worktree: the shared config reuses whatever answers on :5719, which
may be another worktree's dev server. I ran with an untracked local config on :5739.

## Next (slice 2)

Skill → Lesson (video with overlay chips, steps with inline answers to pending whys, work instruction and safety,
quiz preview, "Open as a trainee"), Skill → Audit (a step panel; its command needs the backend preview below),
Settings (General with the default lesson language, Box, Data, About), replacing `LegacySkillTabs`.

## Asked of the lead

`POST /api/pipeline/preview` key `audit` (app's `steps.py`): `params {video, worker}` → `commands.audit_run(skill_id,
basename(video), worker)`, so the Audit panel shows `tt tacit audit run <skill> <video> --worker NAME` as the form
changes, like DECISIONS 32 did for `ingest`. Until it exists the panel shows the job's own `cli` once the audit starts.
