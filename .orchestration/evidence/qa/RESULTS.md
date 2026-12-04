# QA results: the 7 E2E flows (SPEC section 9) on the real stack

Rewritten by `scripts/e2e/report.py` after every run. API: `tests/e2e` (pytest, httpx, websockets). UI: `web/e2e/flows.spec.ts` (Playwright, Chromium, fake camera and microphone).

- Last API run: 20261103T194538Z-api (git a442257)
- Last UI run: 20261028T192916Z-ui
- Green in a row: API 0, UI 0 (merge gate: 2 and 2)

| # | Flow | API | UI | Key timings (API) | Evidence |
|---|---|---|---|---|---|
| 1 | Landing and navigation | PASS, 0 s | not run | GET / 0.0 s; GET /api/skills 0.0 s; GET /api/exchange/listings 0.0 s; GET /studio (SPA fallback) 0.0 s | [api](runs/20261103T194538Z-api/test_1_landing_and_navigation) |
| 2 | Sample → process → ready skill | PASS, 101 s | not run | process (clip 44 s) 79.6 s; all narration voiced (after ready) 21.0 s; create skill from sample 0.0 s; GET tracks 0.0 s | [api](runs/20261103T194538Z-api/test_2_sample_process_ready) |
| 3 | Live capture → coach → spoken answer | PASS, 65 s | not run | process the live capture 49.1 s; analysis latency p50 (frame sent -> analysis back) 0.1 s; answer transcript after sending the voice answer 0.6 s; saved after stop 0.2 s | [api](runs/20261103T194538Z-api/test_3_live_capture_coach_and_answer) |
| 4 | Learn: narration, practice, tutor | PASS (slow), 81 s | not run | tutor (voice): first text 7.5 s SLOW; tutor (voice): first spoken sentence 19.1 s SLOW; tutor (voice): question transcribed 6.5 s SLOW; tutor (text): first spoken sentence 16.5 s SLOW | [api](runs/20261103T194538Z-api/test_4_learn_narration_practice_tutor) |
| 5 | Robot Lab: train → evaluate → GR00T | FAIL, 59 s | PASS, 70 s | train (200 demos, 30 epochs) 44.1 s; evaluate (20 trials) 4.0 s; policy run: first message 0.0 s; GET robot scene 0.0 s | [api](runs/20261103T194538Z-api/test_5_robot_lab_train_evaluate_run) [ui](runs/20261028T192916Z-ui) |
| 6 | Exchange: list → license → pack → earnings | PASS, 1 s | not run | download pack.zip 0.6 s; publish listing 0.0 s; earnings 0.0 s; license (robot_deploy) 0.0 s | [api](runs/20261103T194538Z-api/test_6_exchange_list_license_pack_earnings) |
| 7 | Box: 9 models on 4 chips | FAIL, 0 s | not run | GET /api/box 0.0 s | [api](runs/20261103T194538Z-api/test_7_box_nine_models_four_chips) |

## Failures and flags in the last runs

