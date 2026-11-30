# Status: robot
State: running
Updated: 2026-11-30T17:03:08+00:00

## Works
- Worktree venv; baseline sim 37+2 skipped, backend 55 green.
- sim: stats.py (Wilson, Clopper-Pearson, exact McNemar, Newcombe method-10 paired diff checked
  against ratesci's published example, sample size); task.py (TaskSpec v1, split seeds, hash,
  validate, check); evaluate.py (parallel splits == serial, failure taxonomy, paired baselines,
  eval.json/episodes.csv); OneCycleLR tiny-run crash fixed. Sim tests: all green (commits a40f9a3, 766b64d).

## Next
- train.py (steps, episode-level validation, warmup+cosine, EMA, clip, checkpoints, sim-val,
  seeds in parallel, resume), then dataset build + LeRobot v3/v2.1 writers + validator,
  tacit-sim CLI, realistic run on sort2/kit3, backend v2 router/registry/queue, CLI verbs.

## Blockers
None.

## For the lead
- Decision (robot): held-out (test_ood) evaluation is refused with a clear message until
  randomize.py lands in M2, instead of silently re-running the train distribution.

## Needs the user
