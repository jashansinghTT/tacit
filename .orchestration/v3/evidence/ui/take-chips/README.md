# Train: "take chips" (the card's last Train item), on the mock and read-only on the real API

Commit `93d3e6b` (branch `v3/ui`). The card asks Train for "take chips" with a plain warning of what stops and that it
comes back. train's `--take-chips` is on main (`robotics/train/take.py`); `POST /api/robotics/train` has no `take_chips`
field yet (its schema: task, backend, chips, iterations, envs, seed, env).

## What the page does

- On "Blackhole chips", when a served model holds a chip: "Take chips that models hold: stop them for the run and serve
  them again after it". Ticked, chips held by models become pickable; a chip another run claims stays refused (train
  refuses it by name, as take.py does).
- A warning under it: "This run stops <model> (chip N) through tt, and serves it again on the same chip and port when
  the run ends, however it ends. Whoever uses it loses it meanwhile. If the run is killed first, `tt robotics train
  --restore` serves it again."
- The page reads the API's own schema (`/openapi.json`, `TrainBody`): while `take_chips` is missing, Start stays
  disabled and one line names the command (v3 D21): "`tt robotics train TASK --chips N --take-chips` takes the chips from
  a terminal on the box". With the field, it posts `take_chips: true` and the job's command reads `… --take-chips`.
- A run that took chips says what it took and whether each came back (`TrainRun.taken`: stopped, served again, not
  served again with `train --restore` to try again).

## Checked

- Mock (`take-form-mock-{light,dark}.png`, `take-run-mock-light.png`): take chip 3 from GR00T, the warning, the run
  (`tt robotics train cartpole --backend tt --chips 3 --take-chips`), "Stopped gr00t on chip 3 through tt", "Served gr00t
  again on chip 3, port 21030", the run's "gr00t (chip 3, port 21030): served again"; a chip another run claims is
  refused ("Chip 3 cannot be taken"); the missing-field build shows the line and no Start. Browser tests 9/9 (Train),
  unit 106/106, axe clean in both themes.
- Real API, read-only, 23:38 UTC (main `65ff49a`+ on :8740, `real.txt`, `take-form-real-light.png`): every chip held
  (vision, speech, gpt-oss, X-VLA); the choice, the warning naming xvla-base-p150 on chip 3, the D21 line, Start
  disabled; nothing posted; no console errors.
- Not run: a real take from the page (needs `take_chips` on POST /train and a chip window: it stops a served model).
