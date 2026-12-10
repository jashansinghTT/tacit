# Status: train

State: review
Updated: 2026-12-10 19:54 UTC

## Works

Slice 1 ready for review at `49a96fb` (handoff.md): `tt robotics train` (tt_rsl_rl installed by the command; cartpole,
pendulum, tracking12, g1-walk, remote over the env bridge; chips or CPU; Ctrl-C with a checkpoint), chip holders and
claims, chip runs isolated in a container with only their chips, `tt robotics sim --checkpoint` (measure + MP4) and
`sim --env`, API /chips, /train/tasks, /train/runs, POST /train, POST /sim. Proven on chip 3 in the lead's window and on
the CPU; human pass from a fresh `bash -l` and through the app (`evidence/train/680-human.md`); verification-loop
READY (`evidence/train/verification-loop.md`). Suites at 49a96fb: backend 376 passed / 6 skipped; at d6689fb: contract
91 passed, sim 148 passed / 15 skipped.

## Next

After review: `--take-chips` and `train --restore` (needs core's stop/stack functions), 2- and 4-chip runs for 680.1
(windows on chips 0-2), `sim MODEL` with policy's client (685.1, 685.3), a full g1-walk run (about an hour on one chip).

## Blockers

None.

## For the lead

- Please run the merge gate in `~/tacit-wt/v3-train` at 49a96fb (commands in handoff.md). The tool is installed in the
  worktree; on main the first `train` installs it again into that home in minutes (uv cache, `~/.cache/tt-robotics/
  downloads` for the toolchain, the run image shared by docker).
- ACCEPTANCE rows this slice can set are listed in handoff.md (680.1 one chip, 680.2, 680.3 without --take-chips, 680.4,
  680.5, 685.2 loopback / Isaac NOT RUN).
- For 680.1 I need a window with two chips of one card (0+1 or 2+3) and one with all four.

## Needs the user

Nothing.
