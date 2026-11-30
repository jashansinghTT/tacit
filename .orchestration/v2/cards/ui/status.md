# Status: ui
State: running
Updated: 2026-11-30T22:31:05+00:00

## Works
- Slice 4 in review at **2a59cd6** (handoff.md; worktree clean at that sha; merges clean into main f9416c0,
  which has no web changes since). The lead's 22:07 blocker is fixed in 71dae4b: a Stop that landed while a
  sim run was still starting read "Not started" and the late POST /run still opened the stream; runStream
  now uses a generation counter (unit tests for three races fail on the old code), the mock can stream
  faster than real time (tacit.mock.simspeed) and the test checks the state sequence, not a time window.
- Gates at 2a59cd6 from a cold Vite: typecheck, lint, build green; vitest 57/57; 0 mock strings, 0 remote
  fonts, 0 .mp4 in dist; robot.spec --repeat-each=5 25/25 at load 17-35; full smoke 102/102 at load 22-8.
  Evidence evidence/ui/slice4/ (gates.txt, e2e-smoke.txt, robot-spec-after-fix-x5.txt,
  robot-preview-before-fix-x5.txt). My servers are stopped.

## Decisions (mine, this slice)
- Run panel restores its job from GET /api/jobs?kind=run&skill_id=…&limit=1 (the skill step does
  not name it), and waits while another step of the skill runs ("Needs: 06 Export to finish").
- Only supported options offered: export lerobot / lerobot-v21 / npz; dataset source not shown.
- Mock offers run_all only once the skill is processed (the app offers it before too); the UI
  shows whatever the backend sends.
- Earlier slices' decisions are in handoff.md history and DECISIONS.

## Next
- After review: rebuild the webcam capture on Vesper (New skill's last v1 island); Watch trial N on robot
  M3's route (now on main, d817ba0); Soak from the deploy step.

## Blockers
- None.

## For the lead
- Slice 4 ready: merge 2a59cd6. Timestamps here now come from date -u.

## Needs the user
- Nothing.
