# QA summary: Tacit v2.0.0b1 (release 39835f2) against "Done means"

Final pass on release **v2.0.0b1 = 39835f2** (main fe2ea6d), run on the box through `tt` (`tt tacit exec --version`:
tacit 2.0.0b1 (39835f2)), on the real models, with a fresh app home so every record is this build's. Written
2026-12-01 00:46Z from `date -u`. Details and every earlier run: `RESULTS.md`. Design: `design-rubric.md`,
`reviews/final-39835f2.md`. Screenshots and video: `pw/final/`. Suites: `tests/e2e/v2/` (API and CLI) and
`web/e2e/v2/` (browser) on branch `v2/qa`.

| Done means | Status | Evidence |
|---|---|---|
| 1. `tt launch tacit` brings up 9 models on 4 chips and the app, prints the URL; a second run says "already running"; `tt launch stop tacit` stops only what it started | **Met except GR00T**: cold launch, rerun with nothing restarted, partial restart, no-clobber refusals, rollback and stop all pass on the box (cli's hardware steps, checked by QA); the dry run plans 4 groups on chips 0-3 on this release. GR00T N1.7's bundle does not come up on this box, so 8 of 9 models answer | `evidence/cli/hardware.md`; RESULTS (final) |
| 2. `tt tacit status` and `tt model ps` show every group healthy | **Met except GR00T**: vision (chip 0), speech (chip 1) and the LLM (chip 2) are ready in `tt tacit status`, `tt model ps`, each member's health URL and `/api/box`; GR00T (chip 3, optional) is absent. The 5 Done 2 checks fail on GR00T alone | `runs/20261130T235604Z-api/` |
| 3. A video becomes a skill from New skill and from `tt tacit skill ingest`, with the real models | **Met**: `tt tacit skill ingest` of the candle-jars clip with the expert's name and consent in **91 s** (6 steps, whys, a work instruction with checks, 3D check 0.95 verified, narration Whisper reads back); New skill's upload becomes a ready 6-step skill in the browser in 109 s. A skill processed while the LLM is unreachable says so on step 01 and is fixed by re-running it (DECISIONS 40) | `runs/20261130T235604Z-api/`, `runs/20261130T235808Z-api/` |
| 4. The robot pipeline from the CLI and the UI with the same commands, honest numbers | **Met at the realistic preset**: every step's command in the UI is the one the CLI runs. 1,000 demonstrations (846 kept), 3 seeds × 20,000 steps in 4.6 min on the CPU. In distribution **99/100 [94.6, 99.8]** vs the scripted expert's 100/100: robot-ready. Held out **52/100 [42.3, 61.5]** vs 99/100 (paired −47 points, p < 0.001): reported as it is. Consent gates every export; LeRobot v3 and ROS 2 MCAP exports verified; ONNX deploy matches training (4.8e-07) and a **5-minute soak ran 619 episodes with 0 errors, p99 0.57 ms**; redeploying works; Watch replays an evaluated episode and confirms it is the one counted | `runs/20261130T235604Z-api/`; `pw/final/watch.png` |
| 5. The UI: 7 routes in Vesper light and dark, axe-clean, no console errors, exact command on every step, copy over plain HTTP, live logs, failure cards | **Met**: **100 browser checks pass** on the real stack in both themes (0 fail); no WCAG 2.2 A/AA violation; every design-rubric item ✓; live failures are announced, loaded ones are plain content; Lessons, the lesson player, Skill → Lesson/Audit and Settings included | `pw/final-39835f2-real/`; `pw/final/` (18 pages × 2 themes, `walkthrough.webm`) |
| 6. Every suite green in both repos | **Met in Tacit** (v2/qa with main fe2ea6d merged): backend **224 passed**, sim **172**, web unit 67, web build, lint and typecheck, mock e2e **119**, QA's browser checks on the mock **104**, QA self-tests 11; tt-cli's counts are the cli card's | `regress/` (latest), RESULTS |

What is left, and whose:
- **GR00T N1.7** (Done 1-2): its published bundle hangs during start-up on this box; everything else works without it
  (it is optional by design). Fixing the bundle is outside the team: **yours to raise** (DECISIONS 31).
- **Held-out generalisation** (Done 4): the policy learned the two-move candle-jar task in distribution but not at
  held-out placements. The numbers are honest and reproducible run to run; more data or DAgger is the next lever.
- Small items for the lead to accept or route (none blocks): Settings → Box does not show tt-cli's version; the work
  instruction's headings are one size down; a fallback draft step title is cut mid-word and reads "1 steps"; with the
  LLM down the pipeline banner names only GR00T; the Deploy step reads "Not run" once a deployment is stopped.

How to rerun (on the box): the API suite with `uv run --project tests/e2e/v2 pytest tests/e2e/v2` against a running
app (`TACIT_URL`, `QA_PRESET=realistic` for the full sizes, `QA_STRICT=1` for the gate); the browser checks with
`TACIT_E2E_BASE=http://127.0.0.1:8710 npx playwright test -c e2e/v2/qa.config.ts` in `web/`; every suite with
`tests/e2e/v2/tools/regress.sh`.
