# Status: app
State: running
Updated: 2026-11-30T17:29:59+00:00

## Works
- Slices 1 and 2 merged into main (77a1fb3, 32dd9a1).
- Lead items 1+2 ready to merge at **19b042b** (2 commits on 32dd9a1):
  - TACIT_FAULT=<kind>[,...] (DECISIONS 17): read at app start (jobs.read_fault_env), jobs of those kinds fail
    as they start their first stage (in their own code or thread, so real failure paths run), card cause
    "injected fault (TACIT_FAULT)"; jobs without stages fail before their work. In jobs.py, so robot jobs get it.
  - steps.robot_state: pipeline_state raising → every robot step failed, summary "Robot state unavailable: …",
    HTTP 200; a malformed robot step fails alone.
  - Found on the way: cancelling during the transcode left ffmpeg running and a .part.mp4; now killed and removed.
  - docs/API.md v2 updated. Tests: backend 98 passed (+8), sim 37 passed + 2 skipped.

## Next
3. tacit vision build with pinned member revisions (vggt 5904b641, hamer 843986ed, gaze-lle d833eaf3,
   rf-detr 4d1ac7a8), output $TACIT_HOME/build/cohost-vision.
4. deploy/release.sh (DECISIONS 15): web build with Node 24, release commit on top of main with web/dist
   force-added, local tag v2.0.0b1, never push; report the sha.
Then slice 3 (recipes/status/up/down, contract fixtures) and the CLI framework (client, follower, jobs/logs/cancel).

## Blockers
None.

## For the lead
- Merge 19b042b by sha (qa's fault switch). The branch keeps moving with items 3-4.

## Needs the user
