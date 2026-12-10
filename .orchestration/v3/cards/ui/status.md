# Status: ui

State: review
Updated: 2026-12-10 20:42 UTC

## Works

- 20:42 UTC: lead's 20:41 message read. D30: nothing of mine measures or relies on chips 0-2 until core says the
  demo stack is back. Main `7c14c34` merged (`ce9f92b`, no `web/` change); :8740 restarted on it. Step 2's review SHA
  stays **`362babe`** (lead to gate a detached checkout of it); step 3 starts on top.
- **Step 2 ready for review at `362babe`** (handoff.md; main `1af337a` merged: core 1-4, policy 1, train 1; `web/`
  only). Train and checkpoint playback **real on main's API**: cart-pole trained from the page on the CPU (every chip
  held), live log, curve from `/train/runs/{id}/metrics`, checkpoint, playback 64/64 with the video from `video_url`
  (`evidence/ui/680-ui-human.md`). Spec, Check, Bench used on X-VLA through main's API (me 19:59, policy 20:18). Sim's
  policy loop is 501 on main: one line naming the command. Datasets on the mock with D21 lines on main.
- Since train's 20:06 message: `893b12b` train's built shapes; `3237df9` mock job commands without `--json` (core's
  `job.cli`, CONTRACT 3); `afa6973` install note; `18a7e34` a11y label in name (found by axe on the real run page).
- Gate on `362babe`: typecheck, lint clean; vitest 95/95; build clean; mock smoke 160/160 (alone, 20:34-20:39 UTC);
  real :8740 (main `1af337a`): models.spec 1/1, axe `/`, `/train`, `/datasets`, `/skills` light+dark 8/8, the real
  run with playback and X-VLA's Sim tab axe-clean light+dark (`step2-verification.md`).
- Step 1 on main (`a729af3`): 675.UI PASS, 676.UI command and ready state (live log waits on core), 677.UI up to
  Stop's confirmation.
- :8740 = main `7c14c34` (since 20:41) from main's venv, scratch home `/tmp/ui-main-home.Pf2S`, my build of `362babe`; X-VLA on chip
  3 at :20000 (policy's serve, 20:17).

## Next

Step 3, now, on top of `362babe` (the lead gates a detached checkout of `362babe`): core slice 4's
`GET /stacks` per-instance state, holder and why in the Stacks section (it renders core's real stacks on main already)
and `bundle` on status rows so the catalog marks a running co-host bundle instead of offering Serve; Datasets on the
real API when data's endpoints merge; a chip run from the Train page when a chip is free.

## Blockers

None. In review.

## For the lead

- Review step 2 at `362babe` (handoff.md, `evidence/ui/step2-verification.md`, `evidence/ui/680-ui-human.md`):
  I keep committing on top, so gate a detached checkout of `362babe` and merge that SHA.
- For core (from policy's serve, confirmed in the data): the serve result's endpoint is `…:20000/v1` and role null
  for X-VLA while `/status` says `…:20000`, policy; the serve job's log is only "Done".
- Data's ValidationReport and ConvertResult shapes are still asked (`evidence/ui/proposal-apis.md`).

## Needs the user

Nothing.
