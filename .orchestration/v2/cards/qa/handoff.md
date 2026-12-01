# Handoff: qa (final pass on release v2.0.0b1 = 39835f2)

Branch **`v2/qa` at `32686ed`**, worktree clean, main fe2ea6d merged in (fd089f2). Merging it into main adds only test
code: `tests/e2e/v2/` (the API and CLI acceptance suite with its own uv project, `tools/regress.sh`,
`tools/review-ui.sh`, `tools/final_shots.py`), `web/e2e/v2/` (the browser checks, `qa.config.ts`, the walkthrough)
and the ported v1 flows in `web/e2e/flows.spec.ts`. No product code, no `.orchestration/` files of mine.

## Merge gate

- **Every Done-means flow has a test that passes on the real stack, with evidence** (`evidence/qa/RESULTS.md`, the
  FINAL entries; one page: `evidence/qa/SUMMARY.md`):
  - API on 39835f2 (`runs/20261130T235604Z-api/`): 65 passed, 5 failed, 3 skipped; the 5 failures are Done 2 on
    GR00T alone (the user's item, DECISIONS 31). Done 3 all pass; Done 4 at the realistic preset all pass (test-id
    99/100 [94.6, 99.8], test-ood 52/100 [42.3, 61.5] vs scripted 99/100, consent, exports, deploy, 5-min soak 0
    errors, redeploy twice). DECISIONS 40 passes (`runs/20261130T235808Z-api/`); Done 5 failure cards 3/3 and the
    failed-job sweep on a fault instance; an interrupted job's log line checked through `tt tacit logs`.
  - Browser on 39835f2 (`pw/final-39835f2-real/`): 100 passed, 0 failed (skips by design), incl. Watch on a real
    eval, Lessons, the player, Skill → Lesson and Audit, Settings; loaded failure card 2/2 on the fault instance.
  - Final evidence (DECISIONS 41): `pw/final/` (18 pages × light and dark at 1440px, README) and
    `pw/final/walkthrough.webm` (104 s, 2.2 MB).
- **Design rubric signed off**: every item ✓ on 39835f2 (`design-rubric.md`, `reviews/final-39835f2.md`). Two small
  deviations for you to accept or route: Settings → Box shows no tt-cli version; SOP headings one size down (keeps
  the outline under "Work instruction"). Wrapping commands is DECISIONS 33.
- **Suites green**: `regress/20261201T003552Z` (RESULTS.md), all green at 3cece74: backend 224 passed + 2 skipped, sim 172 + 6, web typecheck/lint/build, web unit 67, mock e2e 119, QA browser checks on the mock 104 (+16 skipped by design), QA self-tests 11. 32686ed adds only the F7 port (eslint and typecheck clean). v1 flows on the release: F2 and F5 pass; F3/F4 need `scripts/e2e/ui.sh`'s media (off-limits to qa); F7 fails only on GR00T.

## Open, with owners (none blocks)

- GR00T N1.7 on chip 3 (Done 1-2): the bundle does not come up on this box. The user's (DECISIONS 31).
- Held-out generalisation of the two-move jars policy (robot): 52/100 vs the scripted expert's 99/100; honest and
  reproducible across 8174a34, 3bdf2bc and 39835f2.
- app: the DECISIONS 40 draft step title is cut mid-word ("…into the va (5×)"); "1 steps"; jobs interrupted under
  older builds have no error line (new ones do).
- ui: with the LLM down the pipeline banner counts 7/9 but names only GR00T; best-practice heading order (an h3 after
  the page h1) on 5 pages and one empty table header.
- robot/ui: the Deploy step reads "Not run" once a deployment is stopped, so a soak's result is not on the page.

## Running it again

- QA's app: `TACIT_HOME=~/.cache/tacit-qa/home-final TACIT_SEED=0 tacit serve --port 18714` (the installed release;
  still up). A fault instance for Done 5: the same with `TACIT_FAULT=process`, its own home and port.
- API: `TACIT_URL=http://127.0.0.1:18714 QA_TACIT_HOME=~/.cache/tacit-qa/home-final QA_PRESET=realistic QA_KEEP=1 uv
  run --project tests/e2e/v2 pytest tests/e2e/v2` (add `QA_FAULT_URL=…` for Done 5, `QA_D40=1 QA_D40_UI=1` for
  DECISIONS 40, `QA_STRICT=1` for the gate). Settings in `tests/e2e/v2/README.md`.
- Browser: in `web/`, `TACIT_E2E_BASE=http://127.0.0.1:18714 QA_SKILL_ID=<a skill with an eval> npx playwright test -c
  e2e/v2/qa.config.ts`; the walkthrough with `QA_WALKTHROUGH=1 … walkthrough --project=light`.
- Regression: `tests/e2e/v2/tools/regress.sh` (appends a table to RESULTS.md).
