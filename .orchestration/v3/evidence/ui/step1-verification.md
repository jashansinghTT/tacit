# ui step 1: verification-loop report and browser-qa verdict (merge gate, v3 D21)

Branch `v3/ui` at `e628682`, worktree `~/tacit-wt/v3-ui`, Node v24.22.3. Main merged in at `1da4060` (main at
`64756e2`: core slices 1-3 and the lead's web fix `cc0c7b7`; main's strings kept). The branch changes `web/` only.
Also on the branch: step 2's first part (`0a7ef39`, `/models/:name`), on mocks, every endpoint it reads answering the
D21 line on main.

## verification-loop (run on the committed tree, nothing edited during a run)

| Phase | Command (in web/) | Result | Baseline (main at 33b1ec4) |
|---|---|---|---|
| Build | `npm run build` | exit 0; no `mockFetch` in dist; no Google Fonts; no `dist/mock` | exit 0 |
| Types | `npm run typecheck` | exit 0 | exit 0 |
| Lint | `npm run lint` (0 warnings) | exit 0 | exit 0 |
| Unit | `npx vitest run` (on `e628682`) | 13 files, 81 passed | 10 files, 57 |
| Browser, mock | `npx playwright test --project=smoke` (on `e628682`) | 142 passed (4.8m, 19:39-19:44 UTC, run alone) | 119 |
| Browser, real (main's backend on :8740) | `TT_ROBOTICS_E2E_BASE=http://127.0.0.1:8740 npx playwright test --project=smoke e2e/models.spec.ts` | 1 passed at 19:44 UTC (catalog = the API row by row; Running is the real status table), 11 skipped (mock data) | |
| axe, real | same base, `e2e/a11y.spec.ts -g "/ has no axe violations|/skills has no axe"` | 4 passed at 19:44 UTC (light, dark) | |
| QA suite, mock | `QA_MOCK=1 npx playwright test -c e2e/v2/qa.config.ts` (on `1f267da`) | 94 passed, 1 failed on a transient `net::ERR_NETWORK_CHANGED` (rerun green) | not run before |
| Security | grep of the branch diff: secrets, `console.log`, `eval`, `innerHTML`, outside URLs | none | |
| Diff | `git diff main..v3/ui --stat` | `web/` only | |

## Target acceptance

| Item | State |
|---|---|
| 675.UI on main's real API: same rows, same verified marking, the command | VERIFIED (human pass `675-ui-human.md` + automated against :8740) |
| 676.UI: confirmation for unverified, the command | VERIFIED on main's API (tick box; core's real 409 refusal shown with its next step) |
| 676.UI: live log and ready state | VERIFIED on the mock; on hardware NOT PERFORMED (needs a chip this card does not own) |
| 677.UI: running models, busy/ready/down, Stop and Logs | VERIFIED on main's API (`677-ui-human.md`: 8 rows as the API, real logs, Stop up to its confirmation); busy/starting/down states on the mock; pressing Stop on the box NOT PERFORMED (every running model is core's) |
| D21: a section whose endpoint main lacks shows one plain line naming its command | VERIFIED on main (Running, Stacks, a model's page) and on the mock (`tt-robotics.mock.endpoints=models`) |
| Lead's review points: mock = tt's catalog on this box; tables fit 1280-1440 | VERIFIED (mock rows as `tt robotics list`; both tables fit from 1280 px, measured at 1280, 1366, 1400, 1440, 1920) |
| Light and dark, axe clean | VERIFIED (mock: page, dialogs, catalog failure states, the model page's tabs; real: `/`, `/skills`) |

Overall: PASS for step 1's merge.

## browser-qa

| Check | Result |
|---|---|
| Smoke | Real: `/` with 0 console errors besides the expected 404s of endpoints main lacks (once per load) and a refused serve's 409; mock: the fixtures fail a test on any other console error |
| Interaction | Real: filters, copy, Serve dialog, unverified confirmation, core's refusal, keyboard open/close; mock: the whole serve, stop and logs flows |
| Visual | 1280-1920 tables fit; light and dark screenshots `675-ui-real-{light,dark}.png`, `676-ui-real-refusal-light.png`, step-1 mock set |
| Accessibility | axe clean as above; named icon buttons; dialogs return focus to their opener |

Verdict: SHIP step 1 to main.
