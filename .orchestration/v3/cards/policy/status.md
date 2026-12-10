# Status: policy

State: done
Updated: 2026-12-10 21:13 UTC

## Works

- Slice 1 merged (39dee2d): policy-server contract, schemas, fixtures, reference server, spec/check/bench, API.
- Slice 2 on v3/policy, now at 44bccbd = main 7c14c34 (core slice 4, train slice 1) merged + my unmerged commit
  99064a9 (check --json payload_format, the --print note for adapted servers). Suites with the worktree's .venv at
  44bccbd, 20:41-20:47 UTC: backend 454 passed 2 skipped, contract 92 passed, sim 175 passed 6 skipped.
- GR00T N1.5, N1.6, N1.7: none starts on this box (stall at load; stopped through tt); bundles-on-qb2.md.
- X-VLA on chip 3 at http://127.0.0.1:20000 (served from ui's Models page 20:17:18Z; in train's window from
  21:05Z, may be down until train restores it); Spec/Check/Bench
  tabs verified in the browser (evidence/policy/browser-serve-xvla/).
- handoff.md (slices 1 and 2) next to this file.

## Next

Nothing on the card. Reachable by message for follow-ups.
- 21:05Z train's --take-chips window (v3 D30) on chips 0-3, X-VLA on chip 3 included: I do not serve or stop
  anything on chips 0-3 until train says "window over" (acknowledged 21:06Z, with how X-VLA was served: `tt robotics
  serve changh95/xvla-base-p150`, auto chip 3, port 20000; restore as `tt serve changh95/xvla-base-p150 --device-id 3
  --port 20000`; stops cleanly in 2-4 s, boots warm in 20-30 s).
- 21:08Z train: cycle 1 done (vision chip 0 and speech chip 1 stopped 21:06Z, restored on the same chips and ports);
  its 2-chip run failed in tt-metal's fabric setup, being fixed (~20-30 min); the next takes are chips 0,1 again,
  then 0-3 with gpt-oss and X-VLA. Meanwhile read-only use is fine; I have nothing to run. Read-only /health at
  21:08Z: 21000-21003, 21010, 21020 and X-VLA :20000 all 200 (X-VLA not taken yet).
- 21:11Z train resumed the window: chips 0,1 taken again (vision 21000-21003, speech 21010-21012 down ~2-4 min),
  then 0-3 with gpt-oss and X-VLA. From 21:11Z I do not use, serve or stop anything on chips 0-3, not even /health.
- 21:13Z train: cycle 2 done (vision and speech back on chips 0,1; its 2-chip run failed again: tt-metal 0.81.1
  does not know this box's motherboard). Cycle 3 now takes chips 0-3, X-VLA (:20000) included, ~3-6 min down, all
  back on the same chips and ports. Still nothing from me on chips 0-3.
- After "window over": one read-only `tt robotics check` on X-VLA to confirm the restore (no load, no bench).
- Earlier: core's cold cycle ended 21:01Z; co-host /health 200 on 21000-21003, --load's health check and MODEL
  resolution fine at 21:01Z (no code change needed for the new container names).

## Blockers

None.

## For the lead

- Merge v3/policy at 44bccbd (main 7c14c34 + 99064a9; the 4 files of 99064a9 are the only difference).
- Chip 3 with X-VLA serving is yours to lend.
- For core (676.UI): the serve job streams no boot progress (log only "Done"; tt runs with --json); the ready text
  shows ".../v1" for a policy endpoint. GET /api/robotics/stacks is 404 on main (ui's ask).
- For core: `tt robotics status` from another home (mine) says "Reference app: not running" while the stack's
  reference app runs at :8711 under demo-home; a user who runs status outside that home will see the same.
- Pre-existing: pre-rename Robot Lab checkpoints ('tacit-bc-chunk-mlp/1') are refused by sim policy.py.

## Needs the user

- Hyunggi Chang: GR00T N1.5, N1.6 and N1.7 stall at load on this box (bundles-on-qb2.md); review/publish the X-VLA
  contract patch (xvla-contract.patch); agree the contract (681.1) and publish it in tt-model-manager docs.
- tt-model-manager: tt model check on a robotics bundle should send /demo's request (683.4, tt-model-check.md).
