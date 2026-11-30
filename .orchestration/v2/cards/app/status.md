# Status: app
State: running
Updated: 2026-11-30T17:38:48+00:00

## Works
- Merged into main: slice 1 (77a1fb3), slice 2 (32dd9a1), TACIT_FAULT + robot-state guard (89a3e98).
- On v2/app since main (3 commits, ready to merge at **37480f2**):
  - Lead item 3: `tacit vision build` — the default recipe pins the four members (vggt 5904b641, hamer 843986ed,
    gaze-lle d833eaf3, rf-detr 4d1ac7a8, with their image tags); pulls only missing ones with
    `tt-model pull <bundle>@<rev>` via TACIT_TT_MODEL (refuses a tt-model without tt_kernel.cohost), runs the
    packaged build.sh with OUT=$TACIT_HOME/build/cohost-vision, records inputs so a rerun is a no-op (--force
    rebuilds), failure cards with the log. On this box it reproduced the served image 003ea810f61d; second run
    "already built". Evidence: evidence/app/vision-build.md.
  - CLI output helpers in tt's style (cli/ui.py: rows, spinner on a TTY, failure cards, stderr only) and
    cli/tt_model.py (TACIT_TT_MODEL resolution, cohost check).
  - Lead item 4: deploy/release.sh (temp detached worktree, Node 24 build, release commit with web/dist, wheel
    check, local tag, never pushes). **Local release v2.0.0b1 = f2e4930905801db07495ba3147e97bdffacb18f2**
    (main 3d4f3ed + web/dist). `uv tool install "tacit @ git+file:///home/jashan/tacit@f2e4930…"` →
    `tacit 2.0.0b1 (f2e4930)`, serves the UI. Evidence: evidence/app/release.md.
- Tests: backend 104 passed, sim 37 passed + 2 skipped.

## Next
- Slice 3: `tacit recipes --json`, `tacit status --json` (board states ready/booting/absent/blocked from docker +
  health), `tacit up` (parallel serve, readiness, rollback of only what it started, state.json provenance,
  app detached with app.json), `tacit down [--keep-models]`; contract fixtures tests/contract/{recipes,status_up,status_down}.json.
- Then the CLI framework for pipeline verbs (HTTP client, job follower, jobs/logs/cancel, skill process|verify, audit run).

## Blockers
None.

## For the lead
- Merge v2/app at 37480f2 when convenient (vision build + release.sh; no API change).
- The v2.0.0b1 tag is local and built from main 3d4f3ed, which has no `tacit up` yet; after slice 3 merges,
  `deploy/release.sh --force` moves the tag to a new release commit (new sha for the cli card's pin).

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
