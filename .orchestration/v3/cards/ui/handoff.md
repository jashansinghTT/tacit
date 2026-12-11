# Handoff: ui (v3), done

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