- API F4 flag: slow: tutor (text): first spoken sentence took 16.5 s (limit 8 s)
- API F4 flag: slow: tutor (voice): question transcribed took 6.5 s (limit 3 s)
- API F4 flag: slow: tutor (voice): first text took 7.5 s (limit 3 s)
- API F4 flag: slow: tutor (voice): first spoken sentence took 19.1 s (limit 8 s)
- API F5: AssertionError: GR00T run did not stream state: {'meta': {'type': 'meta', 'mode': 'gr00t', 'seed': 3, 'joints': ['panda_joint1', 'panda_joint2', 'panda_joint3', 'panda_joint4', 'panda_joint5', 'panda_joint6', 'panda_joint7', 'panda_finger_joint1', 'panda_finger_joint2'], 'objects': ['part'], 'target
- API F7: AssertionError: unhealthy: [(3, 'GR00T N1.7')]

## Notes from the last API run

- F2: skill sk_c95a6558 from sample smp_vase
- F2: verification verified score 0.90
- F2: quiz answer indexes: this skill [0, 0, 2]; 54 questions on the box
- F2: 445 analysed frames, 430 with hands
- F2: sample smp_vase (real): verified 0.90
- F2: sample smp_jars (real): verified 0.97
- F2: sample smp_fake (ai-generated): suspect 0.23
- F3: capture video vase.mp4, 445 frames; answer wav 5.4 s
- F3: capture: {"analysis": 150, "events": 17, "steps": 1, "coach": 1, "coach_audio": 0, "transcript": 1, "errors": 0, "saved": {"type": "saved", "skill_id": "sk_e5c071c3", "job_id": "job_25aea9ef"}, "analysis_latency_s": {"n": 150, "p50": 0.118, "p90": 0.718}, "frames_sent": 150, "seconds": 15.2}
- F4: es step 1: Inserta el objeto que tienes en la mano derecha en el jarrón a tu derecha.
- F4: practice: 55 feedback messages, best score 0.95, hints ['Hold stems steady while inserting', 'Move your hand to your right, toward the work area.', 'Show both hands to the camera.']
- F5: program: [{'op': 'pick', 'object': 'part'}, {'op': 'place', 'target': 'vase'}]
- F5: evaluation: 100% over 20 trials; failures []
- F5: policy run: 322 states at 30.1 Hz, success True
- F6: pack: 24.3 MB, 208 files
- F6: pack has policy: True, demonstrations: True
- F7: box: {'models': 9, 'healthy': 8, 'chips': 4}; {0: ('tacit-vision', 'ok', {'HaMeR': True, 'Gaze-LLE': True, 'RF-DETR': True, 'VGGT-1B': True}), 1: ('cohost-speech', 'ok', {'Whisper large-v3': True, 'S2 Pro': True, 'MiniMax Music 3': True}), 2: ('gpt-oss-20b-fast', 'ok', {'gpt-oss-20b': True}), 3: ('gr00t', 'down', {'GR00T N1.7': False})}

## Notes from the last UI run

- F5: evaluation shows 9/9 (100%)
- F5: GR00T latency panel: LAST 87.4 ms P50 88.4 ms ON CHIP 59.5 ms

## Tutor latency on an idle speech chip (solo-f4-20261027T224830Z, questions not asked before)

| Ask | Transcribed | First text | Text done | First spoken | Last spoken |
|---|---|---|---|---|---|
| By text | | 0.75 s | 1.05 s | 16.08 s | 36.61 s |
| By voice | 0.6 s | 1.22 s | 1.62 s | 18.88 s | 47.36 s |

S2 Pro ran at a real-time factor of about 3.7 here (host load about 35 from other work); at 2.4 on a quiet host the first spoken clause would come about a third sooner. The text answer is on screen within about a second.

## History

| Run | Kind | Passed | Failed |
|---|---|---|---|
| [20261103T194538Z-api](runs/20261103T194538Z-api/results.json) | api | 5/7 | F5, F7 |
| [20261028T192916Z-ui](runs/20261028T192916Z-ui/results.json) | ui | 1/1 | none |
| [20261028T192137Z-ui](runs/20261028T192137Z-ui/results.json) | ui | 6/7 | F5 |
| [20261027T223821Z-ui](runs/20261027T223821Z-ui/results.json) | ui | 7/7 | none |
| [20261027T223818Z-api](runs/20261027T223818Z-api/results.json) | api | 7/7 | none |
| [20261027T221941Z-ui](runs/20261027T221941Z-ui/results.json) | ui | 7/7 | none |
| [20261027T221939Z-api](runs/20261027T221939Z-api/results.json) | api | 7/7 | none |
| [20261027T221420Z-ui](runs/20261027T221420Z-ui/results.json) | ui | 7/7 | none |
| [20261027T221417Z-api](runs/20261027T221417Z-api/results.json) | api | 7/7 | none |
| 20261027T220922Z-ui | ui | aborted | Stopped by QA at 22:16Z after F3 and F4 failed on test-side transcript checks (the looping fake microphone was caught mid-sentence; a new 'waiting for the voice |
| 20261027T220919Z-api | api | aborted | Stopped by QA at 22:14Z after F2 failed on a test-side check (S2 Pro narration served from the TT cache, which the check did not allow; fixed in 28fd7b4). F1 pa |
| [20261027T215602Z-ui](runs/20261027T215602Z-ui/results.json) | ui | 6/7 | F2 |
| [20261027T215559Z-api](runs/20261027T215559Z-api/results.json) | api | 6/7 | F2 |
| [20261027T211440Z-ui](runs/20261027T211440Z-ui/results.json) | ui | 3/7 | F1, F2, F4, F5 |
| [20261027T210713Z-api](runs/20261027T210713Z-api/results.json) | api | 6/7 | F6 |
