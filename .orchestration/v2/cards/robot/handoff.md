# Handoff: robot, M1 (honest numbers)

Branch `v2/robot` at `2aacbb8` (merged with main at `eda88e4`; app slices 1-2 included). Worktree
`~/tacit-wt/v2-robot`. Evidence: `~/tacit/.orchestration/v2/evidence/robot/m1.md` (+ `m1/sort2`,
`m1/kit3`: run summaries, manifests, metrics, eval tables, logs).

## Gate (research robot.md g, milestone 1)

| Gate item | Result |
|---|---|
| `realistic` state-only end to end on sort2 in under 20 min | **7.6 min**; test-id 100/100 (96.3-100.0), scripted 100/100 |
| same on kit3 | **10.5 min**; test-id 98/100 (93.0-99.4), scripted 99/100, paired -1 pt (-5.8 to +3.2), McNemar p 1.0 |
| eval tables with intervals | test-id, 100 episodes, Wilson 95%, paired with the scripted expert (Newcombe interval, exact McNemar) |
| datasets validate | own validator in every build; LeRobot 0.7 itself loads the v3.0 output and converts + loads v2.1 (tests, and the gate's sort2 dataset) |
| all tests green | sim 120 passed, 2 skipped (GR00T live); backend 128 passed, 1 skipped |

## What to merge and check

- `git merge --no-ff v2/robot` in `~/tacit`. Files: `sim/tacit_sim/{stats,task,randomize,evaluate,train,dataset,presets,control,cli,observe,serve,client}.py`,
  `sim/tacit_sim/datasets/{lerobot,ros2}.py`, small changes to `env.py`, `runner.py`, `demos.py`, `policy.py`;
  `backend/tacit/robot/{api,runs,stages,deploy}.py`, `backend/tacit/cli/robot.py`, two lines in `app.py`
  (v1 robot train/evaluate on the `robot` lane); tests; `docs/API.md` (Robot v2), `docs/SPEC.md` F5, `sim/README.md`.
- Tests: `cd sim && ../.venv/bin/python -m pytest tests -q` and `.venv/bin/python -m pytest backend/tests -q`
  (in the worktree). The two LeRobot load tests need `TACIT_LEROBOT_PYTHON=<python with lerobot[dataset]>`
  (here `~/tacit-wt/v2-robot/.venv-lerobot/bin/python`), else they skip.
- New optional deps (sim extras; the root `pyproject.toml` is the app's): `data` = mcap, mcap-ros2-support;
  `serve` = onnx, onnxruntime. Without them MCAP export and the ONNX server are unavailable (torch serves).

## Known limits (honest)

- M1 numbers use privileged observations and the nominal scene (no physics variation): they are an upper
  bound. `test_ood` is refused until the held-out variation lands (M2, next). sort2 and kit3 reach 100% on
  test-id here; M2's noisy observations and variation are the realistic test.
- Cameras are off (software EGL); GR00T and replay through v2 are M3.
- The box was shared and loaded (load average in each stage row); times are wall clock under that load.

## Already in the branch beyond M1 (additive, tested, defaults unchanged)

observe.py (noisy_state model), ROS 2 MCAP export with read-back, ONNX export + policy server + client
(parity at connect, fallback, hold, give-up), deploy from the API and `tt tacit deploy`, soak.

## Product path (proved)

An isolated app plus only `tacit` verbs ran task init, task check, dataset build, train, eval, export
(v2.1, validated), deploy (parity 7.2e-7, p50 0.54 ms) with a 1-minute soak (88/88 episodes, 0 errors,
0 timeouts) and stop; every step was a job with its `tt tacit` command and live log (`m1.md`).

## For the lead / other cards

- `ui`: CONTRACT 3 is implemented as documented in `docs/API.md` ("Robot v2"); `pipeline_state` drives the
  robot steps; steps without an input yet have `command: null` (no placeholders). Rates carry six decimals.
- `app`: robot jobs use `jobs.run(..., lane="robot")`; I put v1 robot train/evaluate on the same lane (two
  words in `app.py`). The root `pyproject.toml` (yours) could add `tacit-sim` to `[project.scripts]` and the
  `data`/`serve` extras' packages to the `robot` extra when M2 lands.
- Next on this branch: M2 (noisy_state as the default, physics variation and test_ood, MCAP and ONNX in
  the export job, DAgger, camera datasets if time allows, SIM_CARD.md, 30-minute soak).
