# Status: train

State: running
Updated: 2026-12-10 19:29 UTC

## Works

- 680.2 on a chip: cartpole trained on chip 3 (TTPPO, mesh 1x1) through `tt-robotics train cartpole --chips 3`: return 500.0,
  47.6 s incl. the first kernel compile. 1-chip runs of tracking12 (300 it, 192.6, 96.4 s), pendulum (200 it, -139.4,
  28.5 s), g1-walk (30 it, ~2.5 s/it) and tracking12 over the env bridge (30 it, 12.5 s). Evidence:
  `evidence/train/680.2-680.4-chip-run-and-ctrl-c.md`.
- 680.3: isolation proven on the box (container with only chip 3 sees only `3`; 0-2 do not exist inside); holders() from
  the driver's pid lists; claims; a held chip refused before anything is installed. `evidence/train/680.3-chips-and-isolation.md`.
- 680.4: real Ctrl-C on a CPU run and on a chip run: stop after the iteration, checkpoint, exit 130, chip free, no container.
- 680.5: `sim --checkpoint RUN` plays a checkpoint (64/64 cart-pole task check) and writes an MP4. `evidence/train/680.5-sim-checkpoint.md`.
- 685.2: tt_rsl_rl's env bridge: `sim --env` check and `train --env` on the CPU and on chip 3, loopback; Isaac Sim NOT RUN
  (no NVIDIA GPU), runbook in `evidence/train/685.2-isaac-bridge.md`.
- Fixes found on the chip (020bbb4, c7ab67b): mesh-graph descriptor for one chip of a p300c; libmpc/libmpfr/libexpat in the
  run image; host network for the trainer container. Regression fix for the policy card: pre-rename checkpoints load (a9e500e).
- Merged main twice (core's layout, runner, serving). POST /train and /sim run their commands (render_robotics).
  Last full suites (19:01-19:07): backend 352 passed / 6 skipped, contract 91, sim 148 passed / 15 skipped.

## Next

1. CPU comparison runs for 680.1 (g1-walk 10 it, tracking12, cartpole) running now; then G1 playback video.
2. `evidence/train/qb2-results.md` (680.1, 1 chip now; 2 and 4 chips need windows on chips 0-2).
3. Human pass for slice 1 from a fresh `bash -l` (`train`, `sim`, API through the app), verification-loop report,
   handoff, then State: review.
4. After slice 1: --take-chips (core's serving.py is on main now), sim MODEL (policy's client), 2/4-chip numbers.

## Blockers

None.

## For the lead

- Chip 3 handed back 19:28Z. For 680.1 I will need windows with 2 chips (a p300c pair) and 4 chips; I will ask when slice 1
  is in review.

## Needs the user

Nothing.
