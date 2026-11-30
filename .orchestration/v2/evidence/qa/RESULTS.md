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
