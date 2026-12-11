# Status: ui

State: done
Updated: 2026-12-10 23:50 UTC

## Works

- 23:50 UTC: qa's final-pass window is over (23:41-23:50Z); the demo stack is back on chips 0-2 from the demo home (2.1.0b1), :8711 up. Nothing of mine ran in it; nothing to do (card done).
- 23:45 UTC: card done (lead 23:37, 23:40). Every `*.UI` row in ACCEPTANCE is PASS; release v2.1.0b1 (`1e4a07f`) carries
  the pages; last merge of this branch `cdbb34e` (685.UI). handoff.md is current: what a person gets, the evidence index,
  and the Follow-ups (take chips designed and built on `93d3e6b`, not for merge per D35; "Cannot run in this scene" for
  exit 7 once the job keeps an exit code). My :8740 scratch backend is stopped; nothing of mine runs.
- Take chips' gate on `93d3e6b` for the record: typecheck, lint clean; vitest 106/106; build clean; full mock smoke
  168/168 alone (23:38-23:44 UTC); real read-only look 23:38 (`evidence/ui/take-chips/`).

### Earlier

- 23:39 UTC: lead 23:37: release cut (v2.1.0b1) with my pages; card complete unless a fix is in progress. In progress:
  Train "take chips" (`93d3e6b`, `evidence/ui/take-chips/README.md`): the choice, the warning of what stops and that it
  comes back, the run's `taken`; while POST /train lacks `take_chips` the page names the command (D21) and starts
  nothing. Mock: Train 9/9, unit 106/106; real (read-only, 23:38): warning names xvla-base-p150, line shown, Start
  disabled, nothing posted. Full mock smoke running; then I offer it to the lead or set done if parked.
