# DEVSTACK-680: `tt robotics train`

Status on 2026-12-10 23:51 UTC: Done except 2- and 4-chip training (680.1): it does not open on this board with
tt-metal 0.81.1 (a tt-metal fix, not the team's).

## What was done

`tt robotics train TASK` wraps tt_rsl_rl (rsl_rl's PPO on Blackhole through TTNN, by Hyunggi Chang). It installs the
tool on first use and trains on the CPU or on a chip that no served model holds, in a container that sees only its
chip. On this box cart-pole trained to the maximum return (500) on chip 3 and on the CPU and produced a checkpoint; a
real Ctrl-C stops after the iteration with a checkpoint and frees the chip. `tt robotics sim --checkpoint` plays the
trained policy back in the framework's simulator with a video. The web UI's Train page shows free and held chips, a
run's live log and reward curve, the checkpoint and its playback; a cart-pole run on chip 3 from the page passed on
this box (22:44 UTC). With `--take-chips` a run stops the models tt serves on the chips it needs, trains, and serves
the same models again on the same chip, port and container name; it refuses before anything stops when something
could not come back, and `train --restore` finishes a run that was killed. On this box: 8 stops in 3 takes, each
model back on its chip and port, once through `train --restore` after another team's process took the freed chips.
A kill or Ctrl-C during a `--take-chips` run is covered by tests on a fake tt only. Two and four chips were tried
and do not open here: tt-metal 0.81.1 does not know this board's motherboard. `docs/robotics/train.md` takes
cart-pole from the task list to a checkpoint and playback.

## Definition of done

| # | Point | Result | Evidence |
|---|---|---|---|
| 680.1 | The framework's results on a QuietBox 2 written down: which tasks, how long, how many chips | PASS for one chip, NOT RUN for 2 and 4 chips: one chip written (cartpole 32.6 s to return 500, pendulum, tracking12, g1-walk 2.2-3 s/it, the env bridge; taken at host load 8-14, so upper bounds; `evidence/train/qb2-results.md`). 2 and 4 chips were tried in train's `--take-chips` window (21:01-21:40): tt-metal 0.81.1 does not know this board's B850M-C motherboard and places no physical grouping for the mesh (TT_FATAL in the fabric), so multi-chip runs do not open here; a tt-metal fix, not ours (main 1e6f6e3 gives runs their groupings and true mesh shape for when it lands) | `.orchestration/v3/evidence/train/qb2-results.md` |
| 680.2 | `train` runs at least one task end to end on this box and produces a checkpoint | PASS: cartpole trained end to end on chip 3 (return 500, checkpoint) and on the CPU (`evidence/train/680.2-680.4-chip-run-and-ctrl-c.md`, lead `evidence/lead/train-pass.txt`); qa confirmed on the CPU through `tt robotics` (5 iterations, checkpoint, playback with an honest 1/4 task check; `evidence/qa/after-windows.md`) | `.orchestration/v3/evidence/train/680.2-680.4-chip-run-and-ctrl-c.md`, `.orchestration/v3/evidence/lead/train-pass.txt`, `.orchestration/v3/evidence/qa/after-windows.md` |
| 680.3 | With models served: only free chips, or with the flag stop and restore them; never opens a held chip | PASS (main 1e6f6e3): a run uses only free chips in a container that sees only its chips, holders read without opening a chip; with `--take-chips` the models tt serves on the named chips are stopped through tt (8 stops in 3 takes, no guard refusal), trained, and the same models served again on the same chip, port and container name, with a restore record first and refusals before anything stops (a chip held by something tt does not serve; a stack instance that could not come back) (`evidence/train/680.3-take-chips.md`). During the 4-chip take another team's process grabbed the freed chips and the restore ended in the card plus `train --restore`, as designed (D31) | `.orchestration/v3/evidence/train/680.3-take-chips.md` |
| 680.4 | Ctrl-C stops cleanly and releases the chips | PASS: a real Ctrl-C on a chip run stops after the iteration with a checkpoint, exit 130, chip free and no container left (`evidence/train/680.2-680.4-chip-run-and-ctrl-c.md`); on the CPU too (lead `evidence/lead/train-pass.txt`); restoring served models: with `--take-chips`; with `--take-chips`, a failed run restores what it stopped and `train --restore` finishes a run that was killed (on the box in the window); a kill or Ctrl-C during a take-chips run is tested on a fake tt only | `.orchestration/v3/evidence/train/680.2-680.4-chip-run-and-ctrl-c.md`, `.orchestration/v3/evidence/lead/train-pass.txt` |
| 680.5 | The trained policy loads and runs in the framework's simulator | PASS: `sim --checkpoint` plays a trained tt_rsl_rl policy in its simulator with an MP4, G1 too (`evidence/train/680.5*`, lead `evidence/lead/train-pass.txt`) | `.orchestration/v3/evidence/train/680.5*`, `.orchestration/v3/evidence/lead/train-pass.txt` |
| 680.6 | A walkthrough covers one task from start to checkpoint | PASS (main 8136eed): `docs/robotics/train.md` takes cartpole from the task list to a checkpoint and playback, run from `bash -l` through the team's tt, plus `--take-chips` and `--restore` from train's real window (`evidence/docs/walkthroughs.md`) | `docs/robotics/train.md`, `.orchestration/v3/evidence/docs/walkthroughs.md` |
| 680.UI | Train page: free/held chips, start, progress, checkpoint, playback | PASS (one chip): on the CPU (ui step 2, `evidence/ui/680-ui-human.md`, qa's confirmation) and on a chip from the reference app's pages at 22:44-22:46 UTC: chip 3 freed by Stop on the Models page, shown FREE on Train, a 30-iteration cart-pole on chip 3 with the live log, curve and checkpoint, CPU playback with an honest task check (0 of 64 after 30 iterations), the chip released after (`evidence/ui/slot-2244/`); multi-chip runs from the page not tried (2/4 chips do not open on this board, 680.1) | `.orchestration/v3/evidence/ui/680-ui-human.md`, `.orchestration/v3/evidence/ui/slot-2244/` |

## Where

TT-Robotics `main`, local, not pushed:

- `c0d0eaa` Merge train slice 1: tt robotics train, chip claims and sim playback (`backend/tt_robotics/cli/train.py`,
  `backend/tt_robotics/robotics/train/`, `backend/tt_robotics/robotics/chips.py`,
  `backend/tt_robotics/robotics/chips_api.py`, `backend/tt_robotics/robotics/sim/`, `backend/tests/test_train.py`,
  `backend/tests/test_train_box.py`, `backend/tests/test_chips.py`, `backend/tests/test_sim.py`).
- `89bec1f` Merge ui step 2: Train, Datasets and a running model's tools (`web/src/pages/Train.tsx`,
  `web/src/lib/train.ts`, `web/src/components/charts/RewardChart.tsx`).
- `2edb86c` Merge qa slice 1 (`tests/e2e/v3/test_680_685_train_sim.py`).
- `1e6f6e3` Merge train slice 2: a served policy in the sim, --take-chips and --restore
  (`backend/tt_robotics/robotics/train/` incl. `take.py`, `backend/tt_robotics/cli/train.py`,
  `backend/tests/test_train.py`; multi-chip runs get their physical groupings and true mesh shape).
- `8136eed` Merge docs: the tt robotics guide, walkthroughs and contribution guide (`docs/robotics/train.md`).
- `e5af836` Merge train: take chips only when the co-host can come back as it ran.
- `c0936e5` Merge train: restore a taken co-host through core's image-exact render.

The release tag `v2.1.0b1` (`1e4a07f`: main 2e3d9d5 plus the built web UI) contains them; local, not pushed.

## Left, and whose

- Nothing for the team.
- Follow-up (v3 D35, not an acceptance row): the Train page's take-chips option. The command's `--take-chips` passes
  680.3, and 680.UI passes without it; the page needs a `take_chips` field in `POST /api/robotics/train` and its own
  review and chip window, since it stops served models from the browser. ui built it on `v3/ui` 93d3e6b, not merged
  (design in `.orchestration/v3/cards/ui/handoff.md`).
- Follow-up, not the team's: 2- and 4-chip training does not open on this board with tt-metal 0.81.1 (no physical
  grouping for the B850M-C motherboard, TT_FATAL in the fabric). Telling tt-metal about the QuietBox 2 motherboard is
  upstream work; main already gives runs their groupings and mesh shape for when it lands.
- Needs the user: push TT-Robotics `main` and the tag `v2.1.0b1`.
