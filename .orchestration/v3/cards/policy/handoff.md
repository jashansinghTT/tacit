# Handoff: policy slice 1 (DEVSTACK-681, 682, 683, 684)

Branch v3/policy, head aadde51 (main 640f288 merged in; 21 commits not on main). Worktree ~/tacit-wt/v3-policy, own .venv.

## What is in it

- The policy-server contract: `backend/tt_robotics/robotics/policy/contract.py` (pydantic models; the single source),
  `schemas/policy-server/*.schema.json` (generated; drift test), `docs/POLICY-SERVER.md` (endpoints, --json shapes,
  the control-rate formula, how to check a server, the X-VLA adapter, the reference server).
- `tests/fixtures/policy/<bundle>/` for GR00T N1.5, N1.6, N1.7 (derived from their code: none starts here) and
  xvla-base (recorded on chip 3), each with `source.json`.
- Library `robotics/policy/`: `client.py` (connect, target, HTTP and recorded transports, --record), `adapter.py`
  (X-VLA, "reduced", the one documented exception), `spec.py`, `check.py`, `bench.py`, `load.py`, `api.py` (router
  found by core's `robotics.api.routers()`: GET spec, POST check/bench as jobs through `jobs.run_command`).
- CLI `cli/policy.py`: `spec [MODEL] [--recorded DIR] [--json]`, `check [MODEL] [--observation FILE] [--print]
  [--record DIR] [--recorded DIR] [--json]`, `bench [MODEL] [-n N] [--rate] [--warmup] [--execute] [--control-hz]
  [--observation] [--load [--load-cpu] [--load-seconds]] [--json]`; panel Integrate (registered by core's MODULES).
- The CPU reference server (`sim/tt_robotics_sim/serve.py`) on the contract (/health status+device cpu, structured
  /info, /demo with the training framework's output, /reset, contract /predict, timing_ms.device labelled CPU; the
  older {"obs"} body still works).

## How to check it (merge gate)

```bash
cd ~/tacit-wt/v3-policy
.venv/bin/python -m pytest backend/tests          # 359 passed, 1 skipped (19:30-19:38 UTC)
.venv/bin/python -m pytest tests/contract         # 91 passed
(cd sim && ../.venv/bin/python -m pytest tests)   # 174 passed, 6 skipped
.venv/bin/tt-robotics check --recorded tests/fixtures/policy/GR00T-N1.7-3B-p150
.venv/bin/tt-robotics status                             # xvla-base-p150, policy, chip 3, ready
.venv/bin/tt-robotics spec changh95/xvla-base-p150       # X-VLA on chip 3 (:21030), left serving
.venv/bin/tt-robotics check --print                      # the one running policy; paste the curl
.venv/bin/tt-robotics bench http://127.0.0.1:21030 -n 50
```

## Evidence (`.orchestration/v3/evidence/policy/`)

681-human.md, 682-human.md, 683-human.md, 684-human.md, 676-1-serve-xvla.md, bundles-on-qb2.md (N1.7, N1.6 stall at
load; X-VLA serves), human-pass-raw.txt, bench-xvla-*.json, xvla-contract.patch + .md + xvla-patch-check.txt,
tt-model-check.md, verification-loop.md, chip3-*.log, serve-*.log, pull-*.log.

## ACCEPTANCE rows

| Row | Status | Evidence |
|---|---|---|
| 681.1 | written: PASS; agreement + publishing: NOT RUN, Needs you (Hyunggi; tt-model-manager docs) | docs/POLICY-SERVER.md, schemas/, 681-human.md |
| 681.2 | patch + device-free check: PASS; on the chip: NOT RUN (needs the author's rebuilt image); publishing: Needs you | xvla-contract.patch(+.md), xvla-patch-check.txt |
| 681.3 | PASS (GR00T fixtures derived, X-VLA recorded) | 681-human.md, human-pass-raw.txt 18:44:42 |
| 681.4 | PASS | test_the_library_has_no_per_model_code |
| 682.1 | recorded /info: PASS; served GR00T: NOT RUN (N1.6, N1.7 stall at load here) | 682-human.md, bundles-on-qb2.md |
| 682.2, 682.4, 682.5 | PASS | 682-human.md |
| 682.3 | PASS | human-pass-raw.txt 18:43:57 |
| 682.UI | API built and tested; tab is ui's | api.py, test_api_* |
| 683.1 | reference server + X-VLA: PASS; GR00T: NOT RUN (does not start here) | 683-human.md |
| 683.2, 683.3, 683.5 | PASS | 683-human.md |
| 683.4 | NOT RUN: Needs you (tt-model-manager change; what to send is written) | tt-model-check.md |
| 683.UI | API built (jobs through core's runner); tab is ui's | api.py, test_check_as_a_job_through_the_real_runner |
| 684.1 | PASS (X-VLA; consistent with its card's breakdown) | 684-human.md, bundles-on-qb2.md |
| 684.2 | PASS (X-VLA, bounded --load, co-host healthy throughout) | 684-human.md, bench-xvla-load.json |
| 684.3 | PASS | 684-human.md |
| 684.4 | PASS (p50 within 3.7 %, stated ±10 %) | bench-xvla-quiet-{1,2,3}.json |
| 684.5 | formula documented: PASS; walkthrough: docs card | docs/POLICY-SERVER.md |
| 684.UI | API built; tab is ui's | api.py |
| 676.1 (core's row, run here) | PASS with X-VLA; GR00T NOT RUN | 676-1-serve-xvla.md |

## Hardware

Chip 3: X-VLA serving on :21030 (container tt-model-xvla-base-p150-default, served 19:29:21Z via `tt robotics serve`), left running for sim, UI and qa. Next time it is re-served, it is done once from the browser (ui's Models page on :8740) for 676.UI, as the lead asked. My scratch CPU reference server (:21040) used for the human pass is stopped.

## Open, not mine

- core: keep a failed command's stdout JSON as job.result (failing check --json carries an 'error' card meanwhile).
- Pre-existing: pre-rename Robot Lab checkpoints are refused by sim policy.py.
- Needs the user: Hyunggi Chang (GR00T N1.6/N1.7 stall here; X-VLA patch; contract agreement); tt-model-manager
  (`tt model check` for robotics, 683.4).

## Slice 2 (2026-12-10, after the merge of slice 1 at 39dee2d)

v3/policy at 99064a9 = main 39dee2d + one commit: `check --json` reports `payload_format` ("server" through an
adapter, else "contract"), `--print` adds one line for an adapted server ("--observation takes the contract's
format"), POLICY-SERVER.md says so, and a test covers both. Suites with the worktree's .venv at 20:19-20:21 UTC:
backend/tests 362 passed, 1 skipped; tests/contract 91 passed (sim/ unchanged since slice 1: 174 passed, 6 skipped).

- GR00T N1.5 on chip 3 (card step 6): stalls exactly like N1.6, at "Loading pipeline" right after the converted
  weights are written (20:03:30 / 20:03:38Z), a kernel-time spin with no IO; stopped through tt after 10 minutes
  (20:13:47-20:16:30Z, chip 3 reset). All three GR00T versions: NOT RUN here (bundles-on-qb2.md; Needs you).
- X-VLA re-served from ui's Models page in a real (headless) Chromium for 676.UI: ready in 30 s on chip 3, now at
  http://127.0.0.1:20000 (the browser sends no port). Its Spec, Check and Bench tabs work on the real backend
  (evidence/policy/browser-serve-xvla/README.md, screenshots 1-8). Findings for core: the serve job streams no boot
  progress (its log is only "Done"), and the ready text gives the endpoint as ".../v1" for a policy server.
- 681.2 on the chip: not possible without the author's rebuilt image (tt-model has no mount or override); the patch
  stays verified device-free.

Chip 3: X-VLA serving (`xvla-base-p150`, :20000), passed to the lead to lend.

## Re-open: qa F15 (2026-12-10, 23:05-23:11 UTC)

`fc8415b` on v3/policy (main 78da2e7 merged in as a6614fb; own change: `backend/tt_robotics/cli/policy.py`,
`backend/tests/test_policy.py`). `spec --recorded DIR` now ends with `→ tt robotics check --recorded DIR` (was
`… check recorded:DIR`, which failed), and the check failure card suggests `tt robotics spec --recorded DIR` for a
recording; both come from one helper, `command_for(verb, url)`, shell-quoted. Tests run the suggested commands as
printed (a GR00T and the X-VLA recording; the card's action). Human pass from a fresh `bash -l`
(`evidence/policy/f15-spec-recorded-hint.txt`): the printed command, pasted, exits 0. Suites with the worktree's
.venv at 23:07-23:10 UTC: backend 588 passed 2 skipped, contract 96 passed, sim 186 passed 6 skipped.
