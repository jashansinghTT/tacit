# Status: policy

State: done
Updated: 2026-12-10 20:22 UTC

## Works

- Slice 1 merged (39dee2d): policy-server contract, schemas, fixtures, reference server, spec/check/bench, API.
- Slice 2 on v3/policy at 99064a9 (main + one commit, for the lead to merge): check --json payload_format and the
  --print note for adapted servers. Suites (.venv, 20:19-20:21 UTC): backend 362 passed 1 skipped, contract 91.
- GR00T N1.5, N1.6, N1.7: none starts on this box (stall at load; stopped through tt); bundles-on-qb2.md.
- X-VLA serving on chip 3 at http://127.0.0.1:20000 (served from ui's Models page 20:17:18Z); Spec/Check/Bench
  tabs verified in the browser (evidence/policy/browser-serve-xvla/).
- handoff.md (slices 1 and 2) next to this file.

## Next

Nothing on the card. Reachable by message for follow-ups.

## Blockers

None.

## For the lead

- Merge v3/policy (99064a9).
- Chip 3 with X-VLA serving is yours to lend.
- For core (676.UI): the serve job streams no boot progress (log only "Done"; tt runs with --json); the ready text
  shows ".../v1" for a policy endpoint. GET /api/robotics/stacks is 404 on main (ui's ask).
- Pre-existing: pre-rename Robot Lab checkpoints ('tacit-bc-chunk-mlp/1') are refused by sim policy.py.

## Needs the user

- Hyunggi Chang: GR00T N1.5, N1.6 and N1.7 stall at load on this box (bundles-on-qb2.md); review/publish the X-VLA
  contract patch (xvla-contract.patch); agree the contract (681.1) and publish it in tt-model-manager docs.
- tt-model-manager: tt model check on a robotics bundle should send /demo's request (683.4, tt-model-check.md).
