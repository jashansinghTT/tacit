# Status: ui

State: running
Updated: 2026-12-10 19:58 UTC

## Works

- Step 1 merged into main (`a729af3`). `v3/ui` = main + step 2.
- Step 2 on mocks (their endpoints are not on main; D21 lines there):
  - Train `47309f2`: chips and holders, train's tasks, start (CPU or free chips; train's chips_busy refusal), live log,
    runs with reward curve (real metrics.csv curves in the mock), checkpoint, playback with its task check.
  - Datasets `02452e1`: validate a LeRobot dataset or ROS 2 bag against a running policy's spec field by field,
    convert, validate the copy; fine-tuning "not available". Shapes proposed to data via the lead
    (`evidence/ui/proposal-apis.md`, also train's video URL and metrics endpoint, core's stacks and bundle field).
  - vitest 94 (train mock 7, datasets mock 6); e2e train.spec 7/7, datasets.spec 7/7, axe light/dark on both pages.

## Next

Slice gate: full mock smoke alone, the real :8740 (current main) with /train and /datasets showing their D21 lines
and axe there, mock walk-through for 680.UI/686.UI (no real endpoints yet), verification report, review.

## Blockers

None. In review.

## For the lead

- Review step 1 at `e628682` (handoff.md). :8740 (main's backend at `64756e2` with my web) is up for your look.
- A second Playwright run in this worktree at 19:31:55 (port 5788) overlapped mine: two runs share web/test-results.
  My gate runs above were made alone afterwards.
- 676.UI live log and ready state need a real serve, 677.UI a real stop: both on chips I do not own (a window, or
  the owner pressing the button once while I watch).
- For core: `GET /api/robotics/stacks`; status rows of a co-host's members carry the member's model name, so the
  catalog cannot tell that the co-host bundle (speech) runs; a `bundle` field on the row would let it say so.
- For train: `SimResult.video` as a URL, and `GET /train/runs/{id}/metrics` for the reward chart.

## Needs the user

Nothing.
