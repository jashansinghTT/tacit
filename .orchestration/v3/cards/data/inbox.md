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
