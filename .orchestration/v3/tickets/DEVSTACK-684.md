# DEVSTACK-684: `tt robotics bench`

Status on 2026-12-10 23:51 UTC: Done except GR00T's numbers (684.1): no GR00T starts on this box (the bundles'
author).

## What was done

`tt robotics bench` measures a served policy's latency (client round trip, server total and device time, as p50, p95
and max) and the control rate it can sustain, worked out from its action horizon and the measured latency. `--load`
runs the same measurement while the perception models are busy, so a developer sees what a full robot stack costs. On
this box, with X-VLA on chip 3 (no GR00T starts here), p50 was about 116-129 ms alone and 768.6 ms with the
perception co-host answering and the host loaded (6.6x, because X-VLA's image encoder runs on the host CPU). Three
quiet runs agreed within 3.7 % (stated tolerance 10 %). The web UI's Bench tab on X-VLA's page in the reference app
shows the split latencies and the control rate, alone and under load side by side (client p95 114.6 ms quiet, 1334.3
ms loaded). `docs/robotics/bench.md` explains every number `bench` prints, the control-rate formula and `--load`.

## Definition of done

| # | Point | Result | Evidence |
|---|---|---|---|
| 684.1 | A policy served alone: numbers consistent with its model card | PASS with X-VLA served alone: p50 about 116-129 ms, consistent with its card's breakdown (`evidence/policy/684-human.md`); a GR00T: NOT RUN | `.orchestration/v3/evidence/policy/684-human.md` |
| 684.2 | `--load` with the perception stack running: degraded numbers and the control rate | PASS: `--load` with the vision co-host answering and 8 busy host processes: p50 115.9 -> 768.6 ms (6.6x, X-VLA's image encoder is on the host CPU), 10 Hz control 3 -> 14 of 30 actions stale, co-host healthy throughout (`evidence/policy/684-human.md`, `bench-xvla-load.json`) | `.orchestration/v3/evidence/policy/684-human.md`, `bench-xvla-load.json` |
| 684.3 | Device time read correctly per server (`timing_ms.device` GR00T, `timing_ms.inference` X-VLA) | PASS (GR00T `timing_ms.device`, X-VLA `timing_ms.inference` through the adapter; tests on fixtures + X-VLA live) | — |
| 684.4 | Repeatable within a stated tolerance across three quiet runs | PASS: three quiet runs, p50 within 3.7 % (stated tolerance 10 %) (`evidence/policy/bench-xvla-quiet-{1,2,3}.json`) | `.orchestration/v3/evidence/policy/bench-xvla-quiet-{1,2,3}.json` |
| 684.5 | A walkthrough explains the output | PASS (main 8136eed): `docs/robotics/bench.md` explains every number `bench` prints, how the control rate is worked out, and `--load`, on real output from X-VLA | `docs/robotics/bench.md` |
| 684.UI | Bench tab: run, split latencies, control rate, alone vs loaded side by side | PASS: on X-VLA's page in the reference app (22:46 UTC, `evidence/ui/slot-2244/`): Bench alone, 50 requests, 0 errors, client p50 110.6 / p95 164.1 ms, server and device split, control rate 182.8 Hz pipelined; one bounded Bench with load (47 s, D27) showing quiet and under load side by side (client p95 114.6 ms quiet vs 1334.3 ms loaded with 8 busy CPU processes and 4.8 perception requests a second; control rate 261.7 vs 22.5 Hz; 0 errors); qa confirmed Bench alone in a real browser (`evidence/qa/ui-step2.md`) | `.orchestration/v3/evidence/ui/slot-2244/`, `.orchestration/v3/evidence/qa/ui-step2.md` |

## Where

TT-Robotics `main`, local, not pushed:

- `39dee2d` Merge policy slice 1: the policy-server contract, spec, check, bench
  (`backend/tt_robotics/robotics/policy/bench.py`, `backend/tt_robotics/robotics/policy/load.py`,
  `docs/POLICY-SERVER.md`, `backend/tests/test_policy.py`).
- `a729af3` Merge ui step 1 (`web/src/components/robotics/BenchTab.tsx`, on the mock).
- `89bec1f` Merge ui step 2 (Bench tab updates).
- `2edb86c` Merge qa slice 1 (`tests/e2e/v3/test_681_684_policy.py`).
- `8136eed` Merge docs: the tt robotics guide, walkthroughs and contribution guide (`docs/robotics/bench.md`).

The release tag `v2.1.0b1` (`1e4a07f`: main 2e3d9d5 plus the built web UI) contains them; local, not pushed.

## Left, and whose

- Nothing for the team.
- Needs the user: push TT-Robotics `main` and the tag `v2.1.0b1`.
- Needs the user: no GR00T serves on this box (N1.5, N1.6, N1.7 stall at load), so the GR00T numbers were not
  measured; raise it with Hyunggi Chang.
