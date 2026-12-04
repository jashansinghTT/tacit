# v2 acceptance suite (API and CLI)

Executable checks for PLAN.md "Done means", against a running TT-Robotics app and the `tt` / `tt-robotics` commands.
The browser half is `web/e2e/v2/` (Playwright). Both read the v2 contract
(`.orchestration/v2/CONTRACT.md`); neither starts or stops models.

```bash
uv run --project tests/e2e/v2 pytest tests/e2e/v2                       # everything that can run now
uv run --project tests/e2e/v2 pytest tests/e2e/v2 -m offline            # the suite's own self-tests
QA_STRICT=1 uv run --project tests/e2e/v2 pytest tests/e2e/v2           # the merge-gate run: nothing may skip
QA_STRICT=1 QA_PRESET=realistic uv run --project tests/e2e/v2 pytest tests/e2e/v2/test_done4_robot.py   # Done 4 at full size
```

QA's own app instance (port 18714, its own home, the fault switch on for `process` only):

```bash
TT_ROBOTICS_HOME=~/.cache/tt-robotics-qa/home-18714 TT_ROBOTICS_SEED=0 TT_ROBOTICS_FAULT=process .venv/bin/tt-robotics serve --port 18714
TT_ROBOTICS_URL=http://127.0.0.1:18714 QA_TT_ROBOTICS_HOME=~/.cache/tt-robotics-qa/home-18714 QA_FAULT_URL=http://127.0.0.1:18714 \
  uv run --project tests/e2e/v2 pytest tests/e2e/v2
```

## How a check reports

| Situation | Default run | `QA_STRICT=1` |
|---|---|---|
| A contract route or CLI verb does not exist yet | skipped: `not landed: <what>` | fails |
| The app is not answering at `TT_ROBOTICS_URL` | skipped | fails |
| The model stack is not up (0 of 9 answering) | skipped (QA never starts models) | fails |
| Some models answer, others do not | fails | fails |
| A feature exists and is wrong | fails | fails |

## What each Done-means item is checked by

