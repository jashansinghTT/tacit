# Status: robot
State: running
Updated: 2026-11-30T17:51:01+00:00

## Works
- M1 code is in v2/robot (merged with main at eda88e4, app slices 1-2 included):
  - sim: stats.py (Wilson, Clopper-Pearson, exact McNemar, Newcombe method-10 paired interval checked
    against ratesci's published example), task.py (TaskSpec v1, disjoint split seeds, hash, check),
    evaluate.py (parallel == serial, failure taxonomy, paired baselines), train.py (steps, episode-level
    validation, warm-up+cosine, EMA, clip, checkpoints with simulated validation on val, seeds in parallel,
    exact resume), dataset.py + datasets/lerobot.py (LeRobot v3.0 and v2.1 writers + validator; LeRobot
    0.7 itself loads v3 and converts+loads v2.1 in tests), tacit-sim CLI, presets.py. OneCycleLR crash fixed.
  - backend: robot v2 router (CONTRACT 3), runs.py artifact registry, stages.py job runners on the app's
    'robot' lane (v1 train/evaluate also on it), cancel, job logs, failure cards, pipeline_state (CONTRACT 2c),
    cli/robot.py verbs (task init|check, dataset build|inspect, train, eval, export; deploy/sim exit 7).
  - docs: API.md robot v2 section, SPEC F5, sim README.
- Tests (last run): sim 101 passed, 4 skipped (2 GR00T live, 2 LeRobot-load without TACIT_LEROBOT_PYTHON;
  with it set those pass); backend 126 passed, 1 skipped.
- Benchmarks under heavy shared load (vision build, load 40-88): 1,000-episode sort2 dataset in 256 s
  (869 kept, generator 86.9% [84.7, 88.9]); training at ~243 ms/step (vs 25.7 ms quiet).

- M1 gate, sort2 realistic end to end: 7.6 min (check 6 s; 1,000-episode dataset 78 s, 869 kept; 20k steps x 3
  seeds 6.0 min, best sim-val 50/50; eval 200 episodes 14 s): test-id 100/100 [96.3, 100] (privileged obs).
  First attempt failed (seed processes were daemonic; fixed in 12afc45 with a regression test).
- M2 groundwork committed: observe.py (noisy_state), datasets/ros2.py (MCAP, read back), serve.py/client.py
  (ONNX, policy server, parity, fallback); backend deploy (uncommitted until the runner's remote mode lands).

## Next
- Running now: M1 gate kit3 (logs in worktree data/m1/).
- Then: evidence/robot/m1.md, handoff for M1, then M2 (observe.py noisy_state, randomize.py + OOD split,
  MCAP, ONNX, policy server + soak, DAgger, SIM_CARD.md).

## Blockers
None. Note: the box is shared and heavily loaded; gate timings are recorded with load averages.

## For the lead
- Decisions (robot): (1) test_ood refused until M2 (acked). (2) Pipeline steps with no input yet have
  cli null rather than a '<dataset>' placeholder. (3) eval verb also takes --baseline (robot.md d), beyond
  the CONTRACT 4 grammar line. (4) Export consent: sim datasets carry no human motion, so consent is not
  required for them; human-demo exports (M3) will require consent.motion_data. (5) 'tacit-sim' console
  script is in sim/pyproject.toml only; the root distribution could add it to [project.scripts] (app's
  file) if tt should expose --local runs.

## Needs the user
