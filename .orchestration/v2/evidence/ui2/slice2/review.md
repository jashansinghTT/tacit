# ui2 slice 2: self-review against the design brief

Skill → Lesson, Skill → Audit (checklist step 11, second half) and the Settings modal (step 12), checked
against `research/design.md` sections 7, 8.2-8.3, 9 and 11. Screenshots here are the mock build at 1440×900
in light and dark; `real/` is the same UI against a real backend (my scratch backend on :18721: main's backend
code, its own `TACIT_HOME` from copies of qa's real-model skills, `TACIT_SEED=0`, the lead's models called
read-only).

| Brief | Where | Verdict |
|---|---|---|
| 9 Skill → Lesson: "the editor's view of what trainees get" | `skill-lesson-*.png`, `real/skill-lesson.png` | Done. A line says how many whys are still drafted, and "Open as a trainee" opens `/lessons/:id`. |
| 9 the video player with overlay toggle chips (Hands, Gaze, Parts, Body) | `skill-lesson-*.png` | Done, with the step under the playhead named on the video and the sample-footage credit under it. The v1 Twin tab lives on as a Video \| 3D toggle (three.js lazy). |
| 9 steps: title, instruction, a "Why" block `border-l-2 border-vesper-border-accent-base pl-vesper-4 copy-sm`; an inferred why gets `Tag warning-subtle` "Inferred" and an "Answer" action (voice or text) replacing the Answer-questions tab | `skill-lesson-steps-*.png` | Done. Answer opens an inline form: "Answer by voice" (Whisper on chip 1) or type, then Save; the why becomes the expert's own, the lesson and tutor read it (e2e checks the trainee's player shows it). A step whose coach question is still open shows it, with "Play the question". |
| 8.2 the count shows as a badge on the tab | `skill-lesson-*.png` | Done: "Lesson (2)". It now counts steps that wait for the expert (drafted why or open question), not only open coach questions: an uploaded video has drafted whys and no questions, and showed 0 before (`real/`: "Lesson (6)"). |
| 9 "Work instruction" (the SOP markdown) and safety notes | `skill-lesson-sop-*.png` | Done in Vesper type (headings, lists with mono numbers, tables), with "Download .md". |
| 9 a quiz preview | | Done: questions with the right answer tagged. |
| 8.3 `?tab=overview\|twin\|sop\|answer` → Lesson | e2e | Done; `sop` and `answer` land on those parts, `twin` opens the 3D view. |
| 9 Skill → Audit: a step panel "Audit a worker's run" with an upload, a worker name and the command; runs as a job (decode, perceive, align, report) | `skill-audit-*.png`, `skill-audit-running-*.png`, `real/skill-audit-*.png` | Done on the shared `StepPanel` (one optional `inputs` slot added for the upload). The command is the backend's preview (`audit` key, DECISIONS-style addition by app) and then the job's own `cli`; e2e checks they are the same. Stages show their models and chips, then the log, failure card and Re-run. |
| 9 result: a table (step, status done/missing/out of order, time against the expert, gaze check) and the narrative as `copy-sm` | `skill-audit-*.png` | Done, TT Studio table recipe; statuses are tags with words; slower-than-expert times say so to screen readers; each row plays that step in the worker's and the expert's video side by side. |
| 9 past audits appear in a list below | | Done, as a table with Open. |
| 9 Settings modal width 640, Vesper Tabs primary, changes apply at once | `settings-*.png` | Done; the dialog keeps one height across tabs. |
| 9 General: ThemeSwitcher lg and the default lesson language | `settings-general-*.png` | Done; remembered (`tacit.lang`) and shared with the player's own language switch. |
| 9 Box: CopyFields for the backend URL, versions, the endpoint per group (name, chip, port), a CommandBlock with `tt model ps` | `settings-box-*.png`, `real/settings-box.png` | Done; the command is `/api/box` `ps_command`, rendered by the backend (added by app at my ask). tt-cli's version is not known to Tacit and is not shown rather than guessed. |
| 9 Data: the data directory, the exports directory and the consent text | `settings-data-*.png`, `real/settings-data.png` | Done; the data directory is `/api/health` `data` (added by app). Exports are per skill (`skills/<skill>/robot/exports/`, CONTRACT 3), said as such. The consent sentence is one constant New skill also uses. |
| 9 About | `settings-about-*.png` | Kept as ui built it. |
| Lead's question on Lessons: one teal Continue | `lessons-up-next-*.png` | It marks the lesson to pick up next; it now says "Up next" on the card. |
| 11 a11y | | axe (WCAG 2.2 AA) clean light and dark on Lesson (with an answer form open), Audit (with a file chosen) and every Settings tab. Fixed on the way: step time buttons named by their visible time, the drop zone named by its content. |

Removed with this slice: `LegacySkillTabs`, the v1 Overview, Twin, SOP, Answer and Verify tabs, and the unrouted
`SkillDetail` page (also in ui's cut; both deleting it merges cleanly).

Known and left:
- PERSONAS / `X-Tacit-User` and the exchange client, queries and mock wait for ui's cut (slice 4) to reach main:
  the exchange pages still import them there.
- qa's real-stack `flows.spec.ts` still drives v1 ids on the skill page (`steps-list`, `tab-sop`, `sop-panel`,
  `tab-verify`); new ids are in the handoff for qa.
