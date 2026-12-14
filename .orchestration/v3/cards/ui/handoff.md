# Handoff: ui (v3), done

## Round 2 (U6): merged (lead 20:09 UTC: exactly `6f928a1dbc10d817c45b3d88824e0ecd9d3c0156` as `cb005eb7`)

The lead's gate: typecheck, lint, vitest 108, build, mock smoke 172/172; a real-browser pass light and dark on main +
ui (the no-free-chip line, Serve's refusal with four holders and Stop, Serve disabled, 0 console errors, 0 writes).
U6: PASS. The two layout-shift items are in STATUS as follow-ups (lead).

`v3/ui` = main `ab15e61` merged + round 2's commits: `04f85da`, `28931d5`, `a19db77`, `c8a8ae0`, `da4c689`, `7e5d397`,
`d9b58a7`, `76d16d6`, `a5082d5`, `0585390`, `26bba2e` (and `ea981f3`, which takes the not-merged take-chips commit off
the branch, D35). Only `web/` changes.

What a person gets:
- **Serve dialog**: before Start, core's preflight: "It will use chip 3, port 20000: free now, chosen because nothing
  else was asked for" (and when core passes `--device-id`, why), or the refusal: the cause, "Nothing starts until one
  is free", each holder (chip, name, model, or a process by its pid) with the command that frees it and a Stop that
  opens the Stop dialog over the Serve dialog and asks again after it; a training run points to Train; a process or
  container tt did not start is named without a Stop. The subtitle says what a refused serve needs. Serve stays
  disabled while the preflight is read or refuses; a chip taken between the preflight and Start shows core's 409 in
  the preflight's place. Hovering or focusing a Serve for 150 ms reads its preflight ahead.
- **Models with no free chip**: "Every chip is in use; stop one to serve another: chip 0: vision Stop · …", from
  train's `/chips` so a run or a foreign process is named too, Stop only for what tt served.
- **"New here? Three things to try"** on Models: `GET /first`'s three commands, only while `newcomer` (onboard's
  rule: nothing runs, or only the reference stack).
- **Any merge order**: the pages read the backend's `/openapi.json` once and ask for the preflight or `/first` only
  when it lists them (no 404 in the console; without them the pages are as before).
- Skills' empty-page example in the short form `tt robotics demo ingest <video>` (D45).
- Mock: core's preflight ported (wording, picks from 20000, card actions), `/first` in onboard's shape, switches
  `tt-robotics.mock.foreign=3` (a process takes chip 3 when it frees), `round2=absent`, `robotics=reference`.

Gates at `6f928a1`: typecheck, lint, unit 108/108, build, Models browser tests 19/19 with axe light/dark; full mock
smoke 172/172 at `43b51bd` (19:52:34 UTC; since then only a type and mock data). Real API (main `ab15e61`), read-only:
`evidence/ui/r2/u6-ui-real.md` (U6 PASS, light and dark, axe clean, no console errors, nothing posted),
`u6-ui-real-fallback.md` (a backend without the preflight), `u6-browser-qa.md` (SHIP WITH FIXES, 0 blockers),
`u6-ui-mock.md` (every state on the mock, light and dark).

Round 2 follow-ups:
1. Models' load shift (CLS 0.147): the catalog moves down when the Running table replaces its 240 px skeleton. The same
   on round 1's build (`r2/qa/cls-main.txt`); a skeleton sized from the row count, or the catalog first, would fix it.
2. The Serve dialog still grows (CLS 0.118) when a person clicks Serve within about a second of reaching it, on a
   bundle's first preflight per backend process (core asks tt for the bundle's plan): 0 once read or after 1.5 s of
   hover (`r2/qa/cls-v3-ui-hover.txt`). Core caching plans at start, or a top-anchored dialog, would remove the rest.
