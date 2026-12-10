# Status: train

State: running
Updated: 2026-12-10 18:50 UTC

## Works

- Step 1 done: `tt-robotics train` installs tt_rsl_rl 69b06dc into `TT_ROBOTICS_HOME/tools/tt_rsl_rl/` and trained cartpole
  on the CPU end to end (100 it, return 500.0, 21.7 s; checkpoint balances 64/64 new episodes); a real Ctrl-C stops
  after the iteration with a checkpoint, exit 130. Evidence: `evidence/train/step1-cpu-backend.md`.
- Merged main (core slice 1) at df0b498: `tt-robotics --help` shows `train` under Train and `sim` under Simulate;
  commands named with core's `prog()`. Backend 334 passed / 5 skipped, contract 91 passed (after the merge).
- Chips (680.3): `holders()` from the driver's `/proc/driver/tenstorrent/N/pids` + containers' device mappings + our
  claims, opens nothing (D17); `claim()`; `GET /api/robotics/chips`. Chip runs: a container given only the claimed
  chips (`tt-robotics-train-runner`, python:3.12-slim pinned + libatomic1, built locally), tt_rsl_rl's guard on,
  120 s open timeout. Checked without a chip: CPU runs inside the container finish, stop on SIGINT and stop when stdin
  closes, each with a checkpoint and no container left. Evidence: `evidence/train/680.3-chips-and-isolation.md`.
- `sim --checkpoint RUN` (680.5: measure + MP4), `sim --env tcp://…` and `train --env tcp://…` (685.2, tt_rsl_rl's env
  bridge); POST /train and /sim (501 until core's runner). CONTRACT 2/3/6 updated for train's parts.
- Commits on v3/train up to 4271ca5. Chip 3 was lent 18:30Z and given back unused 18:31Z (never opened).

## Next

1. The tt component: ttnn 0.81.1 (PyPI) still unpacking; the sfpi archive is fetched and verified (sha256 ok), the
   run image is built. Then the sim component (MuJoCo, encoder, pyzmq; cached) and the G1 model.
2. Then: a real `sim --checkpoint` with a video; the Isaac bridge loopback; CPU baselines for 680.1 (running now).
3. A chip-3 window from the lead: the isolation probe on the box, the first chip run (cartpole), a real Ctrl-C.
4. Then review of slice 1 (680.2-680.5 with the chip run). After it: 680.1 numbers on 1/2/4 chips (windows),
   --take-chips (needs core's serving/stack functions), sim MODEL (needs policy's client on main).

## Blockers

None. Downloads are slow (PyPI ~77 KB/s per stream, GitHub releases ~45-100 KB/s).

## For the lead

- I will ask for a chip-3 window when the tt component is installed (soon after ttnn finishes unpacking).

## Needs the user

Nothing.
