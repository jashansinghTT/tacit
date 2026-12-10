# Status: qa

State: review
Updated: 2026-12-10 21:13 UTC

## Works

- **Slice 1 in review at v3/qa 64b6c6c** (handoff.md): tests/e2e/v3 (pytest, CLI + /api/robotics, read-only by
  default) and web/e2e/v3 (Playwright light/dark, axe). On main's code (7906456) + qa's app :8760: pytest 37 passed,
  3 opt-in skipped; browser 12 passed, 4 failed only on F2/F3 (reported, ui's). Through the team's older tt: 14
  passed, 26 not landed, 0 failed. ruff/eslint/tsc clean. Report: evidence/qa/verification-64b6c6c.md (incl.
  browser-qa verdicts: Models SHIP WITH FIXES, Model page DO NOT SHIP until F2/F3, Runs SHIP).
- Acceptance re-checked as a new user: evidence/qa/675-676-677.md (675.1-675.4, 675.UI, 676.3, 676.4, 676.UI
  confirmation, 677.1, 677.2, 677.UI, 682.2/682.UI, 683.1-683.3, 683.UI run + curl). FAIL: 683.UI field errors (F2).
- Findings F1-F9: evidence/qa/findings.md (F9 added: serve --stack reference depends on the home that built vision).
- qa's app on :8760 (pid 2202937, main 64b6c6c code, home ~/.cache/tt-robotics-qa/home-8760).

## Next

1. After train's --take-chips window: QA_LOAD rows (677.4 busy under a held TTS request, 680.2 CPU train + sim).
2. Re-read core's cold-cycle evidence for 674.2/674.3/674.5/677.3/679.1/679.2 and re-check what can be checked
   read-only; tests/e2e/v2 against the real app (reference app flows after the layout change).
3. Re-run both suites through `tt robotics` when the lead refreshes the team's tt (F1); re-test F2/F3 fixes.
4. Docs walkthrough (687.1, 679.4) when docs lands.

## Blockers

None.

## For the lead

Review slice 1 at 64b6c6c (tests only). F1 (refresh the team's tt), F2/F3 (ui), F9 (core) open.

## Needs the user

F8 (gpt-oss image healthcheck on port 8000 while it serves on 21020) is the bundle author's.
