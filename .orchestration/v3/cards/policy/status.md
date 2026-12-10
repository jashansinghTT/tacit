# Status: policy

State: done
Updated: 2026-12-10 20:47 UTC

## Works

- Slice 1 merged (39dee2d): policy-server contract, schemas, fixtures, reference server, spec/check/bench, API.
- Slice 2 on v3/policy, now at 44bccbd = main 7c14c34 (core slice 4, train slice 1) merged + my unmerged commit
  99064a9 (check --json payload_format, the --print note for adapted servers). Suites with the worktree's .venv at
  44bccbd, 20:41-20:47 UTC: backend 454 passed 2 skipped, contract 92 passed, sim 175 passed 6 skipped.
- GR00T N1.5, N1.6, N1.7: none starts on this box (stall at load; stopped through tt); bundles-on-qb2.md.
- X-VLA serving on chip 3 at http://127.0.0.1:20000 (served from ui's Models page 20:17:18Z); Spec/Check/Bench
  tabs verified in the browser (evidence/policy/browser-serve-xvla/).
- handoff.md (slices 1 and 2) next to this file.

## Next

Nothing on the card. Reachable by message for follow-ups. Per v3 D30 I do not measure or rely on chips 0-2 (core's
cold cycle, then train's --take-chips window) until core says the stack is back; X-VLA keeps serving on chip 3
(:20000, /health ok at 20:43 UTC).

## Blockers

None.

## For the lead

- Merge v3/policy at 44bccbd (main 7c14c34 + 99064a9; the 4 files of 99064a9 are the only difference).
- Chip 3 with X-VLA serving is yours to lend.
- For core (676.UI): the serve job streams no boot progress (log only "Done"; tt runs with --json); the ready text
  shows ".../v1" for a policy endpoint. GET /api/robotics/stacks is 404 on main (ui's ask).
- Pre-existing: pre-rename Robot Lab checkpoints ('tacit-bc-chunk-mlp/1') are refused by sim policy.py.

## Needs the user

- Hyunggi Chang: GR00T N1.5, N1.6 and N1.7 stall at load on this box (bundles-on-qb2.md); review/publish the X-VLA
  contract patch (xvla-contract.patch); agree the contract (681.1) and publish it in tt-model-manager docs.
- tt-model-manager: tt model check on a robotics bundle should send /demo's request (683.4, tt-model-check.md).
