# Status: qa
State: done
Updated: 2026-12-01T00:47:02+00:00

## Works
- 00:47Z merge gate met on the final release v2.0.0b1 = 39835f2 (main fe2ea6d). **v2/qa at 32686ed**, worktree clean;
  handoff.md written. One page: evidence/qa/SUMMARY.md; details: RESULTS.md (FINAL entries).
- API through tt (runs/20261130T235604Z-api, fresh home): 65 passed, 5 failed (Done 2 on GR00T alone), 3 skipped.
  Done 3 all pass (ingest 91 s). Done 4 realistic: test-id 99/100 [94.6, 99.8] vs scripted 100/100 (robot-ready);
  test-ood 52/100 [42.3, 61.5] vs 99/100; consent; LeRobot v3 and MCAP; deploy parity; 5-min soak 619 episodes,
  0 errors, p99 0.57 ms; redeploy twice passes. DECISIONS 40 passes (runs/20261130T235808Z-api). Done 5 3/3 and the
  failed-job sweep on a fault instance; an interrupted job's log line through tt tacit logs.
- Browser H9 (pw/final-39835f2-real): 100 passed, 0 failed, both themes; Watch on a real eval passes; ui2 polish
  asserted; loaded failure card 2/2 on the fault instance. pw/final: 18 pages × 2 themes + walkthrough.webm (2.2 MB).
- Design rubric: every item ✓ (reviews/final-39835f2.md). Regression all green (regress/20261201T003552Z: backend
  224, sim 172, web unit 67, mock e2e 119, QA mock 104, self 11). v1 flows: F2, F5 pass; F7 ported, fails on GR00T.

## Next
- Waiting for the lead's review and merge of v2/qa. QA's app stays up on :18714 (release, home-final) for a look.

## Blockers
None.

## For the lead
- Deviations to accept or route: no tt-cli version in Settings → Box; SOP headings one size down.
- Small findings (none blocks): app: DECISIONS 40 draft title cut mid-word, "1 steps", old interrupted jobs not
  backfilled; ui: LLM-down banner names only GR00T, heading order (best practice) on 5 pages, one empty table header;
  robot/ui: Deploy reads "Not run" once a deployment stops, so the soak result is not on the page.
- F3/F4 (v1) need scripts/e2e/ui.sh's media in ~/tacit/data/e2e, off-limits to qa: not run on the release.

## Needs the user
- GR00T N1.7 on chip 3 (Done 1-2): its bundle does not come up on this box; outside the team (DECISIONS 31).
