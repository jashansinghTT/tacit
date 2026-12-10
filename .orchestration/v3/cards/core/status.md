# Status: core

State: review
Updated: 2026-12-10 21:15 UTC

## Works

- On main: slices 1-4 and the bundle default (lead merged 1af337a + 14fcf0b at 20:41Z).
- **Slice 5 in review: `v3/core` 9e0f717** (handoff.md).
  - `928b0e6`: a stack that reuses an instance on another port now says so: "reused on port 20000, not 21030"
    (finding a).
  - `d0f0676`: a rollback's card names only the failed instance.
  - `9e0f717`: the hard-coded `~/tt-robotics` paths in showreel/, scripts/e2e/, tests/e2e/,
    web/e2e/v2/qa.config.ts and models/cohost-vision/build.sh (finding b, one commit).
  - Suites: backend 455 passed / 2 skipped, contract 92, web typecheck and lint (`suites-9e0f717.txt`).
  - At 21:15Z I merged main into v3/core at **1b02564**: data slice 1 and policy's --print follow-up. The merge was
    clean and touched none of core's files; data's `test_robotics_dataset.py` passes (48) in my venv. I'll run the
    full suites on 1b02564 after train's window, to keep CPU load off its chip runs.
- **Cold cycle (D30) done, 20:43-21:01Z, no guard refusal** (`evidence/core/cold-cycle.md`, `cold-cycle.txt`).
  - Cold `demo up` 4m 54s and 3m 57s.
  - `demo down` 11 s, leaving chips 0-2 free.
  - Cold `serve --stack reference` 3m 58s, exit 0.
  - Fault run: rolled back, with a card naming `llm`; `--keep-going` kept vision.
  - `stop --stack` stopped only what the stack started.
  - Passed: 679.1, 679.2, 679.3, 674.2, 674.3, 674.5, 676.2, 677.3.
  - The stack is left running from `~/.local/share/tt-robotics-v3/demo-home`, with the app on :8711. Every card was
    told at 20:43Z and 21:01Z.
- Train's `--take-chips` window has run since 21:05Z, from the demo home (no objection from me).
  - First take: vision and speech were stopped at 21:06Z and restored through the reference stack's `deploy up` in
    1m 44s.
  - My read-only check at 21:08:19Z: all nine models ready on chips 0-2, plus X-VLA, with the app on :8711.
  - The second take, of chips 0,1 (21:11-21:13Z), is done: vision and speech are back on the same chips and ports, as
    train reports. Its 2-chip training failed in tt-metal fabric placement (tt-metal 0.81.1 does not know this
    box's motherboard), which is train's to handle.
  - The third take began at 21:13Z: chips 0-3, so vision, speech, gpt-oss and X-VLA are down for ~3-6 min. I'm not
    using, serving or stopping anything on chips 0-3, not even a read-only probe, until train says the window is
    over.

## Next

1. The lead's priority (20:58Z): `jobs.run_command` keeps a failed command's stdout JSON as `job.result` (policy's,
   data's, and qa's F2 crash). Then the vision-manifest fix (lead said yes), as its own SHA with tests.
2. Serve job findings (20:41:46Z): stream tt's progress into the job log; add `/v1` to the endpoint only for
   models that serve the OpenAI API (676.UI). Then qa's CLI-side F4-F7 nits (ragged `--help` line breaks), my call.
3. Whatever else the lead routes to core.

## Blockers

None.

## For the lead

- After 9e0f717 the next `demo up` in the demo home rebuilds the vision image (~1 min), because build.sh is one of
  its inputs. The running stack is not touched.
- `msg.sh` started cli, data, policy and train in tmux when the cycle notices reached them.
- Docs that still name `~/tt-robotics` (outside finding b's list) are listed in the slice 4 evidence.

## Needs the user

- tt-cli: `tt model list`/`tt serve` probe with tt-smi without a timeout (draft in `tickets/tt-cli-smi-timeout.md`).
- tt-cohost's owner: a co-host can wedge under bursts of concurrent requests (`evidence/core/vision-cohost-hang.md`).
- tt-model's owner: the gpt-oss package's docker healthcheck probes :8000 inside the container, while serve/deploy
  move the server to the instance's port, so docker shows "unhealthy" while it serves (`evidence/core/cold-cycle.md`).
