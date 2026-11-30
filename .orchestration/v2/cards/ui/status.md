# Status: ui
State: done
Updated: 2026-11-30T23:56:48+00:00

## Works
- Card checklist done (slice 5 merged as e4e9ea8). Docs task from the lead (23:54, time-boxed 30 min) in
  review: **b10aefc** on branch v2/ui-demo (from main b37ee98; the worktree is on that branch, clean at it):
  docs/DEMO.md rewritten for v2, only that file. About 6 minutes: start (tt launch tacit / tt tacit status,
  tt tacit setup), New skill from a sample with expert, consent and its command, step 01 with its chips,
  live log and command, Lesson tab and the player (Watch, Practise, Ask the expert), the robot steps with
  Wilson intervals, the held-out split and Watch ("matches the evaluated trial"), export only with consent,
  Box with its tt serve commands; "If something goes wrong" (degraded, GR00T optional and down, DECISIONS
  37); honest talking points (simulation only; held-out 52/100 vs the expert's 99/100 in qa's release check).
  Labels checked against main's code; no tests apply (docs only).

## Decisions (mine, this slice)
- Run panel restores its job from GET /api/jobs?kind=run&skill_id=…&limit=1 (the skill step does
  not name it), and waits while another step of the skill runs ("Needs: 06 Export to finish").
- Only supported options offered: export lerobot / lerobot-v21 / npz; dataset source not shown.
- Mock offers run_all only once the skill is processed (the app offers it before too); the UI
  shows whatever the backend sends.
- Earlier slices' decisions are in handoff.md history and DECISIONS.

## Next
- Nothing on my card after this review.

## Blockers
- None.

## For the lead
- Demo script ready: merge b10aefc (branch v2/ui-demo).

## Needs the user
- Nothing.
