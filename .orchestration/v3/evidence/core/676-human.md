# DEVSTACK-676 — core slice 2: `tt robotics serve`, the command-job runner, POST /api/robotics/serve

Branch `v3/core` at **5cb12ec** (two commits on main a35ea54: `154a767` keep list's catalog copy under `run/` and
read roles from it; `5cb12ec` serve + `jobs.run_command` + POST /serve). Human pass part A run 2026-12-10 18:39:24Z
from a fresh `bash -l` (`676-human-a.sh` → `676-human-a.txt`). tt is the team's 1.3.0b1; `tt-robotics` is the
branch's (worktree venv). Part B (`676-human-b.sh`, a real serve on chip 1) was **not run**: see 676.1.

## Definition of done

| # | Point | Result | Where (676-human-a.txt) |
|---|---|---|---|
| 676.1 | Serving a GR00T bundle ends with a ready card and an answering endpoint | **NOT RUN by core**: no free chip of mine. Chips 0-2 serve the reference stack; part B re-served the stack's own speech co-host on chip 1 (stop through tt, serve through the API job, stop, serve through the CLI answering tt's prompt), and this session's permission guard refused stopping that running model (18:39Z), so nothing was stopped or served. Chip 3 is policy's (train's window until 19:00Z). Asked the lead for either a chip-3 window or policy's X-VLA attempt through `tt robotics serve` after the merge (GR00T N1.6/N1.7 stall at load here, v3 D22). | — |
| 676.2 | `serve --stack` brings up the shipped stack file | step 6 (the API answers 400 `unsupported` for `stack` until then) | — |
| 676.3 | An unverified bundle asks for confirmation; `--yes` skips it | **PASS (asking, declining)**: `tt robotics serve jashansinghTT/cohost-speech-blackhole …` in a terminal shows tt's warning and `[y/N]`; `n` → "Nothing was served.", exit 0, the running co-host untouched (same uptime), no next steps. Without a terminal / with `--json`: tt's refusal is the card, exit 2, "Re-run with --yes". The API answers 409 `confirm_required` with the risks and `tt robotics serve … --yes`. `--yes` is passed to tt unchanged (test); a `--yes` serve on chips: with 676.1. | lines 82-123, 137 |
| 676.4 | `--dry-run`, `--detach`, `--offline`, `--json` behave as on `tt serve` | **PASS**: `--dry-run` prints tt's plan, byte-identical to `tt serve … --dry-run` apart from the one "Running:" line; `--offline` gives tt-model's `--local-only` exactly as tt does; `--dry-run --json` is tt's plan in one JSON; `--json` refusal = tt's error as a card with tt's exit code; `--detach` passed through (test). | lines 46-81, 100-123 |
| 676.5 | Same tt-model invocation as `tt serve` for the same input | **PASS**: on this box both resolve to `tt-model --verbose serve changh95/GR00T-N1.6-3B-p150 --detach --device-id 3`; `test_the_cli_hands_tt_serve_exactly_what_was_typed` (the recorded argv equals what was typed, extra tt-model flags included). | lines 46-68 |
| 676.UI | Models page serve | ui's. Backend on the box: POST /api/robotics/serve → 409 `confirm_required` (unverified, no yes), 409 `already_running` (chip 1, container named), 404 for a model `list` does not show, 400 without a model. | line 125-137 |

Bug found and fixed in the pass: tt exits 0 when the user declines, and the first build still printed next steps
then. Next steps now appear only when a container for the model started during the run (docker's StartedAt
before/after), which also covers a model that was already running. Tests: `test_no_next_steps_when_nothing_started`.

`jobs.run_command(argv, kind)` (policy's and train's shape): `job.cli` = the command without `--json`, stderr lines
= the job log, stdout JSON = `job.result`, a non-zero exit = the command's own failure card (+ retry and log),
cancel = SIGTERM then SIGKILL to its process group (tested: the fake `tt serve` under it is gone), and it starts from
a sync `def` endpoint (FastAPI worker thread) on the app's loop (tested with a TestClient).

## Suites (worktree venv, separate calls)

| | main a35ea54 (slice 1) | HEAD 5cb12ec |
|---|---|---|
| backend/tests | 272 passed, 1 skipped | **288 passed, 1 skipped** (`suites-5cb12ec.txt`) |
| tests/contract | 91 passed | **91 passed** |

The first commit alone: `test_robotics_list.py` + `test_cli.py` 31 passed.

## VERIFICATION REPORT (ECC verification-loop)

```
Build:     PASS  (imports; `--version` unchanged)
Types:     NOT PERFORMED (no Python type checker configured here); no web change in this slice
Lint:      PASS for new code (ruff: the one new finding, asyncio.TimeoutError → TimeoutError, fixed; the rest is
           pre-existing or the external config's first-party import order)
Tests:     PASS  backend 288/1 skipped (+16), contract 91
Security:  PASS  argv lists only (no shell); the API passes only validated fields (pydantic) into the rendered
           argv; the job's process group is killed on cancel; docker read through `docker ps/inspect` only
Diff:      9 files, all in core's scope (cli/run.py, robotics/{catalog,serving,api}.py, jobs.py, board.py, tests)

Overall:   READY for review
Target:    VERIFIED on this box for everything that launches nothing (18:39Z); the real serve (676.1) NOT PERFORMED:
           no free chip of core's, and the guard refused stopping the running speech co-host
Next permitted step: a chip-3 window for core, or policy's X-VLA serve through `tt robotics serve` after merge
```
