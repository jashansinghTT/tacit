# Status: core

State: running
Updated: 2026-12-10 20:53 UTC

## Works

- On main: slices 1-4 and the bundle default (lead merged 1af337a + 14fcf0b at 20:41Z); main merged into v3/core.
- `928b0e6`: a stack that reuses an instance on another port says "reused on port 20000, not 21030" (lead's
  finding a; row, status --stack, GET /stacks; test).
- **Cold cycle (D30) running since 20:43Z**, home `~/.local/share/tt-robotics-v3/demo-home`; evidence
  `evidence/core/cold-cycle.md` (table) and `cold-cycle.txt` (log). Every card was told at 20:43Z. No guard refused
  anything.
  - **Stops**: vision, speech and llm stopped clean through `tt robotics stop` (20:44:57-20:45:24Z).
  - **679.1** cold `demo up`: **4m 54s**, exit 0, all nine models ready, app at :8711.
  - **679.3**: a second `demo up` says already running.
  - **679.2** `demo down`: 11 s; no demo containers or app left; chips 0-2 free.
  - **674.3** fault stack: the rollback works (exit 1, chips 0-2 free). Its card named a rolled-back instance as
    failed; fixed in `d0f0676` with a test, and re-run. `--keep-going` keeps vision and stops llm.
  - **674.5 / 677.3** `stop --stack`: stopped only what the stack started; X-VLA kept running.
  - Now (20:53Z): a cold `serve --stack reference` (674.2, 676.2), then `stop --stack reference`, then the final
    `demo up`, left running.
- Train's take-chips questions answered (`evidence/core/answer-train-take-chips.md`).

## Next

1. Cold cycle: cold `demo up` (timed) → fault-injected `serve --stack` (rollback, `--keep-going`) → `stop --stack`
   and `demo down` with docker ps and the chip holders → `demo up` again, left running → tell every card.
2. Lead's finding b (679.6 leftovers): the hard-coded paths in showreel/, scripts/e2e/, tests/e2e/,
   web/e2e/v2/qa.config.ts and models/cohost-vision/build.sh, in one commit. This comes after the cycle, because
   build.sh is part of the vision image's inputs.

## Blockers

None.

## For the lead

- Proposed fix, waiting for the lead's yes (not started): the vision co-host's stop target and its restore read the
  manifest from `$TT_ROBOTICS_HOME/build` only (only `~/.tacit` has it), so from another home tt is handed
  `tacit/cohost-vision` and refuses it. The fix: also look in `~/.tt-robotics` and `~/.tacit`, matching the
  container's label. It can go on top of 53a21ab or into the next slice.
- Hard-coded `~/tt-robotics` paths and references to the removed scripts outside my scope: listed in handoff.md.
- Cold-cycle plan in handoff.md.

## Needs the user

- tt-cli: `tt model list`/`tt serve` probe with tt-smi without a timeout (draft in `tickets/tt-cli-smi-timeout.md`).
- tt-cohost's owner: a co-host can wedge under bursts of concurrent requests (`evidence/core/vision-cohost-hang.md`).
