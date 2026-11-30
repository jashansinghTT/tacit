# QA summary: Tacit v2 against "Done means" (draft, kept current by the qa card)

Last updated 2026-11-30 21:45 UTC on main `548828f`. Details and every run: `RESULTS.md`. Design review:
`design-rubric.md` and `reviews/`. Suites: `tests/e2e/v2/` (API and CLI) and `web/e2e/v2/` (browser), both on
branch `v2/qa`.

| Done means | Status | Evidence |
|---|---|---|
| 1. `tt launch tacit` brings up 9 models on 4 chips and the app, prints the URL; a second run says "already running"; `tt launch stop tacit` stops only what it started | **Met except GR00T**: cold launch, rerun in 0.61 s with nothing restarted, partial restart, no-clobber refusals, rollback and stop all pass on the box (cli's H-steps, checked by QA's `test_hardware_plan_on_record`). GR00T's bundle hangs on this box, so 8 of 9 models answer | `evidence/cli/hardware.md`; RESULTS 20:35Z |
| 2. `tt tacit status` and `tt model ps` show every group healthy | **Met except GR00T**: vision, speech and llm healthy everywhere (status, `tt model ps`, member health, `/api/box`); no group stuck in "starting" while it answers | RESULTS 21:31Z |
| 3. A video becomes a skill from New skill and from `tt tacit skill ingest`, with the real models | **Met**: both paths on the chips in about 1-3 minutes per clip; steps, whys, SOP with checks, 3D verification, narration that Whisper reads back; expert and consent kept | RESULTS 21:31Z, 21:43Z; `reviews/content-done3.md` |
| 4. The robot pipeline from the CLI and the UI with the same commands, honest numbers | **Met at the quick preset; realistic preset running**: every step's command is the one the CLI runs; Wilson intervals recomputed and matching; held-out split reported honestly (7/20 vs scripted 20/20, p 0.0002); LeRobot v3 and MCAP exports verified; deploy parity and a clean soak; GR00T's baseline answers "unsupported until M3" | RESULTS 21:31Z |
| 5. The UI: 7 routes in Vesper light and dark, axe-clean, no console errors, exact command on every step, copy over plain HTTP, live logs, failure cards | **Met for 6 of 7 routes** (Lessons and two Settings tabs belong to the staged ui2 card): 83 browser checks pass on the real stack | RESULTS 21:43Z; `reviews/ui-main-548828f.md` |
| 6. Every suite green in both repos | **Met in Tacit** (backend 203, sim 139, web unit 40, mock e2e 80); tt-cli's counts are the cli card's | RESULTS 21:39Z |

What is left, and whose it is:
- **GR00T N1.7** (Done 1-2): its published bundle hangs during start-up on every chip tried; the default recipe
  marks it optional so the rest works. Fixing the bundle is outside the team (yours to raise; DECISIONS 31).
- **ui2** (Lessons, the lesson player, Settings' Box and Data tabs) has not landed yet.
- Small findings already with the cards: a job cut short by an app restart has no error line in its log (app);
  sidebar links read their status dot first, e.g. "A run failed: open it in Runs Runs" (ui); a failure right
  after Retry is announced politely, not as an alert (ui); the build still ships the cut landing page's
  background videos (ui).

How to rerun (on the box): `uv run --project tests/e2e/v2 pytest tests/e2e/v2` against a running app
(`TACIT_URL`), `QA_STRICT=1` for the gate; the browser checks with
`TACIT_E2E_BASE=http://127.0.0.1:8710 npx playwright test -c e2e/v2/qa.config.ts` in `web/`.
