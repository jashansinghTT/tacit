# Status: ui

State: running
Updated: 2026-12-10 19:47 UTC

## Works

- Step 1 ready for merge at **`e628682`** (handoff.md), main merged at `1da4060` (core slices 1-3): Models on main's
  real API: the catalog (= the API row by row, verified marking, tt's command), Running (= core's status, health with
  why, free chips), Logs (real container log), Stop (a member stops with its co-host; asks first), Serve (dialog,
  unverified confirmation, core's real refusals with their next step); Stacks shows one D21 line (no endpoint yet).
- Gate on `e628682`: typecheck, lint clean; vitest 81/81; mock smoke 142/142 (19:39-19:44, run alone); against main's
  backend on :8740: Models real test 1/1, axe `/` and `/skills` light+dark 4/4 (19:44).
- Human passes: `evidence/ui/675-ui-human.md` (675.UI PASS; 676.UI confirmation + command PASS) and
  `evidence/ui/677-ui-human.md` (677.UI PASS up to Stop's confirmation; the running models are core's).
- Also on the branch (step 2, mocks): `/models/:name` (`0a7ef39`). Parked: Train on the local branch `v3/ui-wip`.

## Next

After the merge: bring back `v3/ui-wip` (Train), Datasets; policy's and train's endpoints as they merge.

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
