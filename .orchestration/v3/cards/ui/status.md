# Status: ui

State: review
Updated: 2026-12-10 19:20 UTC

## Works

- Step 1 ready for merge at **`90f2028`** (handoff.md): Models on main's real API (catalog = the API row by row,
  verified marking, tt's command; Serve dialog, unverified confirmation, core's real refusals with their next step;
  sections main lacks show one line naming their command, D21). Main merged (`72fa5c4`), main's strings kept.
- Gate on `90f2028`: typecheck, lint, build clean; vitest 81/81; mock smoke 142/142 (19:14-19:19 UTC); against main's
  backend on :8740: catalog test 1/1, axe `/` and `/skills` light+dark 4/4. Human pass `evidence/ui/675-ui-human.md`
  (675.UI PASS; 676.UI confirmation + command PASS; live log + ready state on the mock only).
- Also on the branch (step 2, mocks): `/models/:name` with Overview, Spec, Check, Bench, Sim (`0a7ef39`).
- Parked: the Train page (step 2) on the local branch `v3/ui-wip`, to bring back after the merge.

## Next

After the merge: bring back `v3/ui-wip`, finish Train (chips, tasks, start, live run, reward chart, checkpoint,
playback) and Datasets on mocks; then the real API as policy's and train's endpoints merge, with their human passes.

## Blockers

None. In review.

## For the lead

- Review step 1 at `90f2028` (handoff.md). The :8740 app (main's backend, my web) is up for your look.
- 676.UI's live log and ready state need a real serve: a window on a free chip, or the owner pressing Serve once.
- For core: `GET /api/robotics/stacks`. For train: `SimResult.video` as a URL, and `GET /train/runs/{id}/metrics`
  (metrics.csv rows) for the reward chart.

## Needs the user

Nothing.
