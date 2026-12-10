# ui step 2: a running policy's page, Train and Datasets: verification and what ran where

Branch `v3/ui` at `552d0ba` (main merged in: step 1, core slices 1-3, policy slice 1). The branch changes `web/` only.
Step 2 = `0a7ef39` (the model page, already on main with step 1), `47309f2` Train, `02452e1` Datasets.

## verification-loop

| Phase | Command (in web/) | Result |
|---|---|---|
| Types, lint | `npm run typecheck`, `npm run lint` | exit 0, 0 warnings |
| Unit | `npx vitest run` | 15 files, 94 passed (train mock 7, datasets mock 6 new) |
| Build | `npm run build` | exit 0; no `mockFetch` in dist |
| Browser, mock | `npx playwright test --project=smoke` on `02452e1`, alone | 160 passed (5.2m, 19:58-20:04 UTC); new `train.spec.ts` 7, `datasets.spec.ts` 7, a11y `/train` and `/datasets` light+dark 4 |
| Real, main's backend on :8740 | `~/tacit` at `39dee2d` (policy slice 1), my web build of `02452e1` | the model page's Spec and Check on X-VLA (chip 3) through the real API; Train and Datasets show their D21 lines (train's and data's endpoints are not on main: `/chips`, `/train/*` 404, `/dataset/*` 405) |
| Security, diff | grep of the diff; `git diff main..v3/ui --stat` | none; `web/` only |

## Target acceptance

| Row | State |
|---|---|
| 682.UI Spec tab of a running policy | VERIFIED on the real API (19:59 UTC): X-VLA's spec, "Reduced: through an adapter", 3 cameras, state 8, actions 20 × 30, the adapter's notes, `tt robotics spec xvla-base-p150` (`682-683-ui-real.txt`, `682-ui-real-spec-xvla-light.png`); GR00T and the reference server's specs on the mock |
| 683.UI Check tab: run, field errors, copy curl | Run + curl VERIFIED on the real API: the demo check of X-VLA passed (client 900, server 895, device 816 ms; actions [30×20]); the copied curl pasted in a terminal: HTTP 200 in 0.53 s, actions 30×20 (`683-ui-real-check-xvla-light.png`). Field errors: on the mock (a wrong state width named, nothing sent); on X-VLA not tried (a wrong observation is policy's to send to its model) |
| 684.UI Bench tab | on the mock (quiet and loaded side by side, the control rate); real NOT PERFORMED: a bench loads policy's model during its measurements: asked for a window |
| 685.UI Sim tab and checkpoint playback | on the mock; real NOT PERFORMED: `POST /sim` with a served model answers 501 in train's build, train's endpoints are not on main |
| 680.UI Train page: chips, start, progress, checkpoint, playback | on the mock (train's built shapes, its real CPU runs and curves); real NOT PERFORMED: not on main |
| 686.UI Datasets page: validate, convert, field errors | on the mock (shapes proposed to data, `proposal-apis.md`); real NOT PERFORMED: data's endpoints not built |
| Light and dark, axe | VERIFIED on the mock for every new page and result; on the real build for `/`, `/skills`, `/train`, `/datasets` |

## browser-qa

| Check | Result |
|---|---|
| Smoke | no console errors on the mock (the fixtures fail a test on any); on the real build only the expected 404/405 of endpoints main lacks |
| Interaction | model page tabs; Train: start, refusal, live run, curve, playback; Datasets: validate (fits, does not fit, no dataset), convert, validate the copy |
| Visual | `step2-*.png` (Train, Datasets), `682-*`/`683-*` (real X-VLA) |
| Accessibility | axe WCAG 2.2 AA clean as above; the reward chart is a labelled image with keyboard readout |

Verdict: SHIP step 2 to main (each page on the real API as its endpoints merge; until then the D21 line).
