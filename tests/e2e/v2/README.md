# v2 acceptance suite (API and CLI)

Executable checks for PLAN.md "Done means", against a running Tacit app and the `tt` / `tacit` commands.
The browser half is `web/e2e/v2/` (Playwright). Both read the v2 contract
(`.orchestration/v2/CONTRACT.md`); neither starts or stops models.

```bash
uv run --project tests/e2e/v2 pytest tests/e2e/v2                       # everything that can run now
uv run --project tests/e2e/v2 pytest tests/e2e/v2 -m offline            # the suite's own self-tests
QA_STRICT=1 uv run --project tests/e2e/v2 pytest tests/e2e/v2           # the merge-gate run: nothing may skip
QA_STRICT=1 QA_PRESET=realistic uv run --project tests/e2e/v2 pytest tests/e2e/v2 -m "done(4)"   # Done 4 at full size
```

## How a check reports

| Situation | Default run | `QA_STRICT=1` |
|---|---|---|
| A contract route or CLI verb does not exist yet | skipped: `not landed: <what>` | fails |
| The app is not answering at `TACIT_URL` | skipped | fails |
| The model stack is not up (0 of 9 answering) | skipped (QA never starts models) | fails |
| Some models answer, others do not | fails | fails |
| A feature exists and is wrong | fails | fails |

## What each Done-means item is checked by

| Done | Test file | What it asserts |
|---|---|---|
| 1 | `test_done1_launch.py` | dry run plans 4 groups on chips 0-3 and changes nothing; a second `tt launch tacit` says "already running" with the URL in under 5 s and restarts nothing (container `StartedAt`, app pid); the owner's run (`hardware`) checks the cold start and that `tt launch stop tacit` stops only what it started |
| 2 | `test_done2_status.py` | `tacit status --json`: 4 groups ready on chips 0-3, 9 members ready; `tt tacit status` rows; `tt model ps` never reads "starting" across two reads 15 s apart; every member's health URL answers; `/api/box` 9/9 |
| 3 | `test_done3_skill.py` (+ the `ingested` fixture) | `tt tacit skill ingest <video> --title --expert --consent --json`: JSON-only stdout, progress and "Next:" on stderr, a ready skill with ≥3 steps each with a why, an SOP, a verification score, HaMeR and gpt-oss in `models_used`, nothing off-chip but MediaPipe; expert and consent kept; `skill list/show` agree |
| 4 | `test_done4_robot.py` | task check (Wilson intervals per split); the step's own argv run from the CLI records the same `job.cli` the panel shows, and so does the UI path (`run.path` + `run.params`); dataset (`realistic`: 1,000 episodes, LeRobot validated); train (20k steps x 3 seeds, metrics per seed, episode-level validation); eval test-id and test-ood with n=100, Wilson intervals recomputed, scripted baseline, paired diff and McNemar p, every failure has a reason; GR00T baseline with its real n or a failure card; export refused without consent (API 409 `consent_required` and CLI exit 1); LeRobot export validated and checked by sha256 against the download; MCAP read back with the `mcap` reader; deploy healthy with parity and latency, then a soak with 0 errors |
| 5 (API side) | `test_done4_robot.py`, `test_contract.py` | a job's log reaches the WebSocket live and `logs --follow` line for line; `log_tail` is the last 50 lines; cancel from the CLI reaches `cancelled` and keeps the log; every failed job carries a failure card and an error log line. The UI side is `web/e2e/v2/`. |
| 6 | `tools/regress.sh` | every suite in both repos, with counts (see below) |
| contract | `test_contract.py` | health identity; `/api/pipeline` (setup + one `tt serve … --device-id N --port P` per group, chips and ports as CONTRACT 6); skill pipeline keys in order with `command == shlex.join(argv)`; jobs list filters and order; `/api/box` devices, host, `served_by`, `serve_command`; every forwarded verb exists; usage error exits 2; app down exits 1 and names `tt launch tacit`; `--json` stdout is only JSON |

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `TACIT_URL` | `http://127.0.0.1:8710` | the app under test (QA's own backend runs on 18714) |
| `QA_TT`, `QA_TACIT` | `tt`, `tacit` on PATH | the commands; Done 3 and 4 use `tt tacit` when tt has it, else `tacit` (strict needs `tt`) |
| `QA_STRICT` | off | the merge-gate run: "not landed" and "stack not up" fail |
| `QA_PRESET` | `quick` | `realistic` = the Done-means sizes |
| `QA_EVAL_EPISODES`, `QA_GR00T_EPISODES`, `QA_SOAK` | 20 / 10 / 1m (realistic 100 / 50 / 30m) | eval sizes and soak length |
| `QA_VIDEO` | `web/public/mock/samples/sort.mp4` | the clip ingested for Done 3 |
| `QA_SKILL_ID` | | reuse an ingested skill (iteration only) |
| `QA_HARDWARE_OWNER` | off | include the `hardware` tests: only the chip owner in `board.json` sets it |
| `QA_EVIDENCE` | `~/tacit/.orchestration/v2/evidence/qa` | where runs are written |
| `QA_KEEP` | off | keep the `QA v2 …` skills the run made (otherwise deleted after a passing run) |

Each run writes `$QA_EVIDENCE/runs/<UTC>-api/`: `results.json`, `summary.md` and a folder per test with the
command transcripts and JSON it saw. The suite's self-tests (`-m offline`) write nothing.