- 23:33 UTC: every UI row in ACCEPTANCE reads PASS. Next slice (card: Train's "take chips" with a plain warning): building
  the page side on the mock; asked the lead for `take_chips` on POST /train (train's API lacks it), D21 line until then.
- 23:32 UTC: 685.UI merged (main `cdbb34e`; release version 2.1.0b1 at `2e3d9d5`). Main merged into v3/ui. Reading the card for what is left.
- 23:25 UTC: was in review at `4955300`, merged as `cdbb34e`: (worktree parked; handoff.md; `evidence/ui/sim-685/README.md`): 685.UI on
  main's real API: X-VLA's Sim tab gives train's exit-7 card with its reasons (nothing ran, /info only); train's CPU
  reference server opened by its URL: 2 episodes (540/540 steps, 108 queries, ~1 ms round trip, video) and 2 with the
  task check ("2 of 2"), light and dark, no console errors. Gate: typecheck, lint clean; vitest 104/104; build clean;
  mock smoke 166/166 (on `f6ab6fa`, same web); real models.spec 1/1, axe four routes light+dark 8/8 (23:24).
- 23:03 UTC: mock smoke on `f6ab6fa` 166/166 (alone, 22:57-23:03). Waiting, off the real API: qa's chips 0-2 window (from
  22:56, up to 30 min); then train starts its CPU reference server on :21053 and I run the Sim pass (X-VLA's exit 7,
  2 episodes and 2 with --task-check on the reference server).
- 22:57 UTC: (3) built on the mock (`f6ab6fa`): the Sim tab reads train's served loop (7f0e3cc: numbers-only metrics,
  each episode from `runs`, train's smoke-test note, seconds per episode and the task check in the form); a policy
  server tt did not start opens by its URL (Models → /models/<url>: Spec, Check, Bench, Sim against the URL). vitest
  104/104, model + models browser tests 25/25. Real pass waits: qa holds chip 3 (to 23:08) then chips 0-2 (docs' cold
  pass, up to 30 min), and every page polls status; asked train for its CPU reference server (:21053) after that.
- 22:47 UTC: (2) done in my chip-3 window (lead 22:28Z, used 22:44:54-22:47:12; every card told before and after) on the
  reference app :8711 (`evidence/ui/slot-2244/README.md`): Stop X-VLA from Models; cart-pole on chip 3 from Train (30
  iterations, 38 s, reward 261.5, curve, checkpoint), CPU playback (0/64 at 30 iterations, video); Serve X-VLA back
  from Models (live checklist, "Ready … :20000" in 23 s); Bench alone and one bounded Bench --load side by side (quiet
  p95 114.6 ms vs loaded 1334.3 ms, 0 errors). X-VLA back on chip 3, :20000, ready. 680.UI (1 chip), 684.UI and
  676.UI's live log/ready shown on the box. Next: (3) the Sim tab's served loop (train's 7f0e3cc on main).
- 22:21 UTC: (2) ready for the slot: the pass (`/tmp/v3-ui-look/slot-chip.mjs`: stop the chip's holder from Models,
  cart-pole on the chip from Train, serve X-VLA back from Models, Bench quiet + loaded) rehearsed end to end on the
  mock; tt_rsl_rl's chip component installed in my scratch home ahead (`train --setup`, 3 s, no chip). Mock-served
  bundles now named as tt names them (`xvla-base-p150`, `1e6c9b6`). Asking the lead for chip 3, 15 min, after 22:42Z.
- 22:14 UTC: (1) merged into main as `f697b1b` (exactly `8d949ec`); lead's gate and mock browser pass green. Main merged.
  Next (2): a chip run from the Train page and a loaded Bench in a one-chip slot after docs' chip-3 slot (22:32-22:42Z);
  I ask the lead after 22:42 with the chip and the length. Preparing the pass on the mock meanwhile.
- 22:10 UTC: core's chip-3 window (22:10-22:30Z, 676.UI from the reference app's Models page): I keep off chip 3 until
  core says "X-VLA back on :20000"; my :8740 is idle (no requests to :20000 since 22:08). The lead's gate is running in
  my worktree (mock, port 5799): worktree untouched. Offered core to fix the page side of 676.UI if its pass finds one.
- 22:07 UTC: was in review at `8d949ec`, merged as `f697b1b`: (worktree parked; handoff.md; `evidence/ui/686-ui-does-not-fit.md`): a dataset
  that does not fit reads "Does not fit <policy>" with its report and data's suggestions, on main's real API
  (`2edb86c`, core `23e769f`; specs on disk, no chip); a failed check shows its CheckResult again. Found on the real run
  and fixed: the page kept the failure event's empty result (`5bf76a3`); Retry left out of the suggestions (`8d949ec`).
  Gate: typecheck, lint clean; vitest 102/102; build clean; mock smoke 165/165 alone (22:01-22:07); real models.spec
  1/1, axe four routes light+dark 8/8 (22:07). Train noted my window reads as no effect (21:57).
- 21:50 UTC: (1) built on the mock, waiting for core's `23e769f` on main for the real pass: a dataset that does not fit
  now reads "Does not fit <policy>" (JobView takes a verdict), with the fields, what does not fit and the card's
  suggestions (`--map`, the spec) instead of "Failed … The job did not finish" (`0a9cd6d`); the mock keeps a failed
  command's result as core's runner will, with a switch for today's `{}` so qa F2's path stays tested (`47164fa`).
  vitest 99/99; Datasets + model page browser tests green; dark-mode contrast fixed on the tables.
- 21:45 UTC: step 2 merged into main as `89bec1f` (exactly `2e34ed9`); lead's gate and browser pass green; ACCEPTANCE
  680.UI (CPU), 682.UI, 683.UI, 686.UI PASS; 684.UI waits for a loaded bench on the box, 685.UI for train slice 2.
  Main merged into v3/ui. Next (lead 21:45): a validate that does not fit shows its fields table (core `23e769f`).
- 21:41 UTC: train's window is over (21:40Z): demo stack and X-VLA back on the same chips and ports; chips 0-3 free for
  read-only use again. I had missed train's window messages (21:05-21:36): my :8740 touched chips 0-3 read-only during
  it (21:12 one X-VLA Check refused before /predict; 21:30 two dataset validates reading X-VLA's /info; status health
  polling, 560 GETs to 21000-21020 between 21:12 and 21:37). Nothing served, stopped or predicted. Told train and the
  lead with the times; I re-read the inbox right before any run against the real API from now on.
- Was in review at `2e34ed9`, merged as `89bec1f`: (21:37 UTC; worktree parked on it; handoff.md, `evidence/ui/step2-verification.md`).
  Step 2 plus qa F2-F5, data's shapes and the first of step 3, all on main's real API (:8740, scratch home):
  - Train (`680-ui-human.md`): cart-pole trained from the page on the CPU, live log, curve, checkpoint, playback 64/64
    with the video from `video_url`.
  - qa F2-F5 (`qa-f2-f5-ui.md`): a wrong observation names each field, nothing sent, no crash (`6fd0f2f`); Sim names
    only what runs today; Check copy for a reduced contract; Robotics header/footer count what status runs, endpoint
    without `$` (`cded7e3`); stack descriptions' backticks (`0077bb4`).
  - Datasets on data's shapes (`686-ui-human.md`): validate against the served X-VLA and a spec on disk, field errors
    named, convert, validate the copy, a 409 that says what to do, fine-tuning not available with why (`55647d2`,
    `c7e1148`, `2e34ed9`).
  - Stacks: instance state, holder and why; Stop only for what a stack started; the catalog marks a running co-host
    bundle and holds Serve until status answers (`0077bb4`, `b90271d`).
- Gate on `2e34ed9`: typecheck, lint clean; vitest 97/97; build clean; mock smoke 163/163 (alone, 21:31-21:36 UTC);
  real :8740 (main `ca388cb`): models.spec 1/1, axe four routes light+dark 8/8.
- Step 1 on main (`a729af3`). :8740 = main `ca388cb` from main's venv, scratch home `/tmp/ui-main-home.Pf2S`, my build.

## Next

Nothing on this card. Follow-ups are in handoff.md.

## Blockers

None.

## For the lead

- Card done; handoff.md has the Follow-ups. `93d3e6b` on `v3/ui` is the take-chips page side: not for merge (D35).

## Needs the user

Nothing.
