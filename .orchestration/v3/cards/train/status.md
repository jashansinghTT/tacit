# Status: train

State: running
Updated: 2026-12-10 18:34 UTC

## Works

- Step 1 done: `tt-robotics train` installs tt_rsl_rl 69b06dc into `TT_ROBOTICS_HOME/tools/tt_rsl_rl/` (own Python 3.12,
  torch 2.11.0+cpu; resumable, one line per step, failure card) and trained cartpole on the CPU end to end: 100/100
  iterations, return 500.0 (the max) in 21.7 s; the checkpoint loads into upstream's runner and balances 64/64 new
  episodes (untrained: 0/64). A real Ctrl-C (SIGINT to the terminal's group) stopped pendulum after the iteration, with
  checkpoint, exit 130, trainer gone. Evidence: `evidence/train/step1-cpu-backend.md`.
- Step 2 code (not yet on a chip): `chips.holders()` from the driver's `/proc/driver/tenstorrent/N/pids` (sees root and
  container processes, opens nothing; v3 D17), containers' device mappings and our claims; `claim()` (box-wide flock,
  refuses a held chip naming it). Chip runs go in a container given only `--device /dev/tenstorrent/N` with
  tt_rsl_rl's device guard on (a description of the claimed chips); a first open that does not return in 120 s is
  abandoned with a card. API: `GET /api/robotics/chips`, `/train/tasks`, `/train/runs` (in `chips_api.py`,
  `train/api.py`).
- `sim --checkpoint RUN` (680.5): plays a checkpoint in its task's simulator on the CPU, measures it (cart-pole: pole up
  for all 500 steps), films one episode (MP4); results in `DATA/sim/<id>/`. `POST /train`, `POST /sim` (501 until core's
  runner). Interrupted downloads continue (HTTP Range). Tests: 64 in my files, all green.
- Commits on v3/train: a6219de, 80857af, 2e924d3, cb567e2, 62dd87a, 4ad95fd, 9c1293a, 8fb7694.
- Chip 3 was lent 18:30Z and given back unused 18:31Z (install not ready); never opened.

## Next

1. Install of the tt and sim components: ttnn 0.81.1 (PyPI) is still downloading; the sfpi archive (80 MB, GitHub at
   ~45 KB/s) is prefetched into the tool dir and resumes. Then a real `sim --checkpoint` and, with a chip-3 window, the
   first chip run.
2. With chip 3 (when the lead lends it): prove isolation on the box (the container lists only its chip) and the first
   chip run; then 680.1 numbers (1, 2, 4 chips need windows).
3. Meanwhile: the Isaac bridge (685.2: `train --env`, `sim --env`, loopback with tt_rsl_rl's server);
   `sim MODEL` once policy's client is on main.
4. POST /api/robotics/train when core's `jobs.run_command` is on main.

## Blockers

None. The human pass through `tt robotics train` needs core's CLI layout on main (it registers `cli/train.py` by name).

## For the lead

- Step 1 is done (evidence above). Ready for a first chip run on chip 3 whenever you can lend it (I open only claimed
  chips, in a container that sees only them; I stop with Ctrl-C on request).
- Unprivileged user namespaces are off on this box (`apparmor_restrict_unprivileged_userns=1`): tt_rsl_rl's namespace
  mask cannot run, hence the container (the card's fallback).
- `.gitignore` gets `/tools/` (TT_ROBOTICS_HOME is the repo root in a checkout). `robotics/__init__.py` is exactly D20's.
- Training records live in `DATA/train/<id>/` (`run.json`, `job.json`, checkpoints, `metrics.csv`, `train.log`).

## Needs the user

Nothing.
