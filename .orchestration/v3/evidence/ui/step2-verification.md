# ui step 2: a running policy's page, Train and Datasets: verification and what ran where

Branch `v3/ui` at **`362babe`** (main `1af337a` merged in: step 1, core slices 1-4, policy slice 1, train slice 1). The
branch changes `web/` only. Step 2 = `0a7ef39` (the model page, on main since step 1), `47309f2` Train, `02452e1`
Datasets, then, after train's slice: `893b12b` (train's built shapes), `3237df9` (job commands without `--json`, as
core's runner shows them), `afa6973` (install note), `18a7e34` (a11y: the open run's button).

## verification-loop

| Phase | Command (in web/) | Result |
|---|---|---|
| Types, lint | `npm run typecheck`, `npm run lint` | exit 0, 0 warnings (on `362babe`) |
| Unit | `npx vitest run` | 15 files, 95 passed (on `362babe`) |
| Build | `npm run build` | exit 0; no `mockFetch` in dist (on `362babe`) |
| Browser, mock | `npx playwright test --project=smoke`, alone | 160 passed on `362babe` (5.0m, 20:34-20:39 UTC) |
| Real, main's backend on :8740 | main `1af337a` from main's venv, scratch home `/tmp/ui-main-home.Pf2S`, my build of `362babe` | `TT_ROBOTICS_E2E_BASE=http://127.0.0.1:8740`: `models.spec.ts` 1 passed (11 mock-only skipped); `a11y.spec.ts` `/`, `/train`, `/datasets`, `/skills` light+dark 8 passed (20:33 UTC); `680-685-ui-real-axe.mjs`: the opened real run with its playback and X-VLA's Sim tab, no axe violations light+dark |
| Human pass, real | `680-ui-human.mjs` on main `2924ff9` (train's endpoints), 20:21-20:22 UTC | cart-pole trained from the page on the CPU, live log, curve, checkpoint, playback with video (`680-ui-human.md`) |
| Security, diff | grep of the diff; `git diff main..v3/ui --stat` | none; `web/` only |

## Target acceptance

| Row | State |
|---|---|
| 680.UI Train page: chips, start, progress, checkpoint, playback | **VERIFIED on the real API on the CPU** (20:21 UTC, `680-ui-human.md`): each chip's holder by name, the CPU chosen because no chip was free, `tt robotics train cartpole --backend cpu`, the live log (tt_rsl_rl installed, then 100 iterations), done in 47.5 s, the run with its curve from `GET /train/runs/{id}/metrics` (iteration 1 to 100) and its checkpoint. A chip run from the page: NOT RUN (every chip held; train ran chip runs from the CLI). On the mock: the chips_busy refusal naming the holders and the stop command |
| 685.UI Sim tab and checkpoint playback | Checkpoint playback **VERIFIED on the real API**: `tt robotics sim --checkpoint …`, task check 64 of 64 with its rule, the video played in the browser from `video_url` (`/api/robotics/sim/{id}/video`, 480×320, 10 s), the path on the box to copy (`685-ui-real-playback-light.png`). A served policy's closed loop: `POST /sim` with a model answers 501 on main, so the Sim tab shows "Not in this build of the app yet. `tt robotics sim xvla-base-p150` runs it from a terminal on the box." (`685-ui-real-sim-tab-501-light.png`); the loop itself on the mock |
| 682.UI Spec tab of a running policy | VERIFIED on the real API (19:59 UTC by me, `682-683-ui-real.txt`; 20:18 UTC by policy after its re-serve from the Models page, `evidence/policy/browser-serve-xvla/`) |
| 683.UI Check tab: run, field errors, copy curl | Run + curl VERIFIED on the real API (19:59 me, 20:18 policy). Field errors on the mock only (a wrong observation is policy's to send to its model) |
| 684.UI Bench tab | **VERIFIED on the real API by policy** (20:18 UTC, `evidence/policy/browser-serve-xvla/8-bench-tab.png`: `tt robotics bench xvla-base-p150 --requests 50`, client p50 138.7 / p95 180.4 ms, server and device, the control rate); quiet only, the loaded run on the mock |
| 686.UI Datasets page: validate, convert, field errors | on the mock (shapes proposed to data, `proposal-apis.md`); real NOT PERFORMED: data's endpoints not built; the page shows its D21 lines on main |
| 676.UI (step 1, by policy at 20:16-20:17) | the command and the ready state from the Models page on the real API; the live log was only "Done" (core: `serve --json` prints no checklist) and the ready line shows core's serve result `endpoint` `…:20000/v1` (status says `…:20000`): both core's, reported by policy |
| Light and dark, axe | VERIFIED on the mock for every page and result, and on the real build for `/`, `/train` (with a run opened and played), `/datasets`, `/skills`, a model's Sim tab |

## browser-qa

| Check | Result |
|---|---|
| Smoke | no console errors on the mock (the fixtures fail a test on any); on the real build none on Train, only the expected 501 of `POST /sim` with a model and the 405 of data's routes |
| Interaction | real: Train start, live log, the runs table, the curve's readout, checkpoint copy, playback; mock: everything incl. refusals and Datasets |
| Visual | `680-ui-real-*.png`, `685-ui-real-*.png` (real), `step2-*.png` (mock) |
| Accessibility | axe WCAG 2.2 AA clean as above; one real finding fixed (`18a7e34`, label in name) |

Verdict: SHIP step 2 to main. Train and checkpoint playback run on main's real API; Datasets keeps its D21 lines until
data's endpoints merge. Next (step 3): core slice 4's `GET /stacks` (real now: the Stacks section renders it, the new
per-instance state, holder and why are not shown yet) and `bundle` on status rows for the catalog's co-host rows.
