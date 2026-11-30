# Handoff: ui, slice 3 (Skills, Skill → Pipeline with robot results, New skill, Runs)

Branch `v2/ui` at **05c4bcd** in `~/tacit-wt/v2-ui`, main (6bfe983) merged in with no conflicts;
`git merge-tree main v2/ui` is clean. Web only (`git diff main...v2/ui -- . ':!web'` is empty).
Slice 2 is on main (93ffeeb).

## What is in it

| Commit | What |
|---|---|
| 94c9248 | Command blocks always show the whole command: they wrap between words (a flag never splits at its hyphen), copy button in its own column (DECISIONS 33). |
| 2781735 | Robot mock and types match robot v2 as it landed (Rate with Wilson CI, manifests, test_id only, 501 for gr00t/replay/test_ood/deploy). |
| 98c0b89 | Skills (`/`): TT Studio table with search, status chips, pipeline dots, Robot column (newest eval), rename, delete. |
| 34eaad4 | Skill page (`/skills/:id`): Pipeline / Lesson / Audit tabs. Pipeline = box line + one step panel per backend step with its results: task splits, dataset (formats, LeRobot validation, generator rate), train (loss by step with seed band, simulated validation per checkpoint with Wilson whiskers, seeds table), eval (Wilson bars, paired differences, McNemar, failure reasons, robot-ready), export (files, sha256). Lesson and Audit keep the v1 views (ui2 rebuilds them); `?tab=` redirects; menu: rename, edit consent, copy id, delete. |
| 97cb67f | Runs (`/runs`): every job with its exact command, kind/status filters, its log in a modal, `?job=` deep link (old jobs fetched by id), sidebar dot (red: a failure nobody opened). Running jobs' Took ticks (qa's fix). |
| 88d29df | New skill (`/new`): source (upload, webcam, sample), name, expert, consent, the backend's equivalent command (DECISIONS 32), Start → create + process → the skill's pipeline. Webcam embeds v1 live capture (with the coach) until it is rebuilt; it creates the skill with expert/consent and opens its pipeline. |
| 49347c9 | Run remaining steps = the skill step's `run_all` (DECISIONS 29), one server job, hidden when there is none. Robot steps show "waiting, Needs 01" until the skill is processed (DECISIONS 34). |
| adddb61 | Checked against a copy of the box's home on main (real robot results, 3 skills): an export's `validation.detail` is the LeRobot validator report (an object) and crashed the page; train `seeds` are ids, `checkpoints` rows, `files` names. Types, panels and mock now take the real shapes. The run job matches the app's (stages skill→eval, earlier ones skipped, no export, `--from`); the run panel follows the skill's newest `run` job (so it survives leaving the page) and waits while another step runs ("Needs: 06 Export to finish"). Export formats and dataset sources that answer 501 are not offered. |
| 9ce24f7 | New skill on a box without samples says so, links to Box and shows `tt tacit setup`; no preview call for a sample before one is picked (app 404s); "the command shows once a video is chosen" for an upload without a file. |
| 8ce9013 | The screenshots project follows live capture into the pipeline. |
| ad72267 | qa's flake: Playwright global setup imports every lazy module (27) once on the Vite dev server before the tests (2.3 s; retries if Vite reloads). Skipped for a built app. |

## Decisions (mine)

- **The run panel restores its job from `GET /api/jobs?kind=run&skill_id=…&limit=1`**: the skill step
  does not name the run job, so without it a page opened mid-run offered Run (a 409).
- **The run panel waits while any step of the skill runs** (not a contract rule): a run started then
  would re-run or 409 against it. It names the step: "Needs: 06 Export to finish".
- **Only supported options are offered**: export formats lerobot, lerobot-v21, npz (gr00t, mcap,
  onnx answer 501); the dataset `source` param (only scripted works) is not shown.
- **Mock run_all only once the skill is processed** (the app offers it before, starting at the skill):
  the mock cannot chain its v1 processing job into a run. The UI shows whatever the backend sends.
- New mock switch `tacit.mock.nosamples` (empty `/api/samples`); none in the real build.

## How to check it

```
source ~/tacit/.orchestration/v2/env.sh; cd ~/tacit-wt/v2-ui/web
npm run typecheck && npm run lint && npm test && npm run build    # vitest 40/40
grep -rlE 'mockFetch|tacit\.mock|page-primitives' dist | wc -l    # 0
npx playwright test --project=smoke                               # 80 (axe light+dark on every rebuilt route)
```

At 05c4bcd, from a cold Vite (no `node_modules/.vite`): typecheck, lint, build green; vitest 40/40;
0 mock strings and 0 remote fonts in dist; Playwright 99/99 (80 smoke + 19 screenshots), log
`evidence/ui/slice3/e2e.txt`, gates `evidence/ui/slice3/gates.txt`, every route light/dark in
`evidence/ui/slice3/*.png`. Real backend (main's app on my scratch home, a copy of `~/.tacit/data`,
:18713; models read-only): `evidence/ui/slice3/real/*_{light,dark}.png`: Skills, Runs, Box, New skill
with the real samples and ingest preview, and `sk_7ea1b33d` with dataset, train, eval and export
results open. No console errors on those pages after the fixes.

## For qa

- Test ids: Skills `skills-table`, `skill-row-{id}`, `skill-link-{id}`, `skills-search`,
  `skills-filter-{all|processing|ready|failed}`, `skill-menu-{id}`, `skill-robot-{id}`. Skill page
  `skill-tab-{pipeline|lesson|audit}`, `skill-meta`, panels `step-{key}` (`data-status`, incl.
  `waiting`) with `-run`, `-toggle`, `-needs`, `-command`, `-detail`, `-result-line`; run-all is
  `step-run`; results `result-task|dataset|export`, `loss-chart`, `simval-chart`, `seeds-table`,
  `eval-table`, `eval-{split}`, `robot-ready`, `failures-{split}`, `export-files`, `export-errors`.
  New skill `new-source`, `upload-drop`, `sample-list`, `sample-{id}`, `samples-empty`, `new-title`,
  `new-expert`, `new-consent`, `new-command`, `new-command-note`, `new-start`; embedded webcam
  capture `live-capture`. Runs `runs-table`, `run-row-{id}`, `run-log-{id}`, `runs-kind-*`,
  `runs-status-*`.
- `/studio` redirects to `/new`; the webcam is `/new?source=webcam`.

## Known, transitional

- Lesson and Audit tabs, `/lessons`, `/robot/:id` are v1 islands until ui2 / the cut (step 13).
- Robot results seen on real data for one skill (no baseline in its eval, so paired differences
  were checked on the mock only).
- The export step's description (app text) still lists GR00T, MCAP and ONNX, which answer 501.

## Next

The cut (step 13: landing, exchange, library, team, robot index/lab → `/skills/:id#step-train`, tour,
top bar, old primitives), accessibility pass (14), tests (15), docs and screenshots (16-17).
