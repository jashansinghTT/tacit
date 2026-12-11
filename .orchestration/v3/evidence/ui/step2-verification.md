# ui step 2 (+ qa F2-F5, data's shapes, the first of step 3): verification and what ran where

Branch `v3/ui` at **`2e34ed9`** (main `ca88326` merged in: step 1, core slices 1-4, policy slice 1 and its follow-up,
train slice 1, data slice 1). The branch changes `web/` only.

What it holds beyond main: the model page's Check/Bench/Sim (`0a7ef39`, on main with step 1), Train (`47309f2`),
Datasets (`02452e1`), then train's built shapes (`893b12b`), job commands without `--json` (`3237df9`), the install note
(`afa6973`), a11y label in name (`18a7e34`); stack instance states and Stop only for what a stack started, the
catalog's running co-host bundle (`0077bb4`, `b90271d`); qa F2-F4 (`6fd0f2f`), F5 (`cded7e3`); a test that waited for a
dialog's fade-in (`62828b8`); the Datasets page on data's shapes (`55647d2`), a spec on disk (`c7e1148`), status first
(`2e34ed9`).

## verification-loop

| Phase | Command (in web/) | Result |
|---|---|---|
| Types, lint | `npm run typecheck`, `npm run lint` | exit 0, 0 warnings (on `2e34ed9`) |
| Unit | `npx vitest run` | 15 files, 97 passed (on `2e34ed9`) |
| Build | `npm run build` | exit 0; no `mockFetch` in dist (on `2e34ed9`) |
| Browser, mock | `npx playwright test --project=smoke`, alone | 163 passed on `2e34ed9` (5.4m, 21:31-21:36 UTC) |
| Real, main's backend on :8740 | main's venv, scratch home `/tmp/ui-main-home.Pf2S`, my build of `2e34ed9` | main `ca388cb` (contains data slice 1) at 21:36-21:37 UTC: `TT_ROBOTICS_E2E_BASE=http://127.0.0.1:8740`: `models.spec.ts` 1 passed (12 mock-only skipped); `a11y.spec.ts` `/`, `/train`, `/datasets`, `/skills` light+dark 8 passed; the human passes above |
| Human passes, real | `680-ui-human.md` (Train, 20:21), `686-ui-human.md` (Datasets, 21:30), `qa-f2-f5-ui.md` (21:12), the Stacks section and catalog (20:57-21:00) | as below |
| Security, diff | grep of the diff; `git diff main..v3/ui --stat` | none; `web/` only |

## Target acceptance

| Row | State |
|---|---|
| 680.UI Train page | **VERIFIED on the real API on the CPU** (`680-ui-human.md`): chips and holders, a run from the page, live log, curve from the metrics endpoint, checkpoint. A chip run from the page: NOT RUN (no chip free) |
| 685.UI Sim tab and checkpoint playback | Playback **VERIFIED on the real API** (64/64, the video from `video_url`). The served-policy loop is not on main (501): the Sim tab names only what works today (qa F3) |
| 682.UI Spec tab | VERIFIED on the real API (X-VLA: me 19:59, policy 20:18) |
| 683.UI Check tab: run, field errors, copy curl | Run + curl VERIFIED (19:59, 20:18). **Field errors VERIFIED on the real API** (21:12): a wrong observation names each field from policy's card, nothing sent, no crash (qa F2, `qa-f2-f5-ui.md`) |
| 684.UI Bench tab | VERIFIED on the real API by policy (20:18, quiet); loaded on the mock |
| 686.UI Datasets page | **VERIFIED on the real API** (`686-ui-human.md`): validate against the served X-VLA and against a spec on disk, field errors named, convert, validate the copy, a refusal with what to do, fine-tuning not available with why and the hardware a job needs |
| 676.UI / 677.UI (step 1), stacks | The Stacks section on core's real stacks: each instance's state, holder and why; Stop only when the stack started something (`step3-ui-real-stacks-*.png`); the catalog marks a running co-host bundle ("Running as speech") and holds Serve until status answers |
| Light and dark, axe | VERIFIED on the mock for every page, dialog and result, and on the real build for `/`, `/train`, `/datasets`, `/skills`, a run with its playback, a model's Sim tab |

## browser-qa

| Check | Result |
|---|---|
| Smoke | no console errors on the mock (the fixtures fail a test on any); on the real build only the browser's lines for expected 501/409 answers |
| Interaction | real: Train start to playback; Datasets validate, convert, validate the copy; Check's field errors; stacks and the catalog read-only |
| Visual | `680-ui-real-*`, `685-ui-real-*`, `686-ui-real-*`, `683-ui-real-field-errors-light.png`, `step3-ui-real-stacks-*` |
| Accessibility | axe WCAG 2.2 AA clean as above |

Verdict: SHIP to main.

For core: on a non-zero exit the runner keeps only the card, so a dataset that does not fit (validate exit 1) loses its
ValidationReport; the page shows the card's detail lines. The vision co-host's status bundle read `tacit/cohost-vision`
before the cold cycle and `tt-robotics/cohost-vision` after it.
