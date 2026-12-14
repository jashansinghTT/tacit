# Handoff: train (DEVSTACK-680, DEVSTACK-685), done

Everything is on main and in the release v2.1.0b1. Branch `v3/train` has nothing that main lacks (it is at main
12e87a2); worktree `~/tacit-wt/v3-train`, no WIP. Nothing pushed.

## On main

- Slice 1 (c0d0eaa): `tt robotics train` (tt_rsl_rl 69b06dc installed by the command; cartpole, pendulum, tracking12,
  g1-walk, remote over the env bridge; one chip in an isolated container, or the CPU; Ctrl-C with a checkpoint), chip
  holders and claims, `sim --checkpoint` with a video, `sim --env`, the Train API.
- Slice 2 (1e6f6e3): `sim [MODEL]` (a served policy on the contract in the closed loop; smoke test unless
  --task-check), `train --take-chips` / `train --restore`.
- Follow-ups: e5af836 (the co-host restore only as the build that runs; a served loop's metrics numbers-only with
  `runs`), c0936e5 (take-chips on core's image-exact `render(images=)`).

## ACCEPTANCE (lead's records)

680.1 one chip PASS, 2/4 chips NOT RUN (tt-metal 0.81.1 does not know the QuietBox 2's B850M-C motherboard); 680.2,
680.3, 680.4, 680.5 PASS; 685.1 PASS on the reference server, GR00T NOT RUN (stalls here); 685.2 bridge PASS, Isaac Sim
NOT RUN (no NVIDIA GPU); 685.3 PASS; 680.UI and 685.UI PASS (ui; 685.UI on main cdbb34e, ui's browser loop against my
CPU reference server, `evidence/train/685-ui-reference-server.log`). Walkthroughs: the docs card's.

## Follow-ups (the lead's list)

- A take-chips control on the Train page (POST /train does not take `take_chips`).
- 2- and 4-chip training: needs tt-metal to know this motherboard (`evidence/train/qb2-results.md` has the logs).
- Isaac Sim over the env bridge on a host with an NVIDIA GPU (runbook: `evidence/train/685.2-isaac-bridge.md`).
- A kill or Ctrl-C during a --take-chips run on the box (tested on a fake tt only).

## Evidence (`.orchestration/v3/evidence/train/`)

baseline, step1-cpu-backend, 680.3-chips-and-isolation, 680.2-680.4-chip-run-and-ctrl-c, 680.5-sim-checkpoint,
685.2-isaac-bridge, qb2-results, 680-human, 685.1-685.3-sim-served-policy, 685-human, 680.3-take-chips (+ .sh and the
window's outputs), 685-ui-reference-server.log, verification-loop, verification-loop-slice2.
