# The run job on the CPU: `tacit run <skill> --preset quick --from task` (DECISIONS 29)

2026-11-30 ~20:10-20:12 UTC. Scratch app on :18711 (TACIT_HOME=/tmp/tacit-app-runjob, v2/app at a1945c4), a copy of
sk_7ea1b33d ('Place flowers in a vase', made by cli's H11 on the real stack). From task: no model was called. Box load ~33.
Wall 2 m 07 s, exit 0. The CLI's own CPU: 3.4 s (it only follows the log). stderr (the run job's one log), then stdout:

```
Run job_3027852c: tt tacit run sk_7ea1b33d --preset quick --from task
▸ Check the task
  job job_d9be555b: tt tacit task check sk_7ea1b33d
  ▸ Scripted expert per split (MuJoCo@cpu): scripted expert, 20 episodes per split
    1/60 episodes
    20/60 episodes
    49/60 episodes
    60/60 episodes
  ✓ Scripted expert per split 8.3s: train 20/20, val 20/20, test_id 20/20
  Done
✓ Check the task 8.4s: job_d9be555b
▸ Build a dataset
  job job_85594da9: tt tacit dataset build sk_7ea1b33d --preset quick
  ▸ Generate demonstrations (MuJoCo@cpu): 200 episodes on 6 workers
    1/200 episodes, 1 kept
    35/200 episodes, 33 kept
    78/200 episodes, 75 kept
    118/200 episodes, 113 kept
    158/200 episodes, 151 kept
    193/200 episodes, 184 kept
    200/200 episodes, 191 kept
  ✓ Generate demonstrations 15.9s: 191/200 kept
  ▸ Validate the LeRobot dataset: LeRobot v3.0 layout
  ✓ Validate the LeRobot dataset 0.0s: valid
  Done
✓ Build a dataset 16.0s: job_85594da9
▸ Train a policy
  job job_2bbe320d: tt tacit train ds_498dfdda --steps 5000 --seeds 1 --preset quick
  ▸ Train the policy (PyTorch@cpu, MuJoCo@cpu): 5000 steps x 1 seeds
    seed 0 100/5000 loss 0.2006
    seed 0 200/5000 loss 0.0531
    seed 0 300/5000 loss 0.0426
    seed 0 400/5000 loss 0.0395
    seed 0 500/5000 loss 0.0384
    seed 0 600/5000 loss 0.0370
    seed 0 700/5000 loss 0.0360
    seed 0 800/5000 loss 0.0348
    seed 0 1000/5000 loss 0.0338
    seed 0 1200/5000 loss 0.0327
    seed 0 1400/5000 loss 0.0322
    seed 0 1600/5000 loss 0.0316
    seed 0 1800/5000 loss 0.0317
    seed 0 2000/5000 loss 0.0305
    seed 0 2200/5000 loss 0.0300
    seed 0 2400/5000 loss 0.0295
  seed 0 step 2500: validation loss 0.0433, simulated validation 20/20 = 100% (95% CI 83.9-100.0)
    seed 0 2500/5000 loss 0.0296
    seed 0 2700/5000 loss 0.0292
    seed 0 2900/5000 loss 0.0285
    seed 0 3100/5000 loss 0.0282
    seed 0 3300/5000 loss 0.0275
    seed 0 3500/5000 loss 0.0273
    seed 0 3700/5000 loss 0.0270
    seed 0 3900/5000 loss 0.0266
    seed 0 4100/5000 loss 0.0262
    seed 0 4300/5000 loss 0.0260
    seed 0 4500/5000 loss 0.0257
    seed 0 4700/5000 loss 0.0258
    seed 0 4900/5000 loss 0.0254
  seed 0 step 5000: validation loss 0.0456, simulated validation 20/20 = 100% (95% CI 83.9-100.0)
    seed 0 5000/5000 loss 0.0256
  ✓ Train the policy 94.3s: best seed 0 @ step 2500, sim-val 20/20 = 100% (95% CI 83.9-100.0)
  Done
✓ Train a policy 94.4s: job_2bbe320d
▸ Evaluate against the scripted expert
  job job_114d5a52: tt tacit eval tr_ac71dc2a --skill sk_7ea1b33d --split test-id --episodes 50 --baseline scripted
  ▸ Evaluate in simulation (MuJoCo@cpu, Tacit-BC@cpu): test_id: 50 episodes each, paired with scripted
    1/100 episodes
    41/100 episodes
    82/100 episodes
    100/100 episodes
  ✓ Evaluate in simulation 7.7s: test_id 50/50 = 100% (95% CI 92.9-100.0)
  Done
✓ Evaluate against the scripted expert 7.8s: job_114d5a52
Next: tt tacit export ds_498dfdda --format lerobot · tt tacit deploy tr_ac71dc2a
Done

Skill sk_7ea1b33d is ready: http://127.0.0.1:18711/skills/sk_7ea1b33d
   “Place flowers in a vase” · 5 steps · 3D check verified · 0.90
Next: tacit export ds_498dfdda --format lerobot · tacit deploy tr_ac71dc2a
exit 0
```

```
Split    N   Success    95% CI      Baseline  Paired diff  McNemar p  Top failure
test-id  50  50 (100%)  92.9-100.0  50/50     +0 pts       1.000      -
```

After it: the CLI printed "Next:" twice (the log's line and its own); fixed in 9a01359 (the log's line only).

API view of the run job afterwards (`GET /api/jobs?kind=run`): `job_3027852c done`, stages
skill skipped · task done job_d9be555b · dataset done job_85594da9 · train done job_2bbe320d · eval done job_114d5a52.