3. Not mine, seen on the way: `web/e2e/v2/new-skill.qa.ts:26` (qa's v2 suite) expects `tt robotics demo skill ingest`
   from the preview, which writes `tt robotics demo ingest` since D45. (status's `command` read `tt-robotics status` on
   my scratch backend only: a backend run without tt says so; installed apps say `tt robotics status`, lead 20:09.)

## Round 1

The card is complete (lead, 23:37 and 23:40 UTC): every `*.UI` row in ACCEPTANCE is PASS and the release v2.1.0b1
(`1e4a07f`) carries the pages. Last merge of this branch: `cdbb34e` (685.UI, exactly `4955300`); `v3/ui` was then
fast-forwarded to main `2e3d9d5`. One later commit on `v3/ui`, **`93d3e6b` (take chips), is not for merge** (lead 23:40,
D35): see Follow-ups.

## What a person gets on main (Robotics section, `web/`)

- **Models** (`/`): tt's catalog with verified/unverified at a glance and the exact `tt model list` command; Serve
  (confirmation for an unverified bundle, the command, tt's checklist streamed, "Ready. It answers at …"); Running (one
  row per model and co-host member, chips, endpoint, ready/busy/starting/down with core's why, Stop and Logs with their
  commands); a running co-host bundle marked "Running as speech"; the stacks with each instance's state, holder and why,
  Stop only for what a stack started; "A policy server tt did not start" opens one by its URL. Header and footer count
  what `tt robotics status` runs.
- **A running policy** (`/models/NAME`, or `/models/<url>`): Spec ("Reduced: through an adapter" when it is), Check
  (the demo request, a pasted or uploaded observation with each wrong field named, the curl), Bench (alone and loaded
  side by side, the control rate), Sim (the served loop's episodes, video, smoke test unless a task check is asked for;
  a policy the scene cannot drive is told why).
- **Train**: chips and their holders, tasks, a run on the CPU or on free chips, the live log, runs with the reward
  curve and checkpoint, playback with the task check and video.
- **Datasets**: validate against a running policy or a spec on disk ("Does not fit <policy>" with every field and
  data's --map suggestions), convert with each stream's new name, fine-tuning not available with why and what a job
  would need.

## Evidence (`.orchestration/v3/evidence/ui/`)

675-677: `675-ui-human.md`, `677-ui-human.md`, `slot-2244/` (Serve back with the live checklist); 680: `680-ui-human.md`
(CPU), `slot-2244/` (chip 3); 682-683: `682-683-ui-real.txt`, `qa-f2-f5-ui.md`; 684: `slot-2244/`; 685: `sim-685/`,
`slot-2244/`; 686: `686-ui-human.md`, `686-ui-does-not-fit.md`; stacks and the catalog: `step3-ui-real-stacks-*.png`;
gates: `step1-verification.md`, `step2-verification.md`.

## Follow-ups

1. **Train "take chips"** (the card's last Train item; built on `93d3e6b`, not merged; `evidence/ui/take-chips/`).
   - The field: `POST /api/robotics/train` takes `take_chips: bool` (train's `TrainBody` lacks it; `job_from_options`
     and `render_robotics('train', …, take_chips=…)` already know it), so `job.cli` reads `… --chips N --take-chips`.
     The page reads the API's schema (`/openapi.json`, `TrainBody.properties.take_chips`) and, while the field is
     missing, keeps Start disabled and names `tt robotics train TASK --chips N --take-chips` (D21).
   - Which chips become pickable: on "Blackhole chips", a "Take chips that models hold: stop them for the run and serve
     them again after it" choice appears when a served model holds a chip; ticked, chips whose holder is a model become
     pickable; a chip another run claims, or a process or a container tt did not start, stays refused (train refuses it
     by name before anything stops, take.py).
   - The warning, under the chips: "This run stops <model> (chip N) through tt, and serves it again on the same chip and
     port when the run ends, however it ends. Whoever uses it loses it meanwhile. If the run is killed first,
     `tt robotics train --restore` serves it again."
   - The runs: `TrainRun.taken` in the run's detail: "It took one model off its chip: <name> (chip N, port P): stopped
     for the run | served again | not served again: <error>", with `train --restore` to try again after a failure.
   - Checked on the mock (Train 9/9, unit 106/106, full mock smoke 168/168 alone at 23:38-23:44 UTC, axe clean in both
     themes) and read-only on the real API (23:38: the warning named xvla-base-p150 on chip 3, the D21 line, Start
     disabled, nothing posted). A real take needs the field and a chip window: it stops a served model.
2. **"Cannot run in this scene"** instead of "Failed" for a served policy the Sim scene cannot drive (X-VLA exit 7): the
   job keeps `{ok: false, error}` with no code, so the page cannot tell that answer from a breakdown without matching
   text; a kept exit code in the job result (core, noted by the lead) lets the job view take a verdict, as a non-fitting
   dataset reads "Does not fit".
3. The mock names a served bundle's port 21030+ where tt picks :20000 by default; the names match tt's since `1e6c9b6`.

## Left behind

My scratch backend on :8740 (main's venv, home `/tmp/ui-main-home.Pf2S`) is stopped. Scripts used for the human passes
are in the evidence folders next to their logs.
