# Status: app
State: running
Updated: 2026-11-30T17:25:41+00:00

## Works
- Slices 1 and 2 merged into main (77a1fb3, 32dd9a1). v2/app fast-forwarded to main.

## Next (lead's list, in order)
1. TACIT_FAULT test switch in jobs.py (DECISIONS 17; qa waits on it).
2. steps.robot_state: robot pipeline_state errors → robot steps failed with the cause, no 500.
3. tacit vision build with pinned member revisions (vggt 5904b641, hamer 843986ed, gaze-lle d833eaf3, rf-detr 4d1ac7a8).
4. deploy/release.sh (DECISIONS 15), then report its sha.
Then slice 3 (recipes/status/up/down) and the CLI framework (client, follower, jobs/logs/cancel).

## Blockers
None.

## For the lead

## Needs the user
