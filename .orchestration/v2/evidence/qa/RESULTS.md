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

## Regression 20261130T172526Z · v2/qa@267cc72

| Suite | Result | Counts | Time | Log |
|---|---|---|---|---|
| backend | pass | 89 passed,1 skipped | 70 s | `regress/20261130T172526Z/backend.log` |
| sim | **FAIL** | 35 passed,2 skipped 2 errors | 24 s | `regress/20261130T172526Z/sim.log` |
| e2e-v2-self | pass | 9 passed | 0 s | `regress/20261130T172526Z/e2e-v2-self.log` |
| web-typecheck | pass | exit 0 | 16 s | `regress/20261130T172526Z/web-typecheck.log` |
| web-lint | pass | exit 0 | 6 s | `regress/20261130T172526Z/web-lint.log` |
| web-build | pass | exit 0 | 15 s | `regress/20261130T172526Z/web-build.log` |
| web-mock-e2e | **FAIL** | 6 failed,27 passed | 270 s | `regress/20261130T172526Z/web-mock-e2e.log` |
| web-v2-qa-mock | **FAIL** | 71 failed,12 skipped 7 passed | 654 s | `regress/20261130T172526Z/web-v2-qa-mock.log` |

## 2026-11-30T17:50Z · regression on main 32dd9a1 (app slices 1-2) · v2/qa@267cc72

`tests/e2e/v2/tools/regress.sh` (table and logs: `regress/20261130T172526Z/`), plus reruns noted below.

| Suite | Result | Note |
|---|---|---|
| backend (`uv run pytest backend/tests`, root env) | **89 passed, 1 skipped** | green |
| sim (`cd sim && uv run pytest tests`) | **37 passed, 2 skipped** | green in sim's own project. From the root env 2 errors (`test_web_assets.py`: no `trimesh`; the root dev group lacks it). regress.sh now uses sim's project. |
| QA self-tests | 9 passed | |
| web typecheck / lint / build | pass / pass / pass | |
| web mock e2e (smoke project) | 27 passed, 6 failed | the 6 are all `flows.spec.ts`, a real-stack suite (known, tacit-map §11.6); excluded from the mock run from now on |
| QA v2 UI checks on the mock | 7 passed, 71 failed, 12 skipped | expected: main still has the v1 UI; informational until v2/ui merges |
| API acceptance vs QA app :18714 (main + v2/qa) | 13 passed, 50 skipped, 0 failed | new passes: health identity; `/api/pipeline` (setup + 4 `tt serve … --device-id N --port P`, chips/ports as CONTRACT 6); jobs list order/filter; contract 404s |
| jobs contract on a real job (`test_jobs.py`) | 1 passed, 1 skipped | process job: `job.cli` == step command, typed WS log lines == stored log, cancel → cancelled, log kept, `log_tail` = last 50, `after=` paging, step summary "Cancelled during …", skill back to draft, second cancel 409. Skipped: CLI verbs behind shown commands (`tacit cancel` not in the CLI yet). |

Not landed yet (skips): CLI verbs other than `serve`; `/api/box` devices + `host_load`; `TACIT_FAULT`; robot v2 API; `tt tacit`, `tt launch tacit`.
Read-only look at the stack (17:29Z, `tt model ps --json`): llm healthy; vision, speech and gr00t "starting" after 8-14 min (tt from branch C at 8be50bd; the readiness fix e628665 is not in that install). Done 2 will check this on the integration build.

## Regression 20261130T175612Z · v2/qa@f42680d

| Suite | Result | Counts | Time | Log |
|---|---|---|---|---|
| backend | pass | 97 passed,1 skipped | 44 s | `regress/20261130T175612Z/backend.log` |
| sim | pass | 37 passed,2 skipped | 15 s | `regress/20261130T175612Z/sim.log` |
| e2e-v2-self | pass | 9 passed | 1 s | `regress/20261130T175612Z/e2e-v2-self.log` |
| web-typecheck | pass | exit 0 | 8 s | `regress/20261130T175612Z/web-typecheck.log` |
| web-lint | pass | exit 0 | 5 s | `regress/20261130T175612Z/web-lint.log` |
| web-build | pass | exit 0 | 7 s | `regress/20261130T175612Z/web-build.log` |
| web-mock-e2e | pass | 25 passed | 182 s | `regress/20261130T175612Z/web-mock-e2e.log` |
| web-v2-qa-mock | **FAIL** | 73 failed,12 skipped 7 passed | 935 s | `regress/20261130T175612Z/web-v2-qa-mock.log` |

## Regression 20261130T181656Z · v2/qa@cf7f12a

| Suite | Result | Counts | Time | Log |
|---|---|---|---|---|
| backend | pass | 104 passed,1 skipped | 41 s | `regress/20261130T181656Z/backend.log` |
| sim | pass | 37 passed,2 skipped | 14 s | `regress/20261130T181656Z/sim.log` |
| e2e-v2-self | pass | 11 passed | 0 s | `regress/20261130T181656Z/e2e-v2-self.log` |
| web-typecheck | pass | exit 0 | 6 s | `regress/20261130T181656Z/web-typecheck.log` |
| web-lint | pass | exit 0 | 4 s | `regress/20261130T181656Z/web-lint.log` |
| web-build | pass | exit 0 | 6 s | `regress/20261130T181656Z/web-build.log` |
| web-mock-e2e | pass | 39 passed | 170 s | `regress/20261130T181656Z/web-mock-e2e.log` |
| web-v2-qa-mock | **FAIL** | 32 failed,12 skipped 48 passed | 205 s | `regress/20261130T181656Z/web-v2-qa-mock.log` |
