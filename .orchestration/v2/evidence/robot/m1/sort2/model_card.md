# Policy card: bc-mlp

Behaviour-cloning MLP (3 x 512, LayerNorm, GELU) that maps the robot's observation to a chunk of
10 TCP/yaw/gripper commands. Trained and validated in simulation only (MuJoCo Franka Panda);
not tested on a real robot.

| | |
|---|---|
| Task hash | `8fb7b96b8f4f` |
| Observation | privileged |
| Dataset | ds_16f5c87b (782 train / 87 validation episodes, split by episode) |
| Parameters | 567,346 |
| Steps | 20,000 x 3 seeds, batch 512, AdamW lr 0.001, warm-up + cosine, EMA 0.999 |
| Device | cpu (torch 2.15.0+cpu) |
| Selected | seed 0 at step 15000: simulated validation 50/50 = 100% (95% CI 92.9-100.0) |
| Code | eb997caa07cb |

Validation success selects the checkpoint; it is not a test result. Report the test-id and
test-ood evaluation (`tt tacit eval`) instead.
