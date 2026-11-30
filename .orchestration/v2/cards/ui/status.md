# Status: ui
State: running
Updated: 2026-11-30T23:07:29+00:00

## Works
- Slice 5 in review at **d35021c** (handoff.md; worktree clean at it; merges clean into main 3b3e21d, no web
  changes there): Watch trial N (36edf4d), Soak (ed3019e), e2e port per worktree (9618704; alone on branch
  v2/ui-e2e-port = f2cbe04), webcam capture on Vesper (ee8258d), the last v1 code and legacy.css removed
  (f0a1c23), main merged twice (ui2's slices 2 and 3).
- Gates at d35021c from a cold Vite: typecheck, lint, build green; vitest 57/57; 0 mock strings, 0 remote
  fonts, 0 .mp4 in dist; Playwright 136/136 (117 smoke + 19 screenshots) on port 5718. Also 136/136 at
  f0a1c23. Watch checked on main's real app: the replay matched. Evidence evidence/ui/slice5/.
- My servers are stopped.

## Decisions (mine, this slice)
- Run panel restores its job from GET /api/jobs?kind=run&skill_id=…&limit=1 (the skill step does
  not name it), and waits while another step of the skill runs ("Needs: 06 Export to finish").
- Only supported options offered: export lerobot / lerobot-v21 / npz; dataset source not shown.
- Mock offers run_all only once the skill is processed (the app offers it before too); the UI
  shows whatever the backend sends.
- Earlier slices' decisions are in handoff.md history and DECISIONS.

## Next
- After review: the card's checklist is done. Open: real-stack screenshots of the capture view with a
  camera.

## Blockers
- None.

## For the lead
- Slice 5 ready: merge d35021c. The port fix alone: v2/ui-e2e-port (f2cbe04).

## Needs the user
- Nothing.
