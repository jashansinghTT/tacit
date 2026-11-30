# Policy card: bc-mlp-noisy

Behaviour-cloning MLP (3 x 512, LayerNorm, GELU) that maps the robot's observation to a chunk of
10 TCP/yaw/gripper commands. Trained and validated in simulation only (MuJoCo Franka Panda);
not tested on a real robot.

| | |
|---|---|
| Task hash | `fc2052a0b647` |
| Observation | noisy_state |
| Dataset | ds_08ffdd7c (664 train / 74 validation episodes, split by episode) |
| Parameters | 567,346 |
| Steps | 20,000 x 3 seeds, batch 512, AdamW lr 0.001, warm-up + cosine, EMA 0.999 |
| Device | cpu (torch 2.15.0+cpu) |
| Selected | seed 0 at step 10000: simulated validation 49/50 = 98% (95% CI 89.5-99.6) |
| Code | 70b749ce755f |

Validation success selects the checkpoint; it is not a test result. Report the test-id and
test-ood evaluation (`tt tacit eval`) instead.
