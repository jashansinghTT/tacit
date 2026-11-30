# Status: app
State: running
Updated: 2026-11-30T18:12:48+00:00

## Works
- Merged into main: slices 1-3 (8c61b69). Release v2.0.0b1 = 04c9a97 (after slice 3).
- **Ready to merge: v2/app at 3a84d1c** (5 commits): trimesh dev dep; CLI client (DECISIONS 19 lookup, failure cards,
  job follower); app verbs skill ingest|list|show|process|verify, jobs, logs, cancel, audit, lesson, open;
  tacit setup with assets.lock.json (models and samples pinned by sha256, resume, cut, credits); up runs setup when
  needed. See handoff.md.
- Real models: CLI ingest → ready skill in 2 m 43 s; real setup 155 MB in 29 s (evidence/app/slice4-setup.md,
  slice5-verbs.md).
- Tests: backend 121, contract 31, sim 37 + 2 skipped.

## Next
- Slice 6: expert/consent on skills (PATCH), export gate 409, lesson trainee, /api/box devices + host_load +
  served_by/serve_command; then slice 7 (degraded mode fast), /api/pipeline serve steps from the board,
  `tacit run` once robot's API is on main, docs.

## Blockers
None.

## For the lead
- Merge v2/app at 3a84d1c; then re-run deploy/release.sh --force if the cli pin should include setup and the verbs.
- robot can now import its client helpers from tacit.cli.client (handoff.md).
- Still open from slice 3: optional recipe groups (a stuck GR00T blocks `tacit up` on the default recipe).

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
