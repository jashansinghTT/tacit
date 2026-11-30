# Status: robot
State: running
Updated: 2026-11-30T19:00:36+00:00

## Works
- M1 merged on main (f7fd487). Branch v2/robot merged with main again; HEAD 1d45361.
- Inbox items done: cli/robot.py uses tacit.cli.client; eval takes --baseline; robot job commands render
  through steps.preview; test checks every robot step's run.params preview to its own command.
- M2 committed: per-episode physics variation + latency (env), held-out test_ood split (spawn ring, sizes,
  slippery parts), noisy_state default observation, v1_spec for old datasets, MCAP and ONNX exports
  through one validated export (CLI + API), DAgger (CLI + API), deploy + soak, SIM_CARD.md, API.md.
- M2 sort2 realistic (noisy perception + variation): 10.9 min; test-id 98/100 (93.0-99.4) = expert 98/100;
  test-ood 60/100 (50.2-69.1) vs expert 96/100, paired -36 pts, McNemar p<0.001.
- Decision (robot): held-out latency stays in the train range: at 2+ steps the scripted expert itself
  finishes only 22/40 held-out sort2 episodes in time (recorded in SIM_CARD.md).
- Tests: sim 136 passed, 2 skipped; backend 161 passed, 1 skipped.

## Next
- Running: M2 kit3 realistic run; 30-minute soak of the sort2 M2 policy (started 18:59:42, 0 errors so far).
- Then: MCAP/ONNX export of the gate dataset/run, DAgger measurement, evidence/robot/m2.md, handoff for M2.
- Camera datasets: not in M2 (optional; software EGL is slow here); cameras keep answering 501 with the next step.

## Blockers
None.

## For the lead
- commands.GRAMMAR proposal sent (flags for task check episodes, dataset build workers/seed/source, train
  policy/device/batch/lr/dagger, eval workers, deploy port).

## Needs the user
