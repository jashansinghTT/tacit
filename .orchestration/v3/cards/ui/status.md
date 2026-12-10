# Status: ui

State: running
Updated: 2026-12-10 19:07 UTC

## Works

- Step 1 (IA approved, v3 D21) on `v3/ui`, merged with main (core slice 1) at `7e81672`; since then:
  `f25e76b` reference-app commands as `tt robotics demo …` (core's renderer); `a62638c` the lead's three review
  points: mock = tt's real catalog on this box (every changh95 bundle verified, RLDX rows, one invented unverified
  row), tables fit from 1280 px, sections whose endpoint is not on main show one plain line naming the command.
- Step 2 started: `0a7ef39` `/models/:name` (Overview; Spec, Check, Bench, Sim for a policy) on policy's built
  shapes, mock from the bundles' recorded /info and the CPU reference server. vitest 81/81; e2e model.spec 9/9 and
  models.spec 11/11 incl. axe light and dark.

## Next

1. Step 1 merge gate, on `3a756ac` (main merged in at `72fa5c4`, main's strings kept): full mock smoke (running),
   then against main's backend on :8740 (`~/tacit/.venv`, scratch home, my web/dist): models.spec, axe on `/` and
   `/skills`, the human pass (`675-ui-human.md`: list on the real API; Serve: the dialog and core's real refusals,
   no real serve: POST /serve would start a model on a chip I do not own). Then State: review.
2. Step 2 on mocks: Train (train's built shapes), Datasets.

## Blockers

None.

## For the lead

- IA approved (D21), thanks. The three review points are in `a62638c`; I ask for review again when the Models list
  has run against a real backend and the human pass is written.
- For core (CONTRACT 3): **GET `/api/robotics/stacks`** is still needed for the Stacks section (until then it shows
  one line naming `tt robotics serve --stack FILE`).

## Needs the user

Nothing.
