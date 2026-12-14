# DEVSTACK-685: `tt robotics sim`

Status on 2026-12-10 23:51 UTC: Done except GR00T in the loop (685.1; no GR00T starts on this box: the bundles'
author) and Isaac Sim itself (685.2, 685.4; it needs a host with an NVIDIA GPU).

## What was done

`tt robotics sim` runs a policy in a simulator. It plays a checkpoint trained with `tt robotics train` in tt_rsl_rl's
simulator and films it (DEVSTACK-680.5), and it connects to an environment over tt_rsl_rl's env bridge, which is how
Isaac Sim on an NVIDIA GPU host would connect. The bridge was tested on this box against tt_rsl_rl's own loopback
environment over TCP; Isaac Sim itself was not run because this box has no NVIDIA GPU. `tt robotics sim MODEL` runs
a served policy in the Robot Lab's MuJoCo scene, labelled a smoke test unless a task check is asked for: the CPU
reference server ran full episodes with no holds and the task check done (the lead's pass: 2/2 episodes, 540 steps),
and X-VLA is refused from its `/info` with exit 7 because the scene cannot give it the inputs it needs. No GR00T
serves on this box, so the GR00T loop was not run. The web UI's Sim tab on a model's page runs the same loop and
shows each episode's steps, queries, holds, round trip and video. `docs/robotics/sim.md` covers MuJoCo and gives
Isaac Sim as a runbook.

## Definition of done

| # | Point | Result | Evidence |
|---|---|---|---|
| 685.1 | A served GR00T policy in a MuJoCo closed loop for a full episode with no errors | PASS on the reference server, GR00T NOT RUN (main 1e6f6e3): `tt robotics sim MODEL` drives the Robot Lab's MuJoCo scene with a policy server on the contract; against the reference server full episodes with 0 holds and the task check done (train, and the lead's pass: 2/2 episodes, 540 steps, `evidence/lead/train2-pass.txt`). GR00T N1.5/N1.6/N1.7 stall at load on this box (`evidence/policy/bundles-on-qb2.md`). X-VLA is refused from its /info with exit 7, naming the widths the scene cannot give (its 20 action values are raw model space) | `.orchestration/v3/evidence/lead/train2-pass.txt`, `.orchestration/v3/evidence/policy/bundles-on-qb2.md` |
| 685.2 | Connects to Isaac Sim on an NVIDIA GPU (same machine or network) | PASS for the bridge, tested with tt_rsl_rl's loopback environment over TCP (`evidence/train/685.2*`); Isaac Sim itself: NOT RUN, no NVIDIA GPU on this box | `.orchestration/v3/evidence/train/685.2*` |
| 685.3 | Never reports task success for the smoke test unless a task check is configured | PASS: a run without `--task-check` is labelled a smoke test and reports no task success; with it, task success from the program's tasks; pipelined re-queries, one retry, hold on a failed query, give up after five (tests; train's and the lead's passes) | — |
| 685.4 | A walkthrough covers both simulators | PASS for MuJoCo, Isaac Sim NOT RUN here (main 8136eed): `docs/robotics/sim.md` runs a served policy in the Robot Lab's MuJoCo scene (`sim MODEL` on the reference server, smoke test and `--task-check`), plays a checkpoint, and shows an environment served over tt_rsl_rl's bridge; Isaac Sim is a runbook (the hardware it needs, how it connects over the bridge), not run on this box (no GPU) | `docs/robotics/sim.md` |
| 685.UI | Sim tab (served policy) and checkpoint playback (Train) | PASS (main cdbb34e): the model page's Sim tab runs a served policy in the Robot Lab's MuJoCo scene: on a CPU reference server a smoke test (540/540 steps, no task claim) and a task check (1 of 1), steps, queries, holds, round trip and the video (ui `evidence/ui/sim-685/`, the lead's browser pass light and dark); X-VLA gets the honest exit-7 card (the scene cannot feed it); checkpoint playback on the Train page (680.UI). The job status still reads 'Failed' for that exit-7 answer (a nit, noted for core) | `.orchestration/v3/evidence/ui/sim-685/` |

## Where

TT-Robotics `main`, local, not pushed:

- `c0d0eaa` Merge train slice 1: tt robotics train, chip claims and sim playback (`backend/tt_robotics/cli/simulate.py`,
  `backend/tt_robotics/robotics/sim/`, `backend/tests/test_sim.py`, `sim/tt_robotics_sim/`).
- `89bec1f` Merge ui step 2 (Train page playback; `web/src/components/robotics/SimTab.tsx` updated).
- `2edb86c` Merge qa slice 1 (`tests/e2e/v3/test_680_685_train_sim.py`).
- `1e6f6e3` Merge train slice 2: a served policy in the sim, --take-chips and --restore
  (`backend/tt_robotics/cli/simulate.py`, `backend/tt_robotics/robotics/sim/`, `sim/tt_robotics_sim/gr00t.py`,
  `sim/tests/test_served_loop.py`, `backend/tests/test_sim.py`).
- `8136eed` Merge docs: the tt robotics guide, walkthroughs and contribution guide (`docs/robotics/sim.md`).
- `e5af836` Merge train: take chips only when the co-host can come back as it ran (a served loop's metrics are
  numbers, each episode under `runs`, for the Sim tab).
- `adba841` Merge docs: examples a tt-installed reader can follow (qa F13; `sim.md` says where a checkpoint comes
  from).
- `cdbb34e` Merge ui: the Sim tab runs a served policy in the simulator (685.UI;
  `web/src/components/robotics/SimTab.tsx`, `web/src/pages/Model.tsx`).

The release tag `v2.1.0b1` (`1e4a07f`: main 2e3d9d5 plus the built web UI) contains them; local, not pushed.

## Left, and whose

- Nothing for the team.
- Known nit for later (not an acceptance row): an exit-7 answer (X-VLA in the Sim tab) still reads "Failed" in the
  job status; the 685.UI row notes it for core.
- Not ours: Isaac Sim needs a host with an NVIDIA GPU; nobody has run it against this bridge yet (685.2, 685.4).
- Needs the user: a GR00T loop needs a GR00T that serves on this box (N1.5, N1.6, N1.7 stall at load; the bundles'
  author, Hyunggi Chang).
- Needs the user: push TT-Robotics `main` and the tag `v2.1.0b1`.
