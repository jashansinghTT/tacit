# Card `ui2`: Lessons, the Lesson player, Skill → Lesson and Audit, Settings

Owner: `tacit-v2-ui2`. Worktree `~/tacit-wt/v2-ui2`, branch `v2/ui2` (from `main` after the `ui`
foundation is merged). Starts when the lead enables it. Lead: `LEAD.md`.

## Read first

- `~/tacit/.orchestration/v2/{PLAN,DECISIONS,CONTRACT}.md`.
- `research/design.md`: sections 1-7 (the system), 8 (IA), 9 (page specs for Lessons, Lesson, Skill →
  Lesson and Audit, Settings), 11 (accessibility), 12 steps 11-12.
- The `ui` card's `handoff.md` and the primitives it built (reuse them; do not fork them).
- ECC reference skills: `frontend-design-direction`, `make-interfaces-feel-better`, `frontend-a11y`,
  `react-testing`, `e2e-testing`.

## Goal

Lessons for new hires that a plant would use daily: the lessons list with a Progress tab, the trainee
player (watch with narration, captions and 9 languages; practise with the live match score; "Ask the
expert" as an Open WebUI-style chat panel with the voice tutor; quiz; a passed record), Skill → Lesson
(video, steps, safety, the work instruction, inline answers to pending whys) and Skill → Audit (its job
as a step panel), and the Settings modal (General, Box, Data, About). The Reflex glove, personas,
certificate art and intro music are gone.

## Merge gate

Typecheck, lint, build, mock e2e and axe (light and dark) green; screenshots and a self-review against
design.md in `~/tacit/.orchestration/v2/evidence/ui2/`; the old Learn pages and their redirects
replaced.
