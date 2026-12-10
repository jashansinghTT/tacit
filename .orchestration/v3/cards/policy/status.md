# Status: policy

State: running
Updated: 2026-12-10 19:58 UTC

## Works

Slice 1 merged into main (39dee2d); v3/policy = main. Contract, fixtures, reference server, spec/check/bench, API,
X-VLA on chip 3 (:21030). Evidence in evidence/policy/ (handoff.md of slice 1 next to this file).

## Next (slice 2: card step 6 + 676.UI)

1. 20:03Z: stop X-VLA through tt; try GR00T N1.5 on chip 3 (`tt robotics serve changh95/GR00T-N1.5-3B-p150
   --device-id 3 --port 21030 --yes`); stop through tt within 20 min of a stall. If it serves: spec/check/bench,
   recorded GR00T fixtures, three quiet benches.
2. Re-serve X-VLA from the browser (ui's Models page, :8740) for 676.UI; leave it serving.
3. 681.2 on the chip: not possible without the author's rebuilt image (tt-model has no mount/override); stays
   verified device-free.

## Blockers

None.

## For the lead

- core: keep a failed command's stdout JSON as job.result (check --json meanwhile carries an 'error' card).
- Pre-existing: pre-rename checkpoints ('tacit-bc-chunk-mlp/1') are refused by sim policy.py.
- N1.5 on chip 3 untried (pulled); a 25-min attempt would take X-VLA down meanwhile.

## Needs the user

- Hyunggi Chang: GR00T N1.6 and N1.7 stall at load on this box (bundles-on-qb2.md); review/publish the X-VLA
  contract patch; agree the contract (681.1) and publish it in tt-model-manager docs.
- tt-model-manager: tt model check on a robotics bundle should send /demo's request (683.4, tt-model-check.md).
