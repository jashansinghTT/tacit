# tacit run end to end, and degraded mode

2026-11-30T18:47:24Z, v2/app at 1d2412f. Both on the CPU only; no model was called (the run's skill was already processed; the degraded check points every model URL at a closed port).

## tacit run sk_440d1459 --preset quick (app on :18711, scratch home)
```
[1/5] Skill
   tt tacit skill process sk_440d1459
Next: tacit task init sk_440d1459
[2/5] Check the task (scripted expert, every split)
   tt tacit task check sk_440d1459
✓ Scripted expert per split 5.2s: train 20/20, val 20/20, test_id 20/20
[3/5] Build a dataset
   tt tacit dataset build sk_440d1459 --preset quick
✓ Generate demonstrations 14.4s: 191/200 kept
✓ Validate the LeRobot dataset 0.0s: valid
[4/5] Train a policy
   tt tacit train ds_fc84fdf2 --preset quick
✓ Train the policy 207.4s: best seed 0 @ step 2500, sim-val 20/20 = 100% (95% CI 83.9-100.0)
[5/5] Evaluate against the scripted expert
   tt tacit eval tr_0d5c3f40 --skill sk_440d1459 --preset quick --baseline scripted
✓ Evaluate in simulation 11.8s: test_id 50/50 = 100% (95% CI 92.9-100.0)
Next: tacit export ds_fc84fdf2 --format lerobot · tacit deploy tr_0d5c3f40
exit=0

Split    N   Success    95% CI      Baseline  Paired diff  McNemar p  Top failure
test-id  50  50 (100%)  92.9-100.0  50/50     +0 pts       1.000      -
```
Stages: task check 5.2 s (scripted expert 20/20 on train, val, test_id); dataset 200 episodes, 191 kept, 14.4 s, LeRobot validated; training 5,000 steps x 1 seed 207 s on a loaded box (best sim-val 20/20 at step 2,500); evaluation 50 test_id episodes 11.8 s, 50/50 (95% CI 92.9-100.0), paired with the scripted expert (also 50/50, McNemar p 1.000). Each stage printed the command that runs it alone.

## Degraded mode: every model unreachable (TACIT_*_URL=http://127.0.0.1:9)
```
$ tacit skill ingest sort.mp4 --title "Degraded timing"    # 38.2 s clip
✓ Decode the video 7.2s: 1280x720, 38.2 s
✓ Hands, gaze and parts 12.0s: 382 frames; unavailable: Gaze-LLE, HaMeR, RF-DETR
✓ Find the steps 0.0s: 6 steps; objects: none
✓ Write steps, why and SOP 1.0s: "Degraded timing"; quiz to follow in the background
○ 3D check 0.5s: VGGT-1B (chip 0) is unavailable: All connection attempts failed
✓ 3D twin 0.1s: 382 frames, 0 points
✓ Narration 0.0s: 0 of 7 lines now, the rest in the background
✓ Ready 0.0s: 6 steps, verification pending
Skill sk_bce337cc is ready: http://127.0.0.1:18711/skills/sk_bce337cc
real 0m21.9s
```
v1 baseline (tacit-map 10): the same clip took 238 s with no models (each frame retried each refused model after 0.3 s). Now each vision model is asked once per 15 s window and the frame goes on (backend/tests/test_degraded.py: 40 frames -> 1 call per model; 40 with the breaker off).
