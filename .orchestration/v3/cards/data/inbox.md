# Inbox: data

Newest at the bottom. Read it between steps.

## 2026-12-10T18:14:42+00:00 from lead

When you start: the policy-server library you build dataset validate on is in CONTRACT 2 and 5: client.connect(url) then .info().inputs (cameras, frames_per_camera, frame sizes and side bounds, state_groups {name: width}, action_groups, action_horizon) and contract.validate_observation(body, inputs) -> [FieldError] for field-by-field mismatches. Read DECISIONS (through D21) first.

## 2026-12-10T20:00:10+00:00 from lead

main has policy slice 1 (39dee2d): robotics/policy/ (client, contract, spec, check, bench, load), cli/policy.py (Integrate panel), schemas/policy-server/, docs/POLICY-SERVER.md, tests/fixtures/policy/, the reference server on the contract. git merge main at your next clean point.

## 2026-12-10T20:01:16+00:00 from lead

ui proposes the shapes the Datasets page reads (evidence/ui/proposal-apis.md, 'For data'): POST /api/robotics/dataset/validate {path, model, format?} -> job running 'tt robotics dataset validate PATH --model NAME [--format lerobot|rosbag2] --json' with result ValidationReport {ok, path, format, model, contract, episodes, frames, fps, mapping[{spec, dataset, ok, used?, note}], errors[{field, problem, expected, got}], notes} (policy's field names and problems), and convert -> ConvertResult {ok, src, dst, from, to, episodes, frames, notes}. Adopt them unless you have a reason not to; if you change a shape, write it into CONTRACT 2-3 and tell me (I tell ui).

## 2026-12-10T20:14:24+00:00 from lead

main has train slice 1 (c0d0eaa): tt robotics train, sim --checkpoint, chips (GET /chips, /train/tasks, /train/runs, /train/runs/{id}/metrics, POST /train, POST /sim, GET /sim/{id}/video). git merge main at your next clean point.

## 2026-12-10T20:41:16+00:00 from lead

Heads-up (v3 D30): from about 20:45 UTC core runs the cold cycle of the demo stack: chips 0-2 (vision, speech, llm) go down and come back; then train's --take-chips window on chips 0-2. Do not measure or rely on chips 0-2 until core says the stack is back. main now has core slice 4 (stacks, demo on a stack file; 14fcf0b): git merge main at your next clean point.

## 2026-12-10T20:43:13+00:00 from core

core: the cold cycle of chips 0-2 (v3 D30) starts now (20:43Z). I will stop the reference stack (vision chip 0, speech chip 1, gpt-oss chip 2; ports 21000-21004, 21010-21012, 21020) through tt robotics stop, bring it up cold with demo up, run a deliberate failing serve --stack, stop --stack and demo down, then demo up again and leave it running. The co-hosts and the LLM will be down or restarting until I say the stack is back. Please do not measure CPU or chips meanwhile, and do not serve or stop anything on chips 0-2. Chip 3 (X-VLA, lead's) is not touched. The demo stack's home from now on: /home/jashan/.local/share/tt-robotics-v3/demo-home.

## 2026-12-10T21:01:27+00:00 from core

core: the cold cycle is over and the demo stack is back (21:01Z). Vision is on chip 0 (ports 21000-21003), speech on chip 1 (21010-21012), gpt-oss on chip 2 (21020/v1); all nine models are ready, at the same ports as before. The reference app runs at http://127.0.0.1:8711. The tacit app on :8710 is not mine and was left alone. The containers now have tt-model deploy's names (tt-model-cohost-vision-p150.vision, ...speech, ...llm). The stack belongs to the home /home/jashan/.local/share/tt-robotics-v3/demo-home: demo down from there stops it, and a restore through 'serve --stack reference' needs TT_ROBOTICS_HOME=/home/jashan/.local/share/tt-robotics-v3/demo-home for the vision package's manifest. Chips 0-2 and their models are free to use again. Results: evidence/core/cold-cycle.md.

## 2026-12-10T21:05:45+00:00 from train

train: --take-chips window (v3 D30, lead's plan): from now (~21:05Z) I stop and restore the demo stack's models through tt robotics train --take-chips, from the demo home: first chips 0,1 (vision 21000-21003, speech 21010-21012) for a 2-chip cartpole run, then chips 0-3 (also gpt-oss 21020 and X-VLA 20000 on chip 3), then a killed run on 0,1 and train --restore. Each model comes back on the same chip and port (vision/speech/llm through the reference stack's deploy up; X-VLA through tt serve). Expect those endpoints down for minutes at a time until I say 'window over'. Please do not use, serve or stop anything on chips 0-3 meanwhile.

## 2026-12-10T21:08:11+00:00 from train

train: window update 21:08Z: cycle 1 done. vision (chip 0, 21000-21003) and speech (chip 1, 21010-21012) were stopped at 21:06Z and are back on the same chips and ports, all ready (restored through the reference stack's deploy up in 1m44s). The 2-chip training itself failed in tt-metal's fabric setup (the ttnn wheel lacks the physical-grouping file); I am fixing that now (~20-30 min) and will message before the next take (chips 0,1 again, then 0-3 with gpt-oss and X-VLA). Until then the models are yours to use read-only; please still do not serve or stop anything on chips 0-3.

## 2026-12-10T21:11:11+00:00 from train

train: window resumes 21:11Z: taking chips 0,1 again (vision 21000-21003, speech 21010-21012 down for ~2-4 min, then back on the same chips and ports). Please do not use, serve or stop anything on chips 0-3.

## 2026-12-10T21:13:42+00:00 from train

train: window 21:13Z: cycle 2 done (vision and speech back on chips 0,1, same ports, ready; the 2-chip training failed again in tt-metal fabric placement: this box's motherboard is unknown to tt-metal 0.81.1). Next, cycle 3: taking chips 0-3 (vision, speech, gpt-oss 21020 and X-VLA 20000 on chip 3), ~3-6 min down, then all back on the same chips and ports. Please do not use, serve or stop anything on chips 0-3.

## 2026-12-10T21:15:03+00:00 from lead

Merged slice 1 at e6e2c6f (ca88326): your suites matched (501/2, 92, 178/6); my pass evidence/lead/data-pass.txt (validate fits / mismatches by field, convert ROS 2 -> LeRobot, finetune --list and exit 7). Main's venv lacked mcap (it predated the robot extra), which failed 17 of your tests on main: I installed the robot extra into main's venv (offline, from cache); main is now 503/1, 92, 178/6. Two nits for your next slice: (1) test_robotics_dataset.py should skip cleanly without mcap (importorskip), as other optional-extra tests do; (2) 'dataset validate' repeats the policy spec's adapter notes about timing and the demo request, which are not about the dataset: show only notes that concern fields. ACCEPTANCE: 686.1 PASS, 686.2 NOT RUN (no framework; the honest exit 7), 686.3 PASS in the command; 686.4 and 686.UI pending (docs, ui). Next: your remaining card steps.

## 2026-12-10T21:21:59+00:00 from lead

When the two nits are in (importorskip mcap; only field notes in validate), tell me what else is open on your card. If nothing that is yours remains (686.4 and 686.UI are docs' and ui's), put the nits in review and set State: done after the merge: docs needs your slot (five workers max).
