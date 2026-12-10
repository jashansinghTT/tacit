# Status: train

State: running
Updated: 2026-12-10 20:52 UTC

## Works

- Slice 1 merged into main (c0d0eaa): `tt robotics train` (tt_rsl_rl installed by the command, 4 tasks + remote over the
  env bridge, chips or CPU, Ctrl-C with a checkpoint), chip holders and claims, chip runs isolated in a container,
  `tt robotics sim --checkpoint` and `--env`, API /chips, /train/tasks, /train/runs, /train/runs/{id}/metrics,
  POST /train, POST /sim, /sim/{id}/video.

- Slice 2 (v3/train at 117a6dd, main merged in at 57e248f; not in review yet):
  - `tt robotics sim [MODEL]` (685.1, 685.3): a served policy on the contract drives the Robot Lab's scene in a closed
    loop (`ContractController`, the GR00T loop generalised: cameras, history, state and action groups from /info;
    pipelined re-queries; retry; hold; give up), a smoke test unless `--task-check`; POST /sim with a model. Reference
    server: full episodes, 0 holds, task check done; GR00T NOT RUN (stalls on this box, policy's evidence). X-VLA on
    chip 3 refused again at 20:50Z (exit 7, read only /health and /info): its own spec says its 20 action values are
    "raw model-space ee6d values ... not directly usable on a robot" (base checkpoint, no dataset stats). Evidence
    `evidence/train/685.1-685.3-sim-served-policy.md`.
  - `train --take-chips` and `train --restore` (680.3, 680.4), c35ae55 + 117a6dd: with `--chips` named, the run stops
    the models tt serves on them (`tt model stop <target>`, once; a refusal is a card and what was stopped comes back),
    trains, then serves exactly those models again before its claim ends: a stack instance through that stack's
    `tt-model deploy up` for the stopped instances only (core's `stacks.up`), any other with `tt serve MODEL
    --device-id --port --profile --yes`. A restore record (`DATA/train/take-chips/<run>.json`) is written before
    anything stops; `train --restore` finishes one a killed run left. Refused before anything stops: a chip held by
    something tt does not serve; a stack instance that could not be served again from this home (core's pre-check:
    the vision co-host's build lives in one home). `TrainRun.taken` says what was taken and whether it came back.
  - Tests: backend 462 passed / 6 skipped, contract 92, sim 155 / 15 skipped (after merging main at 20:47Z); 10 new
    take-chips tests on a fake tt / tt-model (stop, train, restore exactly; refused stop; failed run; Ctrl-C; a model
    that does not come back, then `--restore`; a killed run; a live run left alone; the home pre-check).
  - CONTRACT 2, 3, 6 updated (train/take/sim library rows, TrainRun.taken, TakeRecord, SimResult of a served policy,
    POST /sim with a model, job keys `env` and `take_chips`).

## Next

1. The `--take-chips` window (v3 D30), after core says the reference stack is back: message every card before and
   after; real stop-and-restore check + 680.1 2-chip (0,1) and 4-chip runs; human pass written with real output.
2. Verification loop for slice 2, handoff, review.

## Blockers

Waiting for core's cold cycle (20:43Z) to end, then the lead's go for the window.

## For the lead

- Window plan (please confirm): run from the demo home, `TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home`
  (only that home has the vision co-host's build, so only from there can vision be served again; core's answer),
  with `TT_ROBOTICS_DATA` = my worktree's data so runs are not written into that home. tt_rsl_rl then installs into
  `demo-home/tools/` (from caches, minutes; no chip touched). Runs: `train cartpole --chips 0,1 --take-chips`
  (vision + speech stopped, restored through `deploy up`), then `--chips 0,1,2,3 --take-chips` (also gpt-oss and
  X-VLA on chip 3: your model; say if 4 chips should leave X-VLA out, then 4-chip numbers wait). A guard refusal: I stop
  and send you its wording (D29).
- Restored stack instances get tt-model deploy's container names (same chips, ports) and afterwards belong to that
  home's `stop --stack reference` (core's note).
- X-VLA in the closed loop: refused on purpose (actions not in robot units, by its own spec). If you want the loop's
  plumbing shown against a chip-served model anyway, I can add a query-only mode (scene cameras and state sent,
  chunks timed, arm held, labelled so); I have not built it.

## Needs the user

Nothing.
