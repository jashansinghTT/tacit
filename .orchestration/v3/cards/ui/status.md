# Status: ui

State: running
Updated: 2026-12-10 18:53 UTC

## Works

- Step 1 (IA approved, v3 D21) on `v3/ui`, merged with main (core slice 1) at `7e81672`; since then:
  `f25e76b` reference-app commands as `tt robotics demo …` (core's renderer); `a62638c` the lead's three review
  points: mock = tt's real catalog on this box (every changh95 bundle verified, RLDX rows, one invented unverified
  row), tables fit from 1280 px, sections whose endpoint is not on main show one plain line naming the command.
- Step 2 started: `0a7ef39` `/models/:name` (Overview; Spec, Check, Bench, Sim for a policy) on policy's built
  shapes, mock from the bundles' recorded /info and the CPU reference server. vitest 81/81; e2e model.spec 9/9 and
  models.spec 11/11 incl. axe light and dark.

## Next

1. Step 1 merge gate: the worktree venv (installing; PyPI is slow) to run a real backend on :8740 with a scratch
   home; the Models list against it in a real browser, the human pass `675-ui-human.md`; then review.
2. Step 2 on mocks: Train (chips, tasks, runs, checkpoint, playback; train's built shapes), Datasets.

## Blockers

None.

## For the lead

- IA approved (D21), thanks. The three review points are in `a62638c`; I ask for review again when the Models list
  has run against a real backend and the human pass is written.
- For core (CONTRACT 3): **GET `/api/robotics/stacks`** is still needed for the Stacks section (until then it shows
  one line naming `tt robotics serve --stack FILE`).

## Needs the user

Nothing.
