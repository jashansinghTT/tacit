# Status: robot
State: running
Updated: 2026-11-30T20:38:13+00:00

## Works
- M2 gate met (evidence: ~/tacit/.orchestration/v2/evidence/robot/m2.md; handoff.md next to this file).
  Branch v2/robot at 01050e1 (merged main 6bfe983, clean; suites re-run after the merge).
  - test-ood reported: sort2 59/100 vs expert 97/100 (paired -38, p<0.001); kit3 76/100 vs 91/100
    (-15, p=0.003); test-id sort2 98/100, kit3 94/100.
  - MCAP round trip on the full sort2 gate dataset (812 files, 2.45M messages); 30-minute soak 0 errors
    (888,746 queries, p99 3.94 ms); SIM_CARD.md.
  - Also: DAgger (measured; off by default), consent on exports, DECISIONS 34, v1 cancel fix, torch fallback.
  - Tests at 01050e1: sim 141 passed, 2 skipped (with TACIT_LEROBOT_PYTHON); backend 199 passed, 1 skipped.

## Next
- After review: M3 (GR00T baseline when chip 3 answers, human-demo export, ZeroMQ bridge, Isaac scripts).

## Blockers
None.

## For the lead
- Review/merge M2 (v2/robot at 01050e1). Note: I edited app's test_jobs.py stub test to force the stub path
  (details in handoff.md). Suggestion: tacit.cli.client.call could show detail.next_step for all errors.

## Needs the user
