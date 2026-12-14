# Handoff: qa slice 4 (round 2) — U6 in a real browser, on the rewritten main

Review SHA: **v3/qa 7aa834e9**, re-created from main ad4eb588 after D48 (the old v3/qa, 45dcd708, is never merged).
`git log main..v3/qa` lists only these two:
- 4cf4b9fd tracks `tests/e2e/v3/uv.lock` (made by `uv run --project tests/e2e/v3`; its v2 and e2e siblings are tracked).
- 7aa834e9 `web/e2e/v3/robotics.qa.ts`: three U6 checks against the API the page reads, read-only:
  - the Serve dialog shows the preflight before Start (`serve/preflight`): chip and port, or each holder by chip/port
    with its stop command (or why TT-Robotics does not stop it); Serve disabled while refused; a holder's Stop opens
    the Stop dialog on it and Escape closes only that one. Serve is never pressed.
  - Models with no free chip names each chip's holder (`status`, `chips`), Stop for a model, none for what tt did not
    start; Stop opens the Stop dialog and Escape closes it.
  - New here shows `/first`'s three commands only to a newcomer (each one's `--help` exits 0); hidden otherwise.

Verified: web/e2e/v3 30/30 (light and dark, axe, no console error) on qa's scratch app of main ad4eb588 installed
non-editably on :8760 (evidence/qa/r2/pw/20261214T201826Z-v3, README.md U6). eslint clean. No host name or address in
either commit.

How to run: `QA_URL=http://127.0.0.1:<app> QA_CLI=<tt-robotics of the same build> npx playwright test -c
e2e/v3/qa.config.ts` from web/. Runner traces land in `$QA_EVIDENCE/pw/<run>/test-results`: they hold the host name,
so point QA_EVIDENCE outside `.orchestration/` or delete test-results after the run.

**Merged:** exactly 7aa834e9 as 9bce2929 (lead 20:28Z; robotics.qa.ts 22 passed against :8710 = 2.1.0b2).

## Final (round 2): qa done, 2026-12-14

- Final pass on v2.1.0b2 (89faaab): **SHIP** (evidence/qa/final-r2/README.md). U1, U3-U7 PASS on the release with the
  installed tt only; U2 and U8 from main. Suites on :8710: tests/e2e/v3 57 + 3 sim passed, 8 skipped with reasons;
  web/e2e/v3 30/30; web/e2e/v2 97 passed, 25 skipped with reasons. No chip served or stopped.
- Follow-up (in STATUS, lead 20:38Z): R2-F2, `tt robotics demo run ""` answers "Method Not Allowed · POST
  /api/skills//run → 405", exit 1, instead of a usage error.
- qa's code on main: slices 1-4 (tests/e2e/v3, web/e2e/v3, the v2 checks updated for round 2). v3/qa = main c0c97739
  plus nothing; the old pre-D48 head 45dcd708 is never merged.
- Helpers stopped: the app on :8760 (scratch home), the CPU reference server on :8769, the vite preview/mock on :5179.
  Scratch state stays outside the repository (~/.cache/tt-robotics-qa: the scratch home, the scratch tool install,
  scripts).
- Evidence (evidence/qa, rounds 1 and 2): host name 0, the box's address 0, no Playwright traces or test-results
  (runner output kept outside .orchestration/). The only private addresses are Docker's own (172.17.0.1, 172.18.0.4)
  inside round 1's container-log records (raw/qa-677-logs.txt, runs/*/test_logs_*).
