# Handoff: robot, M2 (realistic observations and variation)

Branch `v2/robot` at `2be9845` (merged with main at 6bfe983; the review's two fixes on top). Evidence: `~/tacit/.orchestration/v2/evidence/robot/m2.md`
(+ `m2/`: run summaries, manifests, metrics, evals, the soak, exports, DAgger, the held-out breakdown).
M1's handoff is merged (f7fd487).

## Gate (research robot.md g, milestone 2)

| Gate item | Result |
|---|---|
| test-ood reported | sort2 59/100 (49.2-68.1) vs expert 97/100, paired -38 pts p<0.001; kit3 76/100 (66.8-83.3) vs 91/100, -15 pts p=0.003. test-id stays near the expert: sort2 98/100 (93.0-99.4), kit3 94/100 (87.5-97.2) |
| MCAP round trip | tests on every build; the sort2 gate dataset: 812 files, 2,451,948 messages decoded back |
| 30-minute soak with 0 errors | 1,800.9 s, 1,258 episodes, 888,746 queries: 0 errors, 0 timeouts, 0 fallbacks; p50 0.80 ms, p99 3.94 ms |
| SIM_CARD.md | `sim/SIM_CARD.md` |
| tests (at 2be9845) | sim, own locked project (MuJoCo 4.0.1): 139 passed, 4 skipped as qa runs it, 141 passed + 2 skipped with TACIT_LEROBOT_PYTHON; sim, root env: 141 passed, 2 skipped; backend 199 passed, 1 skipped; contract 81 passed, 0 xfailed |

Realistic runs: sort2 10.9 min, kit3 14.5 min end to end (noisy perception, per-episode variation,
1,000 demonstrations, 20k steps x 3 seeds, 100 + 100 test episodes).

## What landed (all on the branch)

- sim: `randomize.py` (per-episode size/mass/friction/bins/start noise/latency; held-out ring, sizes,
  friction), `env.py` applies and restores it on the compiled model, `observe.py` wired as the default
  (`noisy_state`), `task.py` M2 defaults + validation + `v1_spec`, `exports.py` (LeRobot v3/v2.1, npz,
  MCAP, ONNX, one validated function), `datasets/ros2.py`, `serve.py`/`client.py` (policy server, parity,
  fallback, soak, torch fallback without onnx), `dagger.py` (lookahead labels), `SIM_CARD.md`.
- backend: deploy (`deploy.py`, routes, `tt tacit deploy <run> [--soak 30m] | --status | --stop`), soak
  job, MCAP/ONNX export jobs, DAgger via train, consent on exports (`people.require_consent`),
  DECISIONS 34 (robot steps wait for the processed skill, 409 skill_not_ready), v1 train cancel fixed,
  robot verbs on `tacit.cli.client`, every robot job command via the step preview (fallback dropped).
- docs: `docs/API.md` robot v2 section updated.

## Decisions taken (robot)

- Held-out latency stays in the train range: at 2+ steps the scripted expert itself finishes only part of
  the held-out episodes in time (sort2 22/40 at 2 steps); recorded in SIM_CARD.md.
- DAgger is implemented and off by default: with privileged observations a round holds 50/50; with
  noisy perception every round made the policy worse (35, 26, 12 of 50; round 1 57/100 vs BC 98/100 on
  test-id); the imitation gap. Selection keeps the better policy.
- Camera datasets are not in M2 (software EGL; `cameras` answers 501 with the next step).

## For the lead / other cards

- `app`: I changed one of your tests, backend/tests/test_jobs.py::test_a_skill_pipeline_lists_seven_steps_with_
  the_robot_stub, to force the stub path it is about (with my module present it exercised the real
  pipeline_state, whose DECISIONS 34 answer differs). Suggestion for tacit.cli.client.call: show
  error.detail.next_step as an action for every error code, not only 'unsupported' (skill_not_ready and
  consent_required carry one).
- `ui`: robot steps can now be `waiting` (DECISIONS 34); deploy has GET/DELETE and a soak route; exports have
  mcap (with a topics table) and onnx.
- Root pyproject (app): the robot extra needs onnx, onnxruntime, mcap, mcap-ros2-support (in progress per
  the lead's note); without them deploy serves torch and says so, MCAP/ONNX exports answer 501.

## Next (M3, where honest)

GR00T paired 50-episode baseline + open-loop check (waits for chip 3), human-demonstration export (S0,
LeRobot + MCAP, consent required), the ZeroMQ environment bridge with its loopback equality test, Isaac
scripts marked "not run: no GPU".

## Review fixes (at 2be9845)

- DECISIONS 36: sim/uv.lock on MuJoCo 4.0.1; mujoco>=4.0,<5 in sim/pyproject.toml and the root pyproject.toml (one
  line in app's file, as the decision says); SIM_CARD.md names 4.0.1; small fixtures privileged, nominal and
  `dataset.build(dart=False)`, CLI/API fixtures 8 demonstrations; the sim dev group tests MCAP and ONNX too.
- Contract: `tacit train --dagger-episodes --dagger-steps`; tests/contract/test_grammar.py has no PENDING xfails.
