# Status: app
State: running
Updated: 2026-11-30T18:38:32+00:00

## Works
- Merged into main: slices 1-5, optional groups and preview (a38a649). Release v2.0.0b1 = fc51e7e (on a38a649).
- On v2/app (not yet merged): slice 6 (d8dcecf, da8c2a6: names, consent, require_consent 409, /api/box host_load +
  sysfs devices + served_by/serve_command); merged main with robot M1 (3ecdf72; API.md sections kept both);
  grammar test checks the robot verbs for real (907cd5f); GRAMMAR has the robot CLI's real flags (87ad4ed);
  `tacit run <video|skill> [--preset]` (skill → task check → dataset → train → eval, each stage's command shown;
  stops with a card when the scripted expert fails the task check). NOT_YET in the CONTRACT 4 name test is empty.
- Tests: backend 166 + 1 skipped, contract 46, sim 106 + 6 skipped.
- Running now: real `tacit run sk_440d1459 --preset quick` on :18711 (CPU only; the skill is already processed,
  so no model calls during the hardware windows).

## Next
- Finish the real run's evidence, commit `tacit run`, put the slice in review.
- Then slice 7 (degraded mode fast) and docs (slice 9).

## Blockers
None.

## For the lead
- My stuck tt-smi (pid 2680859, D state, SIGKILL pending since 18:26Z) — see the 18:26 message.
- CONTRACT 2b wording: `expert` stays an object {id, name, title}; PATCH takes a name string.

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
