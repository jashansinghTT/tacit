# Status: train

State: running
Updated: 2026-12-10 21:11 UTC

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

1. The `--take-chips` window (v3 D30), plan confirmed by the lead at 20:58Z: after core says the reference stack is
   back, message every card; `evidence/train/680.3-take-chips.sh` steps `before`, `setup` (tt_rsl_rl into the demo
   home, no chip), `two` (chips 0,1: vision + speech stopped, trained, restored), `four` (chips 0-3: also gpt-oss and
   X-VLA, X-VLA back on chip 3 port 20000; tell the lead), `kill` (SIGKILL mid-run on 0,1) + `restore`
   (`train --restore`), `after`; message every card; D29 on any guard refusal.
2. Write the human pass and the 2-/4-chip numbers (qb2-results.md, 680.1), handoff, review.

## Blockers

None. The --take-chips window is open (core's stack back at 21:01Z, every card told at 21:05Z):
- 21:01Z read-only `take.plan` on the box caught vision resolving to the policy-perception stack (both files hold the
  same vision instance); fixed bad72d3 (the stack whose record / status row / running instances claim it).
- 21:05Z cycle 1, chips 0,1: vision and speech stopped through tt (no guard refusal), the 2-chip training failed in
  tt-metal fabric setup (the ttnn wheel ships no physical-grouping descriptors), the models came back on the same
  chips and ports, all ready in 1m44s (restore after a failure: real). Fixed 5b3436b (a grouping file per run; 4 chips
  of a QuietBox 2 are a 2x2 mesh, as p300_x2 declares; failure cards without tt-metal's backtrace).
- 21:11Z cycle 2, chips 0,1, running.

## For the lead

- Slice 2's verification loop: `evidence/train/verification-loop-slice2.md` (build, lint, tests, security, diff: PASS;
  backend 463/6, contract 92, sim 155/15 at cc31ef8; take-chips' real check pending the window).
- Restored stack instances get tt-model deploy's container names (same chips, ports) and afterwards belong to the demo
  home's `stop --stack reference` (core's note).

## Needs the user

Nothing.
