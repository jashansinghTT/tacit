# Status: ui
State: running
Updated: 2026-11-30T21:40:00+00:00

## Works
- Slice 3 merged (548828f): Skills, Skill → Pipeline (robot results), New skill, Runs. Branch v2/ui at
  05c4bcd, main 6bfe983 merged, merges clean, web only. handoff.md has the commits and test ids.
- Checked against main's app on my scratch backend (a copy of ~/.tacit/data, :18713, models read-only):
  fixed a crash on real export results (validation detail is the LeRobot report object), real train
  shapes (seed ids, checkpoint rows), the run job's real stages and `--from`, the empty-samples case.
- qa's flake: e2e global setup warms the 27 lazy modules on the Vite dev server (2.3 s).
- Tests at 05c4bcd from a cold Vite: typecheck, lint, build green; vitest 40/40; 0 mock strings and
  0 remote fonts in dist; Playwright 99/99 (80 smoke incl. axe light/dark + 19 screenshots).
  Evidence: evidence/ui/slice3/ (e2e.txt, gates.txt, every route light/dark, real/ real backend).
- My servers are stopped (mock vite 5719 is Playwright's, started and stopped per run).

## Decisions (mine, this slice)
- Run panel restores its job from GET /api/jobs?kind=run&skill_id=…&limit=1 (the skill step does
  not name it), and waits while another step of the skill runs ("Needs: 06 Export to finish").
- Only supported options offered: export lerobot / lerobot-v21 / npz; dataset source not shown.
- Mock offers run_all only once the skill is processed (the app offers it before too); the UI
  shows whatever the backend sends.
- Earlier slices' decisions are in handoff.md history and DECISIONS.

## Next
- Slice 4 in progress. Done on v2/ui: trial grid (2540235), Robot Lab into the pipeline + /robot redirect
  (9904b9a), cut layer (0315d95), keyboard walk + axe on new views (7bbf54e), three.js off the Skill
  page (873c2d5), run command check (0753fe2), hash steps (…), task input slot, docs screenshots (bd2c758).
- Now: lead 21:08-21:21 items: results name the command that produced them; MCAP/ONNX export with
  501 next_step; mock export text; qa H9 (alert after Retry, Runs link name, no mp4 in dist); preview
  labelled as the program's preview. Then third-party notices, web/README.md, final gates, handoff.

## Blockers
- None.

## For the lead
- Asked 21:3x: may I edit the root README.md screenshot table (outside my scope) to the new set?

## Needs the user
- Nothing.
