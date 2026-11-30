# Status: app
State: running
Updated: 2026-11-30T17:55:59+00:00

## Works
- Merged into main: slice 1, slice 2, TACIT_FAULT + robot-state guard.
- **Ready to merge: v2/app at b0e07c4** (6 commits): slice 3 (tacit recipes/status/up/down, board states, state.json
  provenance, contract fixtures tests/contract/{recipes,status_up,status_down}.json), tacit vision build (pinned
  members), deploy/release.sh, tt-style CLI output, the setup-step fix. See handoff.md.
- Lead's notes (17:43): setup step done only with models + required samples; the running vision group is
  recognised by container name from any TACIT_HOME and reported as reused, never rebuilt.
- Real box, reuse only: status matches reality; up reuses groups and starts the app; down stops only the app;
  same containers before and after (evidence/app/slice3-up-down.md).
- Release v2.0.0b1 = cbc18b4 (main 46a941a); re-run after this merges so it contains tacit up/down.
- Tests: contract 30, backend 105, sim 37 + 2 skipped.

## Next
- After review: CLI framework for pipeline verbs (HTTP client with DECISIONS 19 URL order, job follower, jobs, logs
  [--follow], cancel, skill ingest|list|show|process|verify, audit run, open, status merge), slice 4 (setup and
  assets.lock.json), /api/pipeline serve steps from the board, consent/expert/box telemetry (slice 6).

## Blockers
None.

## For the lead
- Proposal (needs a decision): `optional = true` recipe groups, so a stuck GR00T does not stop `tacit up` from
  starting the app. Details in handoff.md "Open points".

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
