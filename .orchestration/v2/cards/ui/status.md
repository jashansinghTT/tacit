# Status: ui
State: running
Updated: 2026-11-30T22:35:00+00:00

## Works
- Slice 3 merged (548828f). Slice 4 on v2/ui at 438e229 (main 47d84b4 merged): trial grid, Robot Lab
  parts into the pipeline + /robot redirect, the cut layer, keyboard walk + axe on new views, three.js
  off the Skill page, results name their command ("Last run"), MCAP/ONNX exports, refusals inline with
  next step, qa H9 x3, preview relabelled, deploy status + Stop, web README, third-party notices, docs
  screenshots + README table. handoff.md has the commits.
- Gates at 438e229 from a cold Vite: typecheck, lint, build green; vitest 54/54; 0 mock strings, 0 remote
  fonts, 0 .mp4 in dist; Playwright 121/121 (102 smoke incl. axe light/dark and the keyboard walk, 19
  screenshots). Branch head 54ed470 only adds main 713ef76 (no web changes). Evidence evidence/ui/slice4/,
  self-review evidence/ui/self-review.md. My servers are stopped.

## Decisions (mine, this slice)
- Run panel restores its job from GET /api/jobs?kind=run&skill_id=…&limit=1 (the skill step does
  not name it), and waits while another step of the skill runs ("Needs: 06 Export to finish").
- Only supported options offered: export lerobot / lerobot-v21 / npz; dataset source not shown.
- Mock offers run_all only once the skill is processed (the app offers it before too); the UI
  shows whatever the backend sends.
- Earlier slices' decisions are in handoff.md history and DECISIONS.

## Next
- Slice 4 in review (handoff.md). Then: rebuild the webcam capture on Vesper (New skill's last v1 island);
  Watch trial N when robot names the v2 route (DECISIONS 38); Soak from the deploy step.

## Blockers
- None.

## For the lead
- Slice 4 ready for review (handoff.md). README table edited as agreed; four cut images deleted;
  lesson.png kept as ui2's slot. qa's 21:43 Box/Runs link names: fixed by e05280a (every dotted link).

## Needs the user
- Nothing.
