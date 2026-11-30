# Status: app
State: running
Updated: 2026-11-30T18:51:01+00:00

## Works
- Merged into main: slices 1-6 (slice 6 as 4d2b4cf), optional groups and preview. Release v2.0.0b1 = fc51e7e (on a38a649).
- **Ready to merge: v2/app at 1d2412f** (5 commits; slice 6 is already merged as 4d2b4cf): grammar test checks robot verbs for real,
  GRAMMAR has the robot CLI's flags, `tacit run`, slice 7 (degraded mode fast). See handoff.md.
- Real: `tacit run` end to end on the CPU, test-id 50/50 [92.9, 100]; degraded processing of a 38 s clip 22 s (was 238 s).
- Tests: backend 170 + 1 skipped, contract 46, sim 106 + 6 skipped.

## Next
- After merge: deploy/release.sh --force and send the sha.
- Slice 8 on the real box when the lead gives a window (tacit up/down reuse, a cold restart of one group); slice 9
  docs (README/OVERVIEW quick start: tt launch tacit; tacit up for development).

## Blockers
None.

## For the lead
- CONTRACT 2b wording: `expert` stays an object {id, name, title}; PATCH takes a name string.
- The stuck tt-smi from 18:26 is gone (18:38).

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
