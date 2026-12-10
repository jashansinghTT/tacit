# qa slice 1: verification (ECC verification-loop) and browser-qa, v3/qa 64b6c6c

v3/qa = main 7906456 + c5b5617, dd60a3f, a7c5e0d, 068a7d6 (tests only: `tests/e2e/v3/`, `web/e2e/v3/`). Times from
`date -u`. The suites run against qa's own app on :8760 (main's code at 64b6c6c, home
`~/.cache/tt-robotics-qa/home-8760`, the real models) and main's CLI; nothing serves, stops or loads a model.

```
VERIFICATION REPORT
==================

Build:     PASS  (web: npm ci + npm run build at 20:46 UTC; python: uv sync --all-extras)
Types:     PASS  (0 errors: npx tsc -p tsconfig.node.json --noEmit, which includes e2e/)
Lint:      PASS  (0 warnings: npx eslint e2e/v3 --max-warnings 0; ruff E,F,W,B on tests/e2e/v3: all checks passed)
Tests:     PASS  (tests/e2e/v3 on main's CLI + :8760: 37/37, 3 opt-in skipped, 21:01:51-21:02:09 UTC;
                  through the team's tt (older build, F1): 14 passed, 26 "not landed", 0 failed, 21:00:33 UTC;
                  tests/e2e/v2 -m offline: 11/11;
                  web/e2e/v3 light+dark: 12/16, the 4 failures are F2 and F3 (reported product bugs), 21:02-21:05 UTC)
Security:  PASS  (0 issues: no secrets, tokens or home paths in the diff; serve checks use an uncached unverified
                  bundle with --offline; Serve/Stop dialogs opened and closed, never started)
Diff:      13 files changed, 1260 insertions (git diff main...HEAD), all under tests/e2e/v3 and web/e2e/v3

Overall:   READY for merge (tests only; no product code)
Target:    VERIFIED (QuietBox 2, main 7906456 code, the real stack after core's cold cycle; evidence below)
Next permitted step: the lead's gate; QA_LOAD rows (677.4, 680.2) after train's --take-chips window

Issues to Fix (product, not this slice): F2, F3 (ui); F1 (cli/lead: the team's tt is older than main)
```

Records: `runs/20261210T210151Z-v3/` (one file per test: commands, exit codes, output), `raw/qa-suite-64b6c6c.txt`,
`raw/qa-human-suite.txt` (the README's commands from a fresh `bash -l`), `pw-20261210T2102Z-v3/results.json`.

## browser-qa (Playwright Chromium, qa's app :8760 on main's code, X-VLA on chip 3, the reference stack)

### Models `/` — 21:02 UTC
- Smoke: 0 console errors, no failed requests, nothing leaves the box (light, dark).
- Interactions: [✓] Running rows = `/api/robotics/status`; [✓] 17 catalog rows = `/api/robotics/models` with
  Verified/Unverified; [✓] Serve on an unverified bundle asks (checkbox, Start disabled) and names
  `tt robotics serve ID`; [✓] Logs: real lines and `tt robotics logs NAME --follow`; [✓] Stop names its command
  (closed, not started); [✓] keyboard: Serve reached with Tab (visible 3 px focus ring), Enter opens, Escape closes.
- Visual: [✓] light and dark consistent; [✓] 375 and 768 px: no page overflow (tables scroll in place; at 375 px
  Health and actions are off to the right); [✗ nit] raw backticks in stack descriptions, "0/9 MODELS" pill (F5).
- Accessibility: axe WCAG 2.2 AA: 0 violations, light and dark, page and both dialogs.
- **Verdict: SHIP WITH FIXES** (nits F5, 0 blockers).

### Model `/models/:name` (X-VLA) — Overview, Spec, Check, Sim
- Smoke: 0 console errors except F2's crash and the Sim tab's expected 501.
- Interactions: [✓] Overview = the status row, log and follow command; [✓] Spec = `/api/robotics/spec` (cameras,
  actions, reduced contract); [✓] Check: `tt robotics check xvla-base-p150` as a job, passed, client/server/device
  timings, the curl; [✗ BLOCKER] a wrong observation crashes the page (F2); [✗] Sim's 501 line names a command that
  exits 2 (F3); [✗ nit] Check copy says /demo and an expected output for a reduced server (F4).
- Visual: [✓] light and dark; [✓] 375/768 px no overflow.
- Accessibility: axe 0 violations on Spec, Check (after a run) and Sim, light and dark.
- **Verdict: DO NOT SHIP** until F2 (blocker) and F3 are fixed; nits F4, F5.

### Runs `/runs`
- [✓] the robotics jobs (`tt robotics check …`) listed with their command; axe 0 violations light and dark.
- **Verdict: SHIP.**

axe covers part of WCAG: the keyboard check above is manual, and no screen-reader pass was made.
