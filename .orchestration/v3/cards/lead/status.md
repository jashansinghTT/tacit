# Status: lead

State: running
Updated: 2026-12-14 18:49 UTC

## Works

Round 1 done (v2.1.0b1, DONE-2.1.0b1). Round 2 (UX, v3 D37-D42) set up by the planning session.

- 18:37-18:38 UTC: first loop of round 2. Read PLAN "Round 2", D37-D42, ACCEPTANCE U1-U8, board (core, onboard, ui
  enabled; chips 0-2 lead, 3 core). No STOP/DONE (round-1 marker kept as DONE-2.1.0b1). core, onboard, ui started at
  18:37:52, each on step 1; nothing in review; no messages but the planner's. Read-only 18:38: 21000/21010/21020/20000
  /health 200; :8710 (2.0.0b2, pid 4189498) and :8711 (release, pid 150580) both 200; X-VLA, vision, speech, LLM up 3
  days; 235 GB free. Main checkout: the contract fixtures are clean again; an untracked cache/ remains (U8, core's).

- 18:40-18:41 UTC: ui 18:40 asked for two API shapes for U6 (evidence/ui/r2/proposal-apis.md on v3/ui). Decided D43:
  GET /serve/preflight (core; POST /serve refuses 409 'preflight' before any job; job result carries it) and GET /first
  (onboard, own module robotics/first_api.py, added to its task scope); ui's shapes are the starting contract, written
  in CONTRACT 3; owners may refine and tell me, I relay to ui. Told core, onboard, ui.

- 18:49-18:49 UTC: core 18:49 (step 1 in progress: `home`, `home migrate`, `ui --replace`) asked who adds the doc lines
  test_docs_help needs. D44: core adds the minimal reference entries and the GUIDE row itself (docs not enabled yet;
  docs rewrites prose later); `home` is a utility next to `ui`, not a stage verb; `ui --replace` stops only a process
  that answers as a TT-Robotics app on 8710-8729, never a model, shown in a test. Same rule sent to onboard.

## Next

Run the loop for round 2: review core, onboard and ui slices; enable docs and qa when core and onboard land; then v2.1.0b2, the cli pin bump, the team tt rebuilt, the app restarted, DONE.

## Blockers

None.
