# DEVSTACK-676: `tt robotics serve`

Status on 2026-12-14 19:43 UTC: Round 1 done except a GR00T serve (676.1). Round 2 (in progress): serve's preflight PASS
(U3); the web UI's Serve dialog shows it next (U6).

## What was done

`tt robotics serve MODEL` runs `tt serve MODEL` with the same flags, so the checklist, the ready card and the
confirmation for unverified bundles are tt's own; it then prints the next steps (`spec`, `check`, `bench`).
`serve --stack FILE` brings up a shipped stack file (see DEVSTACK-674). On this box X-VLA was served this way on
chip 3 and answered. No GR00T version (N1.5, N1.6, N1.7) gets past loading on this box, so the GR00T case was not run.
In the web UI, serving from the Models page shows the confirmation and the command. A real serve of X-VLA from the
reference app's Models page streamed tt's checklist live and ended in the ready card (22:10 UTC, 33 s from stop to
ready; merged with core slice 7, `ccf9e4a`).

## Definition of done

| # | Point | Result | Evidence |
|---|---|---|---|
| 676.1 | Serving a GR00T bundle ends with a ready card and an answering endpoint | PASS with X-VLA: `tt-robotics serve changh95/xvla-base-p150 --device-id 3` from a fresh `bash -l` ran `tt serve` unchanged, tt's ready card in 19.8 s, endpoint answering, next steps printed (`evidence/policy/serve-xvla.log`, 18:57 UTC). GR00T: NOT RUN, N1.7 and N1.6 stall at load on this box (`evidence/policy/bundles-on-qb2.md`; the bundles' author, through the user) | `.orchestration/v3/evidence/policy/serve-xvla.log`, `.orchestration/v3/evidence/policy/bundles-on-qb2.md` |
| 676.2 | `serve --stack` brings up the shipped stack file | PASS (cold); qa on the release v2.1.0b1 from a fresh home: 3m 42s, exit 0 | `.orchestration/v3/evidence/core/cold-cycle.md`, `.orchestration/v3/evidence/qa/final/README.md` |
| 676.3 | An unverified bundle asks for confirmation; `--yes` skips it | PASS: tt's warning and `[y/N]` in a terminal, `n` serves nothing; refusal card and exit 2 without a terminal or with `--json`; `--yes` passed to tt unchanged (test) (`evidence/core/676-human.md`, lead `evidence/lead/core676-pass.txt`) | `.orchestration/v3/evidence/core/676-human.md`, `.orchestration/v3/evidence/lead/core676-pass.txt` |
| 676.4 | `--dry-run`, `--detach`, `--offline`, `--json` behave as on `tt serve` | PASS: `--dry-run` is tt's plan, `--offline`, `--json`, `--detach` as on `tt serve` (`evidence/core/676-human.md`, lead `evidence/lead/core676-pass.txt`) | `.orchestration/v3/evidence/core/676-human.md`, `.orchestration/v3/evidence/lead/core676-pass.txt` |
| 676.5 | Same tt-model invocation as `tt serve` for the same input | PASS: both give `tt-model --verbose serve changh95/GR00T-N1.6-3B-p150 --detach --device-id 3` on this box; `test_the_cli_hands_tt_serve_exactly_what_was_typed` (`evidence/core/676-human.md`, lead `evidence/lead/core676-pass.txt`) | `.orchestration/v3/evidence/core/676-human.md`, `.orchestration/v3/evidence/lead/core676-pass.txt` |
| 676.UI | Serve from the Models page: confirmation for unverified, the command, a live log, the ready state | PASS: confirmation for an unverified bundle and the command on main's API (`evidence/ui/675-ui-human.md`); a real serve from the reference app's Models page (:8711, the team's tt 97113de) on 22:10 UTC: Stop on X-VLA, then Serve from the catalog; the job log streamed tt's checklist live (container started 22:10:24, server started 22:10:44, endpoint answering 22:10:49) and the ready card said `It answers at http://127.0.0.1:20000` (no `/v1`); stop to ready 33 s, through tt, no refusal (`evidence/core/676ui-2210/`) | `.orchestration/v3/evidence/ui/675-ui-human.md`, `.orchestration/v3/evidence/core/676ui-2210/` |

## Round 2 (2026-12-14): the user flow, as a new user (v3 D37-D46)

`serve MODEL` now checks the chips and port before anything starts: a held chip is refused, naming its model and the
command that frees it; with nothing asked for, it picks the first free chip and port and says so; `--dry-run` and `POST
/serve` say the same (core round 2, main `15b5f50`). First steps' serve step shows both as real output (DEVSTACK-687).

| # | Done means | How | Status |
|---|---|---|---|
| U3 | `serve MODEL` onto a taken chip or port refuses before anything starts, naming the holder and the freeing command; with nothing requested it picks a free chip and port and says so; `--dry-run` and `POST /serve` say the same | human on chip 3 + tests | PASS: chip 3 (D42): serve onto the held chip and with no free chip refused, nothing started; then X-VLA stopped and served again through the preflight (chip 3, port 20000 picked, ready 22.3 s); `--dry-run --json` and POST `/serve` 409 `preflight` the same (`evidence/core/r2/chip3.txt`, `U3-U8-human.md`); lead's dry runs from a plain shell on main+core: both refusals with each holder's stop command, docker unchanged |
| U6 | The web UI's Serve dialog shows the preflight (the chip and port it will use, or the holder and the command that frees it) before Start; Models shows what to do when no chip is free | human, browser, light and dark | PENDING |

## Where

TT-Robotics `main`, local, not pushed:

- `617c7f1` Merge core slice 2: tt robotics serve and the command-job runner
  (`backend/tt_robotics/robotics/serving.py`, `backend/tt_robotics/jobs.py`, `backend/tt_robotics/cli/run.py`,
  `backend/tests/test_robotics_serve.py`).
- `1af337a` Merge core slice 4: stack files, serve/stop --stack, demo on a stack.
- `ea23c0b` Merge core slice 6: dry runs start nothing, stacks refuse instead of replace.
- `a729af3` Merge ui step 1: Models is the home page, on the real API (`web/src/components/robotics/ServeDialog.tsx`).
- `2edb86c` Merge qa slice 1 (`tests/e2e/v3/test_676_serve.py`).
- `ccf9e4a` Merge core slice 7: lock refusal first, the latest vision build, apps without a web build (it carries the
  676.UI pass, `.orchestration/v3/evidence/core/676ui-2210/`).

The release tag `v2.1.0b1` (`1e4a07f`: main 2e3d9d5 plus the built web UI) contains them; local, not pushed.

The `tt robotics` forwarder is on tt-cli `jashan/tt-robotics` (see DEVSTACK-675).

## Left, and whose

- Nothing for the team.
- Needs the user: push TT-Robotics `main` and the tag `v2.1.0b1`, then the tt-cli branch (see DEVSTACK-675).
- Needs the user: GR00T N1.5, N1.6 and N1.7 stall at load on this QuietBox 2; raise it with the bundles' author,
  Hyunggi Chang (`.orchestration/v3/evidence/policy/bundles-on-qb2.md`). The GR00T case of 676.1 can run once one
  loads.
