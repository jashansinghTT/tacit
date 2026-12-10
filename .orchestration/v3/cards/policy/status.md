# Status: policy

State: running
Updated: 2026-12-10 19:40 UTC

## Works

v3/policy at aadde51 (main 640f288 merged). Slice 1 complete except 684.2 (--load), waiting for the lead's window.
- Contract, schemas, docs/POLICY-SERVER.md; fixtures (GR00T derived, X-VLA recorded on chip 3); reference server on
  the contract; spec/check/bench + API; MODEL resolves through core's running.resolve (Hub id, instance, none).
- X-VLA serving on chip 3 (:21030), re-served 19:29:21Z via `tt robotics serve` (integration tt), ready 22.6 s.
- bench --load guarded per D28 (fccc1d3): /health + one request first, one in flight per model, stop at first
  failure or 15 s stall, <=60 s loaded run, 8 busy processes; core gave the co-host all-clear at 19:30.
- Gate at aadde51, own .venv: backend 359 passed 1 skipped; contract 91; sim 174 passed 6 skipped (baseline at
  33b1ec4: 242+1 / 90 / 172; no regressions). Verification report: evidence/policy/verification-loop.md.
- Human pass records: evidence/policy/681-human.md, 682-human.md, 683-human.md, 684-human.md (684.2 pending),
  676-1-serve-xvla.md, bundles-on-qb2.md, human-pass-raw.txt.

## Next

1. On the lead's go: bench --load on X-VLA (<=90 s; tell core before and after), fill 684.2.
2. handoff.md, State: review. Leave X-VLA serving on chip 3.

## Blockers

Waiting for the lead's --load window (asked 19:29 and 19:40).

## For the lead

- core: keep a failed command's stdout JSON as job.result (check --json meanwhile carries an 'error' card).
- Pre-existing: pre-rename checkpoints ('tacit-bc-chunk-mlp/1') are refused by sim policy.py.
- N1.5 on chip 3 untried (pulled); a 25-min attempt would take X-VLA down meanwhile.

## Needs the user

- Hyunggi Chang: GR00T N1.6 and N1.7 stall at load on this box (bundles-on-qb2.md); review/publish the X-VLA
  contract patch; agree the contract (681.1) and publish it in tt-model-manager docs.
- tt-model-manager: tt model check on a robotics bundle should send /demo's request (683.4, tt-model-check.md).
