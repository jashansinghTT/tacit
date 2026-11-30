# Status: qa
State: running
Updated: 2026-11-30T17:55:14+00:00

## Works
- v2/qa @ 3b89691 (main 32dd9a1 merged). All results in evidence/qa/RESULTS.md.
- Suites:
  - `tests/e2e/v2/` API/CLI acceptance, Done 1-5 + CONTRACT 1-4 (strict mode for the gate, hardware
    tests owner-only). Vs QA app on main 32dd9a1: 13 passed, 50 skipped (not landed / stack down), 0 failed.
    `test_jobs.py` (job.cli == step command, typed WS log == stored log, cancel, log kept) passes on slice 2.
  - `web/e2e/v2/` Playwright (`*.qa.ts`, `e2e/v2/qa.config.ts`): routes light/dark at 1440/1024/390,
    axe, console + foreign-request guard, design checks R-*, step panels, copy (secure/insecure/LAN),
    live log, failure card (fault instance), New skill, Runs, Box, keyboard walk, shell-state shots.
  - `tests/e2e/v2/tools/regress.sh` (Done 6) and `review-ui.sh` (review a branch exactly as committed).
- Regression on main 32dd9a1: backend 89/1s, sim 37/2s, web static green, mock e2e 27 (real-stack
  flows excluded), QA self-tests 9.
- Design review of v2/ui@513764d (shell): passes; 7 findings sent to the lead for ui
  (evidence/qa/reviews/ui-513764d.md). Rubric updated (design-rubric.md, Reviews table).
- QA app: `TACIT_HOME=~/.cache/tacit-qa/home-18714 TACIT_FAULT=process .venv/bin/tacit serve --port 18714`.

## Next
1. Re-review v2/ui on each new commit (primitives, Box, Skills, Pipeline, Runs) with review-ui.sh.
2. Regression + API suite on every merge to main.
3. Real-stack runs (Done 2/3/4) once the lead says the stack and app are up.

## Blockers
None.

## For the lead
- FYI app: from the root env, `uv run pytest sim/tests` errors 2 tests (no trimesh in the root dev
  group); sim's own project is green.
- CONTRACT 4 lookup order: an explicit TACIT_URL should win over `$TACIT_HOME/run/app.json`
  (today app.json would win, so `TACIT_URL=… tacit jobs` can talk to a different app).

## Needs the user
