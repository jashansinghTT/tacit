# Status: ui

State: running
Updated: 2026-12-10 20:09 UTC

## Works

- 20:09 UTC: acting on train's 20:06 message (its built shapes, f1b34a7): the player reads SimResult.video_url,
  metrics rows count iterations from 1 (episode_length may be null), POST /train and /sim answer {job} only. Small
  commit on top of 552d0ba, then review again at the new SHA.

- Step 2 ready for review at **`552d0ba`** (handoff.md; main merged: core 1-3, policy 1): the model page (on main
  since step 1; Spec and Check now real on X-VLA), Train `47309f2` and Datasets `02452e1` on mocks with D21 lines on
  main. Gate: typecheck, lint clean; vitest 94/94; mock smoke 160/160 (alone); real :8740: Spec + Check on X-VLA
  (`682-683-ui-real.txt`, the copied curl works), axe `/train` and `/datasets` light+dark 4/4.
- Step 1 on main (`a729af3`): 675.UI PASS, 676.UI confirmation + command, 677.UI up to Stop's confirmation.

## Next

After review: 676.UI's live log and ready state when policy re-serves X-VLA from :8740 (~20:28Z); each page on the
real API as train's and data's endpoints merge, with their human passes; optional Chip and Port fields in the Serve
dialog if policy asks.

## Blockers

None. In review.

## For the lead

- Review step 2 at `552d0ba` (handoff.md, `evidence/ui/step2-verification.md`).
- Proposals for data, train and core: `evidence/ui/proposal-apis.md`.
- A real Bench needs a window on policy's model; :8740 stays up for policy's 676.UI serve at ~20:28Z.

## Needs the user

Nothing.
