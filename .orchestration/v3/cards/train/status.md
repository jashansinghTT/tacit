# Status: train

State: running
Updated: 2026-12-10 20:28 UTC

## Works

- Slice 1 merged into main (c0d0eaa): `tt robotics train` (tt_rsl_rl installed by the command, 4 tasks + remote over the
  env bridge, chips or CPU, Ctrl-C with a checkpoint), chip holders and claims, chip runs isolated in a container,
  `tt robotics sim --checkpoint` and `--env`, API /chips, /train/tasks, /train/runs, /train/runs/{id}/metrics,
  POST /train, POST /sim, /sim/{id}/video. Worktree fast-forwarded to main.

- Slice 2 so far (v3/train, not merged): `tt robotics sim [MODEL]` (685.1, 685.3): a served policy on the contract drives
  the Robot Lab's scene in a closed loop (`ContractController`, the GR00T loop generalised: cameras, history, state and
  action groups from /info; pipelined re-queries; retry; hold; give up), a smoke test unless `--task-check`; POST /sim
  with a model. Reference server: full episodes, 0 holds, task check 2/2; GR00T NOT RUN (stalls on this box, policy's
  evidence); X-VLA refused (exit 7: raw model-space actions). Evidence `evidence/train/685.1-685.3-sim-served-policy.md`.

## Next

Slice 2, in this order: (1) `sim MODEL` (685.1, 685.3): the closed loop between our MuJoCo scene and a served policy on
the contract (policy's client is on main), generalising `sim/tt_robotics_sim/gr00t.py`, against policy's reference server
(ports 21050-21059); (2) `--take-chips` and `train --restore` (680.3, 680.4 restore); (3) 2- and 4-chip runs for 680.1
when the lead gives windows.

## Blockers

None.

## For the lead

- Windows I will need: two chips of one card (0+1 or 2+3) and all four, for 680.1; a chip-0-2 window for --take-chips.

## Needs the user

Nothing.
