# Status: policy

State: running
Updated: 2026-12-10 19:07 UTC

## Works

v3/policy at 03fe7c0 (main 617c7f1 merged in). Contract + schemas + docs/POLICY-SERVER.md; fixtures for the four
Hub bundles (GR00T derived and labelled; X-VLA recorded from chip 3); reference server on the contract; spec
(+ --recorded), check (--observation, --print, --record, --recorded; failing --json carries a card naming fields),
bench (quiet, --rate, --execute, --control-hz; --load bounded by --load-seconds, half the cores, orphan-proof),
API router robotics/policy/api.py running through core's jobs.run_command / render_robotics.

Real policy on this box: X-VLA serves on chip 3 (boot 66 s cold, 19.8 s warm via `tt-robotics serve`); spec,
check, pasted curl, recorded fixture, three quiet benches (client p50 128.7/128.0/121.4 ms, within 3.7 %).
GR00T N1.7 and N1.6 stall at load (stopped through tt); N1.5 pulled, not tried (chip 3 kept for X-VLA, D27).
Evidence: evidence/policy/{bundles-on-qb2.md, 681-human.md, 682-human.md, 683-human.md, 676-1-serve-xvla.md,
human-pass-raw.txt, bench-xvla-quiet-*.json, xvla-contract.patch(+.md, check), tt-model-check.md}.

Suites (own .venv, 18:41-18:45 UTC, before the merge): backend 287 passed 1 skipped, contract 90, sim 174 passed
6 skipped; test_policy.py now 48 passed. Full rerun before review.

## Next

1. Chip 3 is lent to train (v3 D27) until 19:36 UTC; then tt-robotics serve X-VLA again, ask the lead for the
   --load window (bounded ~90 s), run it, write 684-human.md.
2. Full suites on the final commit, verification-loop report, handoff.md, State: review. Leave X-VLA serving.

## Blockers

None.

## For the lead

- core: run_command drops a failed command's stdout JSON (asked to keep it as job.result; check --json now also
  carries an 'error' card naming the fields). The ready card's next step `tt-robotics spec <hub id>` exits 2
  until running.resolve lands (by URL it works).
- Pre-existing: pre-rename checkpoints ('tacit-bc-chunk-mlp/1') are refused by sim policy.py.
- N1.5 on chip 3 is untried (pulled): say if you want a 25-min attempt (20-min stall rule) at some point.

## Needs the user

- Hyunggi Chang: GR00T N1.6 and N1.7 stall at load on this box (bundles-on-qb2.md); review/publish the X-VLA
  contract patch; agree the contract (681.1) and publish it in tt-model-manager docs.
- tt-model-manager: tt model check on a robotics bundle should send /demo's request (683.4, tt-model-check.md).
