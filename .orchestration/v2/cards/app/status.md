# Status: app
State: running
Updated: 2026-11-30T18:32:22+00:00

## Works
- Merged into main: slices 1-5, optional groups and preview (a38a649).
- Release v2.0.0b1 = fc51e7e46455d2478960f189da12fbbaeae05bfb (on a38a649; sent to the lead).
- **Ready to merge: v2/app at da8c2a6** (3 commits on a38a649): GRAMMAR-vs-CLI contract test (robot verbs strict
  xfail until cli/robot.py lands); slice 6: expert/trainee names, consent {motion_data, video, by, at} + v1 keys,
  require_consent → 409, skill ingest --expert/--consent, skill consent; /api/box host_load, devices (sysfs), served_by,
  serve_command. See handoff.md.
- Tests: backend 133, contract 40 + 6 xfailed, sim 37 + 2 skipped. Live: evidence/app/slice6-box-people.md.

## Next
- Slice 7 (degraded mode fast), `tacit run` once robot's API is on main, docs quick start (slice 9), release after merges.

## Blockers
None.

## For the lead
- A tt-smi I started (pid 2680859, from one `tt device status --json` call) is stuck in D state holding
  /dev/tenstorrent/0-2, SIGKILL pending since 18:26Z (like the stray tt-flash). Chip 3's owner should know before
  restarting GR00T. The app never calls `tt device status` (devices from sysfs only).
- CONTRACT 2b wording: `expert` stays an object {id, name, title} (both UIs read expert.name); PATCH takes a name string.

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
