# ui2 slice 1: self-review against the design brief

Lessons (`/lessons`, tabs Lessons · Progress) and the Lesson player (`/lessons/:id`), checked against
`research/design.md` sections 6-9 and 11, step 11 of the checklist. Screenshots here are the mock build at
1440×900 unless named (`-1280`, `-900`), each in light and dark. `real/` (one level up) is the same UI against a
real backend with the real models (my scratch backend on :18721, its own `TACIT_HOME` built from copies of
qa's real-model skills; models called read-only).

| Brief | Where | Verdict |
|---|---|---|
| 8.1 route `/lessons`, header "Lessons", tabs Lessons · Progress (`?tab=progress`) | `lessons-*.png`, `progress-*.png` | Done. `/team` lands on the Progress tab, `/learn` and `/learn/:id` on the new pages (e2e). |
| 9 Lessons: grid `repeat(auto-fill,minmax(18rem,1fr))`, step 1 keyframe on a media surface, title `label-md`, "6 steps · 0:38" `label-xs-mono`, progress `ProgressBar sm`, Start/Continue, primary on the most recent card only | `lessons-*.png` | Done. "Review" once passed. The primary card is the one touched most recently and not passed, else the first not passed (e2e checks exactly one primary). |
| 9 trainee picking first: `Select` "Who is learning?", names seen on the box plus "Add a name", remembered in localStorage | `lessons-*.png` | Done (`tacit.trainee`). Names come from progress records and trainees in `/api/users`; names compare case- and space-insensitively like `people.ensure_person`. |
| 9 Progress table: Trainee · Lesson · Steps practised · Best match · Quiz (Passed / ---) · Updated | `progress-*.png` | Done, TT Studio table recipe (7.5). Records of one person for one lesson merge (seeded `u_sam` and name-based `x_samokafor` ids). Quiz shows "Not passed · 33%" when taken and failed; a download icon when the backend made a pass record. Filter chips Everyone / the trainee. |
| 8.1 header `Lessons › <title>` | `player-*.png` | Done via `useHeaderTitle`. |
| 9 player left: rail at `--tacit-rail-width`, history-panel look, `01`… mono, title, time range mono, active `tint-neutral-300`, done shows a `Checkmark`, quiz last | `player-watch-*.png` | Done. Rail also carries the lesson (title, expert, length) and "Learning as … · Change". |
| 9 centre toolbar 64px: Tabs secondary Watch \| Practise, language `Select sm`, "3D" toggle | `player-*.png` | Done. 3D is a Vesper `Toggle` Video \| 3D; three.js loads only when 3D is picked (checked in the build: the lesson chunk lists `three` only in the lazy import's preload). |
| 9 video on a media surface with captions; step title `heading-xs`, instruction `copy-md`, why block, controls (Play/Pause, speed `Chip`s, overlay `Chip`s, narration `Switch`) | `player-watch-*.png` | Done. Deviation: captions sit in a strip under the video, part of the media surface, instead of over it: over a 576px-wide video they covered the expert's hands, which is what a trainee is watching. Auto-advance `Switch` and "Say it again" kept from v1. |
| 9 why block `border-l-2 border-vesper-border-accent-base pl-vesper-4`; inferred why tagged | `player-watch-*.png` | Done: "In Maria's words" (accent-subtle) or "Inferred" (warning-subtle) with "Drafted from the video; Maria has not confirmed it yet." No pronouns are inferred from names. |
| 9 right: "Ask the expert" at `--tacit-aside-width`, TT Studio chat: user bubbles `bg-vesper-background-accent-base`, answers plain `copy-sm`, source chips "Step 2 · Maria's answer", composer with Microphone and Send, voice answers captioned | `player-ask-*.png`, `real/lesson-tutor-voice.png` | Done. Step sources are chips that open the step; expert answers are a tag. The sentence being spoken is underlined (the caption). One language control for the lesson, its narration and the tutor (the v1 panel had a second one). |
| 9 below 1440px Ask becomes a right `Sheet` from the toolbar; below 1024px the rail becomes a `Select` | `player-1280-ask-sheet-*.png`, `player-900-*.png` | Done, no horizontal scroll at 900px (e2e). |
| 9 `lang` on translated text | | Done on the rail, step text, safety, quiz, captions and each tutor turn. |
| 8.2 Practise kept (camera, live match score, hint) | `player-practise-*.png`, `real/lesson-practice.png` | Done on the real models: match and phase as mono numbers with `ProgressBar`s (ScoreRing is a deleted primitive), one hint at a time, the expert's step in picture-in-picture. |
| 8.2 quiz at the end of the rail; certificate art cut, "Passed · date" record | `player-quiz-*.png`, `progress-*.png` | Done. Answered choices are plain text with "Your answer" / "Right answer" tags (disabled radios read at 2:1). |
| 8.2 cut: Reflex glove, intro music, personas, certificate art | | Done: `features/reflex`, `lib/mock/learn.ts`, the music bed in narration, `pages/Team.tsx` and `features/learn/team.tsx` deleted; sessions carry the trainee's name (CONTRACT 2b). |
| 7.7 empty states with EmptyPill | | No lessons, no progress, lesson not found, no steps yet. |
| 7.8 never toast progress | | v1's "Every step practised" toast is now a line in the practice panel. |
| 11 a11y | | axe (WCAG 2.2 AA) clean light and dark on Lessons, Progress, the player, practise, a tutor answer and quiz results. Fixed on the way: active rail meta text contrast, speed chip names matching their visible text, a focusable control after the quiz result. Status regions: practice hint/step done, tutor answered, quiz result. |
| 2 / 13 fonts offline, no mock in the real build | | `grep fonts.googleapis dist/` and mock strings in `dist/assets`: 0 and 0. |

Known and left:
- The real skills' step titles still read "Insert Jar into Jar" (`real/`): content, being fixed by `app` (DECISIONS 35).
- `TwinViewer` (shared, legacy) draws its part labels with v1 classes inside the 3D canvas; they sit on the dark
  media surface, so they read, but are not Vesper. It is replaced when the 3D twin is next touched.
