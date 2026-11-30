# Status: app
State: running
Updated: 2026-11-30T18:23:23+00:00

## Works
- Merged into main: slices 1-5 (84b80f7). Release v2.0.0b1 = 04c9a97 (predates the ui merge; remake pending).
- **Ready to merge: v2/app at 4e4cea6** (3 commits on 84b80f7): optional groups (DECISIONS 22) with regenerated
  contract files + status_degraded.json; /api/pipeline serve steps from the cached board; POST /api/pipeline/preview
  (DECISIONS 25) via commands.GRAMMAR. See handoff.md.
- Real box on :18711: tacit up on the default recipe finishes with GR00T booting (optional), status ready+degraded,
  serve steps from the board, preview renders, down stops only the app (evidence/app/optional-groups.md).
- Tests: backend 125, contract 37, sim 37 + 2 skipped.

## Next
- After this merge: deploy/release.sh --force, send the sha.
- Slice 6: expert/consent on skills (PATCH), export gate 409, lesson trainee, /api/box devices + host_load +
  served_by/serve_command. Slice 7: degraded mode fast. `tacit run` once robot's API is on main.

## Blockers
None.

## For the lead
- Merge 4e4cea6, then I remake the release (held back so it carries optional GR00T).
- status_down.json reads degraded: true (gr00t absent) per the contract's literal rule; say if you want degraded only
  when the required groups are ready.

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