| Done | Test file | What it asserts |
|---|---|---|
| 1 | `test_done1_launch.py` | dry run plans 4 groups on chips 0-3 and changes nothing; a second `tt launch tacit` says "already running" with the URL in under 5 s and restarts nothing (container `StartedAt`, app pid); the owner's run (`hardware`) checks the cold start and that `tt launch stop tacit` stops only what it started |
| 2 | `test_done2_status.py` | `tt-robotics status --json`: 4 groups ready on chips 0-3, 9 members ready; `tt tacit status` rows; `tt model ps` never reads "starting" across two reads 15 s apart; every member's health URL answers; `/api/box` 9/9 |
| 3 | `test_done3_skill.py` (+ the `ingested` fixture) | `tt tacit skill ingest <video> --title --expert --consent --json`: JSON-only stdout, progress and "Next:" on stderr, a ready skill with ≥3 steps each with a why, an SOP, a verification score, HaMeR and gpt-oss in `models_used`, nothing off-chip but MediaPipe; expert and consent kept; `skill list/show` agree |
| 3 (DECISIONS 40) | `test_done3_written_without_llm.py` | with `QA_D40=1` it starts QA's own app instance (`QA_D40_PORT`, default 18716, a fresh home) with `TT_ROBOTICS_LLM_URL` at a closed port: a sample processed with `tt tacit skill process` is ready with `written_without: ["llm"]`, step 01's summary is the DECISIONS 40 note and its command is the re-run; restarted on the same home with the real LLM, nothing is rewritten at startup, and processing again clears the note and replaces the placeholder title. `QA_D40_UI=1` also runs `web/e2e/v2/d40.qa.ts` on step 01's panel in each state. It never starts or stops a model. |
| 4 | `test_done4_robot.py` | task check (Wilson intervals per split); the step's own argv run from the CLI records the same `job.cli` the panel shows, and so does the UI path (`run.path` + `run.params`); dataset (`realistic`: 1,000 episodes, LeRobot validated); train (20k steps x 3 seeds, metrics per seed, episode-level validation); eval test-id and test-ood with n=100, Wilson intervals recomputed, scripted baseline, paired diff and McNemar p, every failure has a reason; GR00T baseline with its real n or a failure card; export refused without consent (API 409 `consent_required` and CLI exit 1); LeRobot export validated and checked by sha256 against the download; MCAP read back with the `mcap` reader; deploy healthy with parity and latency, then a soak with 0 errors |
| 5 (API side) | `test_done4_robot.py`, `test_contract.py`, `test_done5_failure.py` | a job's log reaches the WebSocket live and `logs --follow` line for line; `log_tail` is the last 50 lines; cancel from the CLI reaches `cancelled` and keeps the log; every failed job carries a failure card and an error log line; on a fault instance (`QA_FAULT_URL`, an app started with `TT_ROBOTICS_FAULT=process`, DECISIONS 17) a job fails with a classified card whose evidence cites its log line, the CLI exits 1 printing the same cause (no traceback), and `logs` prints the error line. The UI side is `web/e2e/v2/`. |
| 6 | `tools/regress.sh` | every suite in both repos, with counts (see below) |
| contract | `test_contract.py` | health identity; `/api/pipeline` (setup + one `tt serve … --device-id N --port P` per group, chips and ports as CONTRACT 6); skill pipeline keys in order with `command == shlex.join(argv)`; jobs list filters and order; `/api/box` devices, host, `served_by`, `serve_command`; every forwarded verb exists; usage error exits 2; app down exits 1 and names `tt launch tacit`; `--json` stdout is only JSON |

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `TT_ROBOTICS_URL` | `http://127.0.0.1:8710` | the app under test (QA's own backend runs on 18714) |
| `QA_TT`, `QA_TT_ROBOTICS` | `tt`, `tt-robotics` on PATH | the commands; Done 3 and 4 use `tt tacit` when tt has it, else `tt-robotics` (strict needs `tt`) |
| `QA_TT_ROBOTICS_HOME` | the CLI's default | `TT_ROBOTICS_HOME` of the app under test: the CLI finds the app through `$TT_ROBOTICS_HOME/run/app.json` before `TT_ROBOTICS_URL` |
| `QA_FAULT_URL`, `QA_FAULT_KIND` | unset, `process` | a QA app started with `TT_ROBOTICS_FAULT=<kind>` for the failure-card checks |
| `QA_STRICT` | off | the merge-gate run: "not landed" and "stack not up" fail |
| `QA_PRESET` | `quick` | `realistic` = the Done-means sizes |
| `QA_EVAL_EPISODES`, `QA_GR00T_EPISODES`, `QA_SOAK` | 20 / 10 / 1m (realistic 100 / 50 / 30m) | eval sizes and soak length |
| `QA_VIDEO`, `QA_INGEST_TITLE` | `web/public/mock/samples/sort.mp4`, "Sort parts into trays" | the clip ingested for Done 3 and its title (the writer reads the title as the task goal) |
| `QA_SKILL_ID` | | reuse an ingested skill (iteration only) |
| `QA_HARDWARE_OWNER` | off | include the `hardware` tests: only the chip owner in `board.json` sets it |
| `QA_EVIDENCE` | `~/tt-robotics/.orchestration/v2/evidence/qa` | where runs are written |
| `QA_KEEP` | off | keep the skills the run made (tracked by id; otherwise deleted after a passing run) |
| `QA_D40`, `QA_D40_UI`, `QA_D40_PORT`, `QA_D40_SAMPLE` | off, off, 18716, `smp_vase` | the DECISIONS 40 check (starts and stops its own app instance) and its browser half |

Each run writes `$QA_EVIDENCE/runs/<UTC>-api/`: `results.json`, `summary.md` and a folder per test with the
command transcripts and JSON it saw. The suite's self-tests (`-m offline`) write nothing.

The final release's screenshots (DECISIONS 41: one per page per theme at 1440px, in `evidence/qa/pw/final/`) are
picked from the final pass's browser runs by `python -I tests/e2e/v2/tools/final_shots.py --release <sha> <pw run
dir>...`, which also writes `pw/final/README.md`.
