# robot stretch (DECISIONS 39): demonstrations from the expert's own motion

Branch `v2/robot`, after M3 (merged d817ba0). Box <box>, CPU only, every number measured on 2026-11-30
in simulation. Scripted stays the default source; `human` and `mix` are opt-in.

## Result

On the real skill "Place flowers in a vase" (`sk_7ea1b33d`: one pick-and-place task, five cycles in one video),
through the app and the `tacit` CLI, realistic defaults (noisy observations, per-episode variation, latency; task
403853430e3e), the same dataset size, training and evaluation for both sources, all jobs niced:

| | human source (`--source human`) | scripted source (default) |
|---|---|---|
| dataset | ds_25507446: **960/1000 generated, 96.0% (95% CI 94.6-97.0)**, 37.9 s | ds_07d1fc09: 911/1000 kept, 91.1% (89.2-92.7), 70.9 s |
| frames kept, episode length | 262,750 (2.43 robot-hours), median 266 steps | 351,061 (3.25 robot-hours), median 376 steps |
| training (20k steps x 3 seeds, bc-mlp-noisy, same config) | tr_32cabb13, 412.6 s, best seed 2 @ 20k, sim-val 50/50 | tr_7cd37613, 525.4 s, best seed 2 @ 10k, sim-val 47/50 |
| test_id, 100 episodes | **96/100 (90.2-98.4)**; expert 99/100 | **96/100 (90.2-98.4)**; expert 99/100 |
| test_ood, 100 episodes | **62/100 (52.2-70.9)**; expert 99/100 | **57/100 (47.2-66.3)**; expert 99/100 |

Paired on the same seeds, human-source policy minus scripted-source policy (Newcombe 95% interval, exact McNemar):

| split | difference | 95% CI | McNemar p | both ok / human only / scripted only / neither |
|---|---|---|---|---|
| test_id | +0 points | -6.4 to +6.4 | 1.0 | 92 / 4 / 4 / 0 |
| test_ood | +5 points | -8.4 to +18.2 | 0.56 | 36 / 26 / 21 / 17 |

No measurable difference: a policy learned from demonstrations generated from the filmed expert's own reach and
carry is as good as one learned from the scripted expert, on this one-task skill, within these intervals. Both
fall the same way on held-out scenes (test_ood), mostly `timeout_pick` (human 35, scripted 30).

## What failed to generate, and why

40 of 1,000 human-source episodes failed (regenerated from their seeds to classify; all 40 failed again, so
generation is deterministic per seed): 30 missed the grasp (never lifted the part), 10 lost the part while
carrying. By source cycle (step): 15 from step 5, 15 from step 4, 9 from step 1, 1 from step 2, 0 from step 3.
Generation success by cycle: 180/189, 181/182, 220/220, 181/196, 198/213.

## What comes from the person, and what the generator adds

`tacit_sim/mimic.py`. From the person: the cycles (where each step's grasp and release are, refined with the
thumb-index aperture) and the shape and order of each reach and carry, retargeted into the workspace. Added by the
generator, as robot rules: the grasp yaw (from the part; a hand gives no parallel-gripper yaw), the last 4 cm of a
reach straight down onto the part, a 2.5 cm clearance over other parts and bin walls (with the carried part hanging
below the TCP), and the scripted expert's speeds. Each rule was found on the real skill (100 seeds, the skill's
saved nominal task, then the realistic defaults):

| generator | generated |
|---|---|
| the expert's path warped end to end | 1/30 (3%): the low carries hit the vase's wall |
| + clearance over walls and parts | 75/100 nominal, 79/100 realistic: open fingers swept the part where the expert closed their hand 13 cm up a stem |
| + vertical pre-grasp | 98/100 nominal, 98/100 realistic |

Also: the same video processed as `sk_1bb711cd` ("Insert Stems into Vase") generates 98/100. The cup skill
(`sk_6c666232`: 6 steps, 4 pick-and-place tasks) is refused: "the skill's 6 steps do not line up with its 4
pick-and-place tasks". Human-source episodes carry no DART noise (no recoveries to learn from); this did not cost
the policy anything measurable here.

## API and CLI

`POST /api/v2/robot/{skill}/datasets {source: human|mix}` (`tt tacit dataset build <skill> --source human`; the
job's command says so). 409 `not_ready` with `detail.next_step` when the skill has no twin (process it) or its steps
do not line up (build from the scripted expert). Manifest: `by_source`, `human: {skill_id, side, cycles,
by_cycle}`; the dataset keeps `human_source.json`; meta.json gives each episode's source and source cycle; the
LeRobot notes say where the episodes came from. `tacit-sim dataset build TASK --source human --skill-dir DIR`.

## Tests

Run in this worktree on 2026-11-30, niced, after merging main 1376045 (34180b7); backend and contract as separate
pytest calls. Then the dart fix (77d4d70) and the suites that cover it re-run.

| Suite | Command | Result |
|---|---|---|
| sim, root env + LeRobot load | `cd sim && TACIT_LEROBOT_PYTHON=../.venv-lerobot/bin/python ../.venv/bin/python -m pytest tests` | 176 passed, 2 skipped (GR00T live) |
| sim, own locked project, as qa runs it | `cd sim && uv run --frozen pytest tests` | 172 passed, 6 skipped (4 LeRobot load, 2 GR00T live) |
| backend, my env | `.venv/bin/python -m pytest backend/tests` | 218 passed, 1 skipped |
| backend, without onnx/onnxruntime/mcap_ros2/pyzmq | `PYTHONPATH=backend:sim ~/tacit/.venv/bin/python -m pytest backend/tests` | 214 passed, 5 skipped |
| contract | `.venv/bin/python -m pytest tests/contract` | 83 passed |
| after the dart fix | `test_mimic`, `test_datasets_lerobot`, `test_cli`, `test_exports` (root env + LeRobot); `test_mimic`, `test_datasets_lerobot` (own project) | 27 passed; 15 passed, 2 skipped |

New tests: `sim/tests/test_mimic.py` (8: cycles cut at grasp and release, refusals, warp, pre-grasp, generated
episodes succeed and use every cycle, human and mix datasets build and validate, a human dataset needs its source),
backend `test_a_dataset_from_the_experts_own_motion[human|mix]`,
`test_a_dataset_from_the_experts_motion_refuses_without_a_usable_demonstration`, CLI
`test_a_dataset_from_the_experts_motion_needs_their_twin`.

## Commits

`6a7afce` the generator (sim), `a98c1c0` the dataset route and CLI (backend), `473ee12` docs (API.md, SIM_CARD,
README, SPEC F5), `77d4d70` the manifest no longer claims DART noise for human episodes. Evidence files: `stretch/` (both datasets, runs, evals, the paired table,
the generation failures).
