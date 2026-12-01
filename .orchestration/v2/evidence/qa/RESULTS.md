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

## 2026-11-30T18:30Z · main b8bd3d4 (app slices 1-3, TACIT_FAULT, ui slice 1) · v2/qa@3d8977a

| Suite | Result |
|---|---|
| regress 20261130T175612Z (main 89a3e98) | backend 97/1s, sim 37/2s, web static green, mock e2e 25/25 |
| regress 20261130T181656Z (main b8bd3d4) | backend **104 passed, 1 skipped**; sim **37/2s**; web typecheck/lint/build green; mock e2e **39 passed**; web unit (vitest, run by hand) **34 passed** (now in regress) |
| QA v2 UI checks on main's mock | 48 passed, 32 failed, 12 skipped: every failure is a page still on v1 (/, /new, /skills/:id, /lessons, /box) or ui2's Settings tabs; nothing new against the 513764d review |
| Step-panel primitives (`primitives.qa.ts` on `/_primitives`) | **10/10 passed**, light and dark: anatomy, 8 states, checklist, progress, log, failure card, preview + lock, copy secure and plain HTTP; axe clean |
| API acceptance vs QA app :18714 (slice 3, fault on `process`) | **21 passed**, 46 skipped, 4 failed: all four are Done 2 and all name the same gap, GR00T on chip 3 (tacit status `booting`, port 21030 resets, `tt model ps` "starting" with the port silent, `/api/box` 8/9). Known to cli/lead (DECISIONS 23). |
| Failure card on the fault instance | passes: `process` fails at "Decode the video" with a card (cause, detail, evidence, consequence, actions retry/log, `log_path` exists), error lines in the log |
| S2 Pro → Whisper round trip (lead's request) | 6 distinct S2 Pro calls, all intelligible: Whisper similarity 0.98-1.0, −12 to −23 dBFS, 3.2-3.7 words/s. Synthesis takes 9.7-25.9 s per sentence (2-6x real time), flagged slow. No sign of the "parked trace may be corrupted" warning affecting audio. |

App findings (small): the failure card's evidence cites a code location (`jobs.py:175`), not the log line (§10.9); the error log entry holds a whole multi-line traceback as one "line".

## 2026-11-30T18:52Z · real models, main 2f14349 (robot M1) · v2/qa@6affc8c · through `tt tacit` (TT_TOOL_BIN_TACIT=local tacit)

QA app :18714 (no fault) calling the live models read-only; runs `runs/20261130T183552Z-api`, `runs/20261130T184715Z-api`.

| Done | Check | Result |
|---|---|---|
| 3 | `tt tacit skill ingest sort.mp4 --title … --json` on the real models | **pass** (shape): ready, 6 steps with whys, SOP, VGGT verified 0.92, HaMeR/Gaze-LLE/RF-DETR/VGGT chip 0, S2 Pro chip 1, gpt-oss chip 2, MediaPipe CPU; "Next:" on stderr, JSON-only stdout |
| 3 | `--expert`, `--consent` | **not landed** (`No such option: --expert`; CONTRACT 4) |
| 3 | narration of the skill: Whisper round trip | **pass** |
| 3 | content on the real samples (vase, jars) | **weak**: `reviews/content-done3.md` (repeated identical whys, title ignored, detector vocabulary); the acceptance check now requires distinct steps and whys |
| 4 | task check: step argv run by the CLI == job.cli == panel command; UI path records the same command | **pass** |
| 4 | dataset quick: 200 episodes, 140 kept, generator 70% [63.3, 75.9], LeRobot v3 validated, 66.7 MB, 1.3 robot-h | **pass** (28 s) |
| 4 | train quick (bc-mlp, 1 seed): best sim-val 20/20 [83.9, 100] | **pass** (86 s) |
| 4 | eval test-id 20 eps vs scripted: 20/20 [83.9, 100], scripted 20/20, paired diff 0 [−16, 16], McNemar p 1.0 | **pass**: intervals recomputed (Wilson) and match |
| 4 | eval test-ood | **not landed** (M2: "no held-out variation yet") |
| 4 | GR00T baseline | **honest**: exit 7 "lands with M3" with the next step |
| 4 | export LeRobot v3: validated, 5/5 files match the download by sha256 | **pass** |
| 4 | export MCAP | **not landed** (exit 7, M2) |
| 4 | deploy (parity, soak) | **fail**: the policy server exits 1, `Module onnx is not installed!` (root `robot` extra has no onnx); the CLI also prints the job's Python traceback before its failure card |
| 5 | live log: WS typed lines == stored log; `logs --follow` prints every line in order | **pass**, flagged: the log goes to stderr (stdout empty) |
| 5 | cancel from the CLI: cancelling → cancelled, log kept | **pass** |
| 2 | (same run) | 3 fail as before: GR00T (chip 3) not answering. S2 Pro returned 503 once at 18:40 during cli's speech window. |

## 2026-11-30T19:03Z · `tt tacit run` on main 37c3ff6 · v2/qa@d2a4c98

`TT_TOOL_BIN_TACIT=<main's tacit> tt tacit run sk_ed8808bc --preset quick --json` (QA app :18714, CPU only):
exit 0 in 178 s. Task check train/val/test-id 20/20 [83.9, 100]; 200 demos, 140 kept (41 s); LeRobot v3
valid; train 5,000 steps × 1 seed, best sim-val 20/20 [83.9, 100] (103 s); eval test-id 50/50 [92.9, 100]
paired with scripted 50/50, McNemar p 1.0 (23 s); stderr rows in tt-cli style and a "Next:" line.
Transcript: `content/run-quick-jars.{json,stderr.txt}`. New check `test_run_drives_every_stage_with_one_command`.

Note: without the override, `tt tacit run` (env.sh's supplement pins Tacit fc51e7e) says "No such command
'run'": the pin lags main and needs bumping after merges.

## 2026-11-30T19:12Z · Done 4 (CPU only, during cli's hardware window) · v2/qa@647fa34

`test_done4_robot.py` on the real candle-jar skill (QA app :18714, `TT_TOOL_BIN_TACIT` until the pin moves to
bde4172): **10 passed**, 2 not landed (test-ood M2, MCAP M2), 2 failed:
- `tt tacit run <skill> --preset quick` drives every stage: **pass** (new check).
- deploy: still fails, `Module onnx is not installed!` (already routed to app/robot).
- consent: consent fields landed; with motion_data off a **scripted dataset** still exports (200). Nothing
  calls `people.require_consent` yet. A skill export is 501 (M2/M3). QA's reading: the gate is for a person's
  motion (skill, human demos), so the check now targets a skill export and reports not landed until those
  exist. Scope sent to the lead to confirm.

## 2026-11-30T19:21Z · consent rule (DECISIONS 30) · v2/qa@570063d

New checks `test_export_refuses_without_consent` and `test_consent_withdrawn_while_queued_stops_the_export`.

| App built from | Result |
|---|---|
| main 37c3ff6 (my branch) | both **not landed**: a scripted dataset exports without consent; "waiting on robot's next merge (144c439)" |
| v2/robot@97d656b (exported, QA_CONSENT_GATE=1) | **5 passed** (with the stages they need). Dataset export without motion consent → 409 `consent_required`; CLI exits 1 with a card naming it; a task check runs without consent; an export queued behind a training job fails with the consent cause after consent is withdrawn and exports nothing |

Not yet exercisable (recorded as notes, not gated because the export itself does not exist yet): policy export
(ONNX only, and `onnx` is not installed: 501), skill export (M3: 501), dataset with video (no cameras yet: 501).
Small: the consent-failed job's consequence reads "The job did not finish."; "Nothing was exported." would say
what stands. Evidence: `consent/`.

## Regression 20261130T194617Z · v2/qa@60d5cdb

| Suite | Result | Counts | Time | Log |
|---|---|---|---|---|
| backend | pass | 173 passed,1 skipped | 187 s | `regress/20261130T194617Z/backend.log` |
| sim | pass | 106 passed,6 skipped | 125 s | `regress/20261130T194617Z/sim.log` |
| e2e-v2-self | pass | 11 passed | 0 s | `regress/20261130T194617Z/e2e-v2-self.log` |
| web-typecheck | pass | exit 0 | 16 s | `regress/20261130T194617Z/web-typecheck.log` |
| web-lint | pass | exit 0 | 8 s | `regress/20261130T194617Z/web-lint.log` |
| web-unit | pass | 5 passed,35 passed | 2 s | `regress/20261130T194617Z/web-unit.log` |
| web-build | pass | exit 0 | 14 s | `regress/20261130T194617Z/web-build.log` |
| web-mock-e2e | **FAIL** | 1 failed,46 passed | 339 s | `regress/20261130T194617Z/web-mock-e2e.log` |
| web-v2-qa-mock | **FAIL** | 30 failed,12 skipped 62 passed | 295 s | `regress/20261130T194617Z/web-v2-qa-mock.log` |

## 2026-11-30T20:00Z · regression on main 7ca3d76 · v2/qa@60d5cdb · and ui@97cb67f review

`regress/20261130T194617Z/`:

| Suite | Result |
|---|---|
| backend | **173 passed**, 1 skipped |
| sim | **106 passed**, 6 skipped |
| QA self-tests | 11 passed |
| web typecheck / lint / build | pass |
| web unit (vitest) | **35 passed** (5 files) |
| web mock e2e | 46 passed, 1 failed: `primitives.spec.ts` hit "Failed to fetch dynamically imported module …/Primitives.tsx" on a cold Vite dev server; 33/33 on a rerun (×3). A mock-server flake, not the product; QA's suite hits the same one occasionally |
| QA v2 UI checks on main's mock | 62 passed, 30 failed, 12 skipped: the failures are pages not on main yet (Skills, Skill → Pipeline, Runs are on v2/ui) and ui2's |

ui@97cb67f review: `reviews/ui-97cb67f.md` (rebuilt pages pass light and dark; 1 small finding).

## 2026-11-30T20:35Z · real models (all-clear 20:06Z), main 6930f5c · v2/qa@1af016e

`runs/20261130T202353Z-api/` (+ reruns after test fixes), app on :18714 calling the live models read-only,
through `tt tacit` (TT_TOOL_BIN_TACIT = main's tacit).

| Done | Result |
|---|---|
| 1 | hardware steps on record: H6, H10, H12-H17 **pass** (cli's `evidence/cli/hardware.md`, bde4172; new check `test_hardware_plan_on_record`); dry run while running says "already running", changes nothing. QA's own second-launch check skips: status is degraded (GR00T) |
| 2 | H3, H7, H8 **pass** on record. Live: vision, speech, llm ready; **GR00T absent** (bundle hangs, DECISIONS 31), so `tacit status` (degraded), `tt tacit status`, `tt model ps`, member health and `/api/box` (8/9) fail on GR00T alone, as DECISIONS 22 requires |
| 3 | **pass**: candle jars ingested through `tt tacit skill ingest --title --expert --consent` on the chips; expert and consent kept; distinct steps and whys; SOP with checks; verification; narration Whisper round trip; S2 Pro 3/3. Content re-review: `reviews/content-done3.md` |
| 4 | on the new real skill (rerun 20:42Z): **11 passed**: task check, CLI == UI command, dataset, train, eval with intervals, LeRobot export, deploy (ONNX parity 2.4e-7, p50 0.3 ms) then soak (60 s, 92 episodes, 0 errors, p99 1.8 ms), `tt tacit run`, live log, cancel. **Fails**: redeploying the same run calls its own port taken (reproduced twice). Not landed: test-ood, MCAP, consent gate |
| 5 (API) | jobs, logs, cancel pass; one failed job (an export my app restart interrupted) has a card but no error line in its log |

## 2026-11-30T21:16Z · H9: the UI on the real stack · v2/ui@05c4bcd built, served by QA's app (main 6930f5c) on the real models

`pw/real-ui-full-real/` (+ `real-ui-fault-real/`, `real-ui-ns-real/`, `real-ui-full2-real/` for the reruns after QA test fixes).
**78 passed** in the full run, light and dark; after QA's test fixes the remaining failures are only:
New skill's title not kept (app finding), and ui2's Lessons route and Settings tabs (not built yet).

| What | Real-stack result |
|---|---|
| 7 routes: landmarks, header h1, axe, no overflow at 1440/1024/390, no console errors, no foreign requests | pass for /, /new, /skills/:id, /runs, /box (Lessons: ui2) |
| Every step panel's command == `GET /api/skills/{id}/pipeline` command (a step with no input shows none) | pass |
| Run a step from its panel: live log rows appear while running; `job.cli` == the command shown | pass |
| Copy on localhost and over plain HTTP (no Clipboard API) | pass |
| New skill: preview follows the form (`tt tacit skill ingest jars.mp4 --title 'Check candle jars' --expert 'Dana Ruiz' --consent`); upload → ready skill on the chips in 46 s, 6 steps, whys, SOP, verified; expert and consent stored | pass, except the title is stored as "Check Candle Jars" (the CLI keeps it as typed) |
| Failure card on a real failure (fault instance): cause, evidence, consequence, Retry; plain content on load | pass; a failure right after Retry is announced only by the panel's polite status, not `role=alert` |
| Runs, Box, Skills pages; keyboard walk; design checks R-* | pass |
| Built UI: no `mockFetch`, no fonts.googleapis | pass; still ships `bg/*.mp4` from the cut landing page |

## 2026-11-30T21:31Z · main 548828f (robot M2, app, ui slice 3) on the real models · v2/qa@17ae6e0

`runs/20261130T212020Z-api/`: **65 passed**, 7 failed, 5 skipped. App on :18714 from main, through `tt tacit`.

| Done | Result |
|---|---|
| 3 | **pass**: real jars sample ingested through `tt tacit`; content checks, narration, S2 Pro 3/3. Content on the samples: `reviews/content-done3.md` (jars step 1 is no longer "Insert Jar into Jar") |
| 4 | **pass** on robot's merged code: task check, CLI == UI command, dataset (200 → 170 kept, generator 85%), train, eval test-id 19/20 [76.4, 99.1] vs scripted 20/20 (not robot-ready on the lower bound, honestly), **test-ood 7/20 [18.1, 56.7] vs scripted 20/20, paired −65 pts, McNemar p 0.0002** (13 pick timeouts), LeRobot export by sha256, **MCAP read back** (/joint_states, /tf, commands: 726 each), deploy + soak (40 eps, 0 errors, p99 13 ms), **redeploy now clean**, `tt tacit run` (test-id 49/50 [89.5, 99.6]), live log, cancel. GR00T eval exits 7 with its next step (check fixed for the card's arrow) |
| consent (DECISIONS 30) | **pass** on robot's merged gate: dataset export 409 `consent_required`, CLI exit 1 with a card, task check allowed, queued export fails on withdrawn consent and exports nothing. Policy/skill/video exports: not exportable yet (501), so not gated |
| 2 | fails on GR00T alone (absent): tacit status, tt tacit status, tt model ps, member health, /api/box 8/9 |
| 5 (API) | jobs/logs/cancel pass. A job interrupted by an app restart (checked again on this main) gets the "app stopped" card but no error line in its log |

## Regression 20261130T213144Z · v2/qa@17ae6e0

| Suite | Result | Counts | Time | Log |
|---|---|---|---|---|
| backend | pass | 203 passed,1 skipped | 111 s | `regress/20261130T213144Z/backend.log` |
| sim | pass | 139 passed,4 skipped | 68 s | `regress/20261130T213144Z/sim.log` |
| e2e-v2-self | pass | 11 passed | 1 s | `regress/20261130T213144Z/e2e-v2-self.log` |
| web-typecheck | pass | exit 0 | 4 s | `regress/20261130T213144Z/web-typecheck.log` |
| web-lint | pass | exit 0 | 3 s | `regress/20261130T213144Z/web-lint.log` |
| web-unit | pass | 7 passed,40 passed | 0 s | `regress/20261130T213144Z/web-unit.log` |
| web-build | pass | exit 0 | 5 s | `regress/20261130T213144Z/web-build.log` |
| web-mock-e2e | pass | 80 passed | 198 s | `regress/20261130T213144Z/web-mock-e2e.log` |
| web-v2-qa-mock | **FAIL** | 4 failed,14 skipped 88 passed | 112 s | `regress/20261130T213144Z/web-v2-qa-mock.log` |

## 2026-11-30T21:39Z · regression on main 548828f · v2/qa@17ae6e0

`regress/20261130T213144Z/`: backend **203 passed**, 1 skipped · sim **139 passed**, 4 skipped · QA self-tests 11 ·
web typecheck/lint/build pass · web unit **40 passed** · web mock e2e **80 passed** · QA v2 UI checks on the
mock **88 passed**, 4 failed (ui2's Lessons route and Settings tabs only), 14 skipped. Design review of ui slice
3: `reviews/ui-main-548828f.md`.

## 2026-11-30T21:43Z · H9 on main 548828f: main's UI on the real stack · v2/qa@17ae6e0

`pw/real-ui-main548-real/` (main's built UI served by QA's app on the real models, light and dark):
**83 passed**, 4 failed (ui2's Lessons route and Settings tabs only), 19 skipped (mock-only and opt-in checks).
New skill upload → ready skill on the chips in 52 s with the title kept as typed (fixed since 05c4bcd); live log
in a step panel with `job.cli` == the panel's command; every step command == the API's; copy on plain HTTP.
Still open (ui): the sidebar links carry their dot's label first ("A run failed: open it in Runs Runs",
"GR00T off (optional) Box"); a failure right after Retry is announced politely, not as an alert (last checked
on 05c4bcd).

## 2026-11-30T22:35Z · Done 4 at the realistic preset · app from main 548828f (QA's worktree), through tt with TT_TOOL_BIN_TACIT, not niced

`runs/20261130T214401Z-api/` (21:44-22:34Z): **15 passed**, 1 interrupted by QA (the one-command `run` check at the
realistic preset repeats every stage; it is covered at the quick preset).

| Stage | Result |
|---|---|
| dataset (`realistic`) | 1,000 episodes, 880 kept, generator success 88% [85.8, 89.9], 3.05 robot-hours, 115 MB, LeRobot v3 validated (42 s) |
| train | bc-mlp-noisy, 3 seeds × 20,000 steps; best seed 0 at step 5,000, simulated validation 50/50 [92.9, 100] (351 s) |
| eval test-id, 100 episodes | **100/100 [96.3, 100]** vs scripted 100/100 [96.3, 100]; paired 0 pts [−3.7, 3.7], McNemar p 1.0; robot-ready (lower bound ≥ 80%) |
| eval test-ood, 100 episodes | **95/100 [88.8, 97.8]** vs scripted 98/100 [93.0, 99.4]; paired −3 pts [−9.4, 2.8], McNemar p 0.45; failures: 5 pick timeouts |
| consent, exports, deploy | consent gate and queued re-check pass; LeRobot export sha256-checked; MCAP read back; deploy parity; **30-min soak: 3,287 episodes, 0 errors, p99 3.9 ms**; redeploy clean |

Next: the same on release 8174a34 through tt's own pin, niced (lead, 21:55Z).

## 2026-11-30T23:22Z · Release 8174a34 through tt's own pin, realistic preset (superseded by 3bdf2bc) · v2/qa@e7f8eb0

`runs/20261130T223542Z-api/` (22:35-23:03Z; app served by the installed release on :18714, niced; CLI through
tt's pin, no override): **63 passed, 8 failed, 2 skipped**.

| Stage | Result |
|---|---|
| Done 3 | all pass on the real models (ingest in 56 s; S2 Pro → Whisper round trips) |
| dataset | 1,000 episodes, 846 kept, generator 84.6% [82.2, 86.7], 4.86 robot-hours, LeRobot v3 validated |
| train | bc-mlp-noisy, 3 seeds × 20,000 steps in 637 s; best seed 0 at step 10,000, simulated validation 50/50 [92.9, 100] |
| eval test-id, 100 episodes | **99/100 [94.6, 99.8]** vs scripted 100/100 [96.3, 100]; paired −1 pt [−5.4, 2.8], McNemar p 1.0; robot-ready |
| eval test-ood, 100 episodes | **52/100 [42.3, 61.5]** vs scripted 99/100 [94.6, 99.8]; paired −47 pts [−56.7, −36.5], McNemar p < 0.001; 36 place timeouts, 12 pick timeouts. Not comparable with 548828f's 95/100: that skill's program was one move (jar → jar, task ba010ff431c9, median episode 364 frames); this ingest gave two moves (jar → bottle, jar → jar, task f5a9be3ddaec, median 601 frames). The two-move policy holds in distribution but not on held-out placements, and the numbers say so |
| consent | gate pass: dataset and policy exports 409 `consent_required` with the fix and `tt tacit skill consent`; withdrawn while queued fails the job with a card. Skill and video exports are 501 (M3 / no cameras), as declared |
| exports | LeRobot v3 sha256 by path (313 s); MCAP read back (701 joint states per episode) |
| deploy | parity 4.8e-07 over 8 samples on onnxruntime; **soak cut short at 23:03Z**: tt reinstalled tacit for the new pin (3bdf2bc) mid-call and the CLI lost its CA file (`ssl.create_default_context` FileNotFoundError). Environmental; the redeploy failure right after it is a consequence (the first server was still on 21031) |

Failures: Done 2 ×5 (GR00T absent, optional; the user's item), the failure-card check (one job cut short at 21:31Z
under an older build, no error line in its log: app's open finding), deploy soak and redeploy (above).

## 2026-11-30T23:33Z · Release v2.0.0b1 = 3bdf2bc through tt, realistic preset, final walkthrough (lead 23:04Z) · v2/qa@d4ee681

API: `runs/20261130T231035Z-api/` (23:10-23:33Z; app = the installed release `tacit 2.0.0b1` on :18714, niced, own
home; CLI through tt's pin, no override): **64 passed, 7 failed, 2 skipped** (owner-only launch checks), the one-command
`run` and the fault instance's module deselected (covered at the quick preset and in earlier runs).

| Stage | Result |
|---|---|
| Contract | health, pipelines, jobs, 404s, every forwarded verb, usage exit 2, app-down hint, `--json` pass; failure cards on every failed job pass except the job cut short at 21:31Z under an older build (no error line in its log; app's open finding, recheck on 3bdf2bc pending) |
| Done 1 | dry run plans four groups on four chips; cli's hardware record (H-steps) checked |
| Done 2 | fails on GR00T alone (chip 3 absent, optional; the user's item, DECISIONS 31/37): vision, speech, llm ready in `tacit status`, `tt tacit status`, `tt model ps`, member health and `/api/box` (8/9) |
| Done 3 | **all pass** on the real models: ingest from `tt tacit skill ingest` with expert and consent, steps and whys, inspection SOP with checks, list/show, Next:, narration that Whisper reads back, S2 Pro → Whisper round trips |
| dataset | 1,000 episodes, 846 kept, generator 84.6% [82.2, 86.7], 4.86 robot-hours, LeRobot v3 validated (54 s) |
| train | bc-mlp-noisy, 3 seeds × 20,000 steps in 358 s; best seed 0 at step 10,000, simulated validation 50/50 [92.9, 100] |
| eval test-id, 100 episodes | **99/100 [94.6, 99.8]** vs scripted 100/100 [96.3, 100]; paired −1 pt [−5.4, 2.8], McNemar p 1.0; robot-ready |
| eval test-ood, 100 episodes | **52/100 [42.3, 61.5]** vs scripted 99/100 [94.6, 99.8]; paired −47 pts [−56.7, −36.5], McNemar p < 0.001; 36 place and 12 pick timeouts |
| reproducibility | dataset, best checkpoint (val loss 0.035221), test-id and test-ood are identical to the 8174a34 run: same task f5a9be3ddaec, same seeds |
| GR00T baseline | answered honestly (not served; exit 7 with the next step) |
| consent (DECISIONS 30) | dataset and policy exports 409 `consent_required` with the fix and `tt tacit skill consent`; consent withdrawn while an export is queued fails it with a card |
| exports | LeRobot v3 sha256 by path; MCAP read back |
| deploy + soak | parity 4.8e-07 over 8 samples on onnxruntime; **5-min soak: 616 episodes, 610/616 [97.9, 99.6], 334,078 queries, 0 errors, 0 timeouts, p99 0.60 ms** (2 late, max 1.06 s) |
| redeploy | **fails** (robot): `tt tacit deploy tr_9364d3de` twice: the second prints "Stopping the deployment of tr_9364d3de first", then "port 21031 is in use by something Tacit did not start". Passed on main 548828f, so the race is back or timing-dependent (this app is niced under load). The port was free again when checked after the run |
| live logs, cancel | job log on the WebSocket and in `tt tacit logs --follow`; cancel from the CLI keeps the log; every shown command runs |

Browser: H9 on this release (`pw/release-3bdf2bc-real/`, 23:05-23:08Z): 90 passed, 3 failed, all three QA test issues
(fixed in v2/qa, passing on rerun); Lessons, the player, Settings included. ui2's Skill → Lesson, Skill → Audit and
Settings: `skilltabs.qa.ts` 6/6 on the release (and on the mock); design review `reviews/ui2-3bdf2bc.md` (passes,
4 small deviations). v1 flow F2 (`flows.spec.ts`) passes on the release. Still to do after the history rewrite:
the final H9 into evidence, the walkthrough video on the real app, the interrupted-job recheck.

## 2026-12-01T00:20Z · FINAL release v2.0.0b1 = 39835f2 (main fe2ea6d) through tt, realistic preset · v2/qa@9f9e56e

QA's app = the installed release (`tt tacit exec --version`: tacit 2.0.0b1 (39835f2)) on :18714 with a **fresh home**
(`~/.cache/tacit-qa/home-final`, only the downloaded samples copied), so every record below comes from this build;
CLI through tt's pin (the lead did not touch it during the run).

API: `runs/20261130T235604Z-api/` (23:56-00:19Z): **65 passed, 5 failed, 3 skipped**; the 5 failures are Done 2 on
GR00T alone (chip 3 absent, optional: the user's item). Skipped: the two launch checks only the chip owner runs, and
the failure-card sweep (a fresh home has no failed job yet: run on the fault instance below).

| Stage | Result |
|---|---|
| Done 3 | **all pass** on the real models: `tt tacit skill ingest` of the jars sample with `--expert --consent` in 91 s (decode 1 s, steps/why/SOP 25 s on gpt-oss-20b, 3D check 0.95 verified, narration 44 s for the first 3 of 7 lines); 6 steps, SOP with checks, expert Dana Ruiz and consent kept, models_used on chips 0-2; S2 Pro → Whisper round trips |
| dataset | 1,000 episodes, 846 kept, generator 84.6% [82.2, 86.7], 4.86 robot-hours, LeRobot v3 validated (64 s) |
| train | bc-mlp-noisy, 3 seeds × 20,000 steps in 277 s; best seed 0 at step 10,000, simulated validation 50/50 [92.9, 100] |
| eval test-id, 100 episodes | **99/100 [94.6, 99.8]** vs scripted 100/100 [96.3, 100]; paired −1 pt [−5.4, 2.8], McNemar p 1.0; robot-ready |
| eval test-ood, 100 episodes | **52/100 [42.3, 61.5]** vs scripted 99/100 [94.6, 99.8]; paired −47 pts [−56.7, −36.5], McNemar p < 0.001; 36 place and 12 pick timeouts (the two-move task f5a9be3ddaec) |
| reproducibility | dataset, best checkpoint (val loss 0.035221) and both evals identical to the 8174a34 and 3bdf2bc runs |
| consent (DECISIONS 30) | dataset and policy exports 409 `consent_required` with the fix and `tt tacit skill consent`; consent withdrawn while an export is queued fails it with a card |
| exports | LeRobot v3 sha256 by path; MCAP read back |
| deploy + soak | parity 4.8e-07 over 8 samples, ready in 1.2 s, p99 0.85 ms; **5-min soak: 619 episodes, 613/619 [97.9, 99.6], 335,752 queries, 0 errors, 0 timeouts, 0 lost, p99 0.57 ms** |
| **redeploy twice** | **passes** (robot's fix): the second `tt tacit deploy tr_e2b2a544` stops the first, then starts on 21031 and checks parity |
| live logs, cancel | job log live on the WebSocket and in `tt tacit logs --follow`; cancel keeps the log; every shown command runs |

Also on 39835f2:

- **DECISIONS 40** (`runs/20261130T235808Z-api/`, 179 s; QA's own instance on :18716 with `TACIT_LLM_URL` at a closed
  port, no model touched): **passes**. `sk_bbe16840` (vase sample) processed by `tt tacit skill process` ends ready
  as "Recorded skill" with `written_without: ["llm"]`; step 01's summary is the DECISIONS 40 note and its command
  `tt tacit skill process sk_bbe16840`; the panel shows the note and Re-run (light and dark). Restarted on the same
  home with the real LLM: nothing rewritten at startup; processed again: "Insert stems into vase", `written_without:
  []`, "1 steps · 3D check verified". Small (app): the draft step title is cut mid-word ("Push the item held in the
  right hand into the va (5×)"); "1 steps" is not singular. Small (ui): with the LLM down the pipeline banner reads
  "7/9 models · GR00T off (optional)" and does not name the LLM.
- **Done 5 failure cards** on a fault instance (:18715, `TACIT_FAULT=process`, own home): `test_done5_failure.py`
  3/3 (classified card, the CLI prints the card and no traceback, `logs` shows the error line), and the failed-job
  sweep passes (`runs/20261201T000254Z-api/`, `runs/20261201T001944Z-api/`).
- **Interrupted job** (app's fix): a training job cut short by restarting QA's app ends its log with "Interrupted: the
  app stopped while this job ran; run its command again", and its card cites that line (`final/interrupted-job-log.txt`,
  through `tt tacit logs`). Jobs interrupted under older builds were not backfilled (seen on the old home).

## 2026-12-01T00:31Z · FINAL browser pass (H9) on release 39835f2, real stack · v2/qa@16c9894

`pw/final-39835f2-real/` (00:19-00:23Z, QA's app on the release, `QA_SKILL_ID=sk_cab1bf39`, fault instance for the live
failure): **100 passed, 0 failed, 20 skipped** (light and dark). Skipped by design: mock-only primitives (10), the
opt-in walkthrough and DECISIONS 40 specs (4), New skill's real upload run once (light), LAN copy without a LAN URL
(2), the live failure once (dark), the loaded failure card (no failed step on a fresh home: run on the fault
instance, `pw/final-39835f2-fault-real/`, 2/2).

- Every page: Skills, New skill (real upload → ready skill on the chips, flags kept, `job.cli` ==
  `tt tacit skill process <id>`), Skill → Pipeline (every step's command == the API's, live log in the panel,
  copy over plain HTTP, robot results with intervals and the verdict), Skill → Lesson, Skill → Audit (exact
  `tt tacit audit run` command), Lessons, Progress, the lesson player, Runs and its log, Box, Settings' four tabs.
- ui2's polish asserted: sample credits, `/notices.txt` served and linked, the version's case, one Settings height,
  SOP lines ≤ 70ch. Fixed since 3bdf2bc as well: sidebar link names, the live failure is an alert.
- **Watch** (`watch.qa.ts`): seed 4000001 (held-out, the policy's failed episode) replays, fails the same way and the
  backend says "The replay matches the evaluated trial: this is the episode that was counted."
- axe: no WCAG 2.2 A/AA violation anywhere (best practice only: heading order on 5 pages, one empty table header).
- Design rubric: every item ✓ (`design-rubric.md`, `reviews/final-39835f2.md`); two small deviations left for the
  lead: no tt-cli version in Settings → Box; SOP headings one size down.

Final evidence (DECISIONS 41): `pw/final/`: 18 pages × 2 themes at 1440px (`pw/final/README.md` says what each
shows) and `pw/final/walkthrough.webm` (104 s, 2.2 MB VP9: Skills → Box → a skill's pipeline with its commands,
training and evaluation → Lesson → Audit → the trainee's player → Lessons → Runs → New skill → Settings → theme).

## Regression 20261201T002923Z · v2/qa@16c9894

| Suite | Result | Counts | Time | Log |
|---|---|---|---|---|
| backend | **FAIL** | exit 2 | 0 s | `regress/20261201T002923Z/backend.log` |
| sim | pass | 172 passed,6 skipped | 72 s | `regress/20261201T002923Z/sim.log` |
| e2e-v2-self | pass | 11 passed | 0 s | `regress/20261201T002923Z/e2e-v2-self.log` |
| web-typecheck | pass | exit 0 | 4 s | `regress/20261201T002923Z/web-typecheck.log` |
| web-lint | pass | exit 0 | 2 s | `regress/20261201T002923Z/web-lint.log` |
| web-unit | pass | 10 passed,57 passed | 1 s | `regress/20261201T002923Z/web-unit.log` |
| web-build | pass | exit 0 | 4 s | `regress/20261201T002923Z/web-build.log` |
| web-mock-e2e | pass | 119 passed | 202 s | `regress/20261201T002923Z/web-mock-e2e.log` |
| web-v2-qa-mock | pass | 16 skipped,104 passed | 92 s | `regress/20261201T002923Z/web-v2-qa-mock.log` |

The backend row did not start: `uv run --frozen` found no root `uv.lock` (main tracks none; the untracked one that
earlier runs used had been moved out of the worktree for the history rewrite). Fixed in regress.sh at v2/qa 3cece74;
the full rerun follows.

## Regression 20261201T003552Z · v2/qa@3cece74

| Suite | Result | Counts | Time | Log |
|---|---|---|---|---|
| backend | pass | 224 passed,2 skipped | 120 s | `regress/20261201T003552Z/backend.log` |
| sim | pass | 172 passed,6 skipped | 84 s | `regress/20261201T003552Z/sim.log` |
| e2e-v2-self | pass | 11 passed | 1 s | `regress/20261201T003552Z/e2e-v2-self.log` |
| web-typecheck | pass | exit 0 | 7 s | `regress/20261201T003552Z/web-typecheck.log` |
| web-lint | pass | exit 0 | 4 s | `regress/20261201T003552Z/web-lint.log` |
| web-unit | pass | 10 passed,57 passed | 1 s | `regress/20261201T003552Z/web-unit.log` |
| web-build | pass | exit 0 | 8 s | `regress/20261201T003552Z/web-build.log` |
| web-mock-e2e | pass | 119 passed | 247 s | `regress/20261201T003552Z/web-mock-e2e.log` |
| web-v2-qa-mock | pass | 16 skipped,104 passed | 128 s | `regress/20261201T003552Z/web-v2-qa-mock.log` |

## 2026-12-01T00:46Z · v1 browser flows (`web/e2e/flows.spec.ts`) on release 39835f2 · v2/qa@32686ed

Against QA's app on the release (`--project=smoke`, output in `~/.cache/tacit-qa/flows-39835f2`, 9.2 min): **F2 pass**
(sample → ready skill with steps, verification and SOP), **F5 pass** (task, dataset, train and eval from the skill
page with intervals). **F3 and F4 cannot run from QA**: they need the capture and practice media that
`scripts/e2e/ui.sh` prepares in `~/tacit/data/e2e/` (answer.txt, the .y4m cameras, the spoken .wav), and that script is
off-limits to this card; without them F3 stops at the missing answer.txt and F4's practice camera reports "error".
**F7** waited for the cut 3D chip map; ported to the v2 Box page (32686ed), it now fails only on GR00T, the Done 2 user
item. The v2 checks cover the same ground on this release (New skill upload, the pipeline, Lessons and the player,
Box). The regression table above (20261201T003552Z, all green) ran at 3cece74; 32686ed changes only F7 (eslint and
typecheck clean).
