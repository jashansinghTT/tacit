# QA results (v2), newest last

Running log of what QA ran and what it found. Suites: `tests/e2e/v2/` (API/CLI, Done 1-5),
`web/e2e/v2/` (browser, Done 3/5 and the design rubric), `tests/e2e/v2/tools/regress.sh` (Done 6).

## 2026-11-30T17:10Z · v2/qa@73b3d7b · acceptance suites written

| What | Command | Result |
|---|---|---|
| API suite self-tests | `uv run --project tests/e2e/v2 pytest tests/e2e/v2 -m offline` | 9 passed |
| API suite vs a v1 backend (:18714, no models) | `TACIT_URL=http://127.0.0.1:18714 uv run --project tests/e2e/v2 pytest tests/e2e/v2` | 9 passed, 51 skipped ("not landed" / needs earlier stage), 0 failed |
| Browser suite typecheck + lint | `npx tsc -p tsconfig.node.json --noEmit && npx eslint e2e/v2 --max-warnings 0` | clean |
| Browser suite vs the v1 mock (harness check) | `QA_MOCK=1 npx playwright test -c e2e/v2/qa.config.ts` (design, 3 shell tests) | runs; fails where v1 is not v2 (Geist font, no Vesper buttons, no box menu, no /studio redirect) as intended; skip link, focus contrast, reduced motion pass |
