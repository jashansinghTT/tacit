# onboard slice 1: ECC verification loop (v3/onboard c8bb2d0)

Run 2026-12-14 18:57-19:15 UTC in `~/tacit-wt/v3-onboard` with its own `.venv` (CONTRIBUTING's recipe, versions
pinned to main's venv: fastapi 0.165.0, opentelemetry-api 1.45.3) and its own `web/node_modules` (`npm ci`).

```
VERIFICATION REPORT
==================

Build:     PASS   web: npm run build (tsc -b && vite build) exit 0, web/dist ignored, tree clean. The backend has no
                  build step beyond the editable install.
Types:     PASS   web: npm run typecheck (tsc -b --noEmit) 0 errors. Python: NOT APPLICABLE, the repository runs no
                  type checker.
Lint:      PASS   web: npm run lint (eslint --max-warnings 0) clean. Python: ruff 0.17.7 --isolated,
                  E,F,W,B,I,UP,RUF at 120 columns: the new files (cli/first_screen.py, robotics/first_api.py,
                  tests/test_first_screen.py) report only the I001 that isolated mode reports for every test file;
                  the 9 edited files have the same finding counts as at 522e241 (none added).
Tests:     PASS   on c8bb2d0: backend/tests 615 passed, 2 skipped (165 s; suite-backend-c8bb2d0.txt; baseline
                  at 522e241 590 passed, 2 skipped: +25 new); tests/contract 97 passed (baseline 96: +1);
                  web unit (vitest) 104 passed; mock browser suite, project smoke: 166 passed (6.3 min,
                  web-smoke-mock.txt), incl. studio.spec.ts 8/8 with the changed line 67. Coverage: not measured
                  (no coverage tooling in the repository); every new function has a direct test.
Security:  PASS   no keys, tokens or passwords in the diff; no /home/<user> path in a tracked file; the test's SSH
                  addresses are RFC 5737 documentation addresses (the real ones were rewritten out of the two
                  unpushed commits that had them, before review)
Diff:      15 files (+629 −22), 4 commits on main 522e241. In the card's scope: cli/__init__.py, cli/demo.py, cli/verbs.py,
                  commands.py, backend/tests/; added by the lead: robotics/first_api.py (D43),
                  web/src/lib/mock/commands.ts + web/e2e/studio.spec.ts:67 (D45); outside, OK'd: cli/stack.py
                  (4 lines at the end of `up`, D45), docs/robotics/demo.md (one table row, D44); new:
                  cli/first_screen.py, tests/test_first_screen.py. Merges cleanly with main 905e7ea and with
                  v3/core 47825b0 (on that merged tree this card's tests pass: 102 + grammar 46).

Overall:   READY for review
Target:    VERIFIED on this box from a plain bash -l through the team's tt: U4 (first screen; over SSH and
           without; 0.49 s; no chip node opened per strace; --help identical to the release) and U5 (demo ingest,
           demo run SKILL --preset quick, demo skill ingest on the release app :8711, lead OK'd) — U4-U5-human.md.
           NOT PERFORMED yet: `ui` and `demo up` on the box, and U4/U5 with no TT_ROBOTICS_* variable against
           the app core's detection finds (they need core's one-home slice on main; from a checkout today `ui`
           would start a second app).
Next permitted step: the lead's gate on c8bb2d0; then this card's slice 2 after core's slice is on main.
```

Notes

- The contract suite rewrites three tracked fixtures (`tests/contract/status_*.json`) on every run (U8, core's fix);
  each run here was followed by `git checkout` of those three files, so the branch does not carry them.
- The first full backend run (18:50Z, before the address rewrite) was 613 passed, 2 skipped (`suite-backend-1.txt`);
  da30c1b: 613 passed, 2 skipped and contract 97 (`suite-*-da30c1b.txt`).

# onboard slice 2: ECC verification loop (v3/onboard 324777b = main 15b5f50 + 1 commit)

Run 2026-12-14 19:33-19:43 UTC in `~/tacit-wt/v3-onboard`, same `.venv`.

```
VERIFICATION REPORT
==================

Build:     NOT APPLICABLE  no web or packaging change (cli/first_screen.py and its test only)
Types:     NOT APPLICABLE  the repository runs no Python type checker
Lint:      PASS   ruff 0.17.7 --isolated, E,F,W,B,I,UP,RUF at 120 columns on both changed files: only the I001 isolated
                  mode reports for every test file
Tests:     PASS   backend/tests 647 passed, 1 skipped (188 s; suite-backend-324777b.txt); tests/contract 99 passed
                  (suite-contract-324777b.txt); the tree stays clean after both (core's U8). test_first_screen.py 23
                  (+3 new: another home's app with ui --replace and the ssh line, this home's app of another version,
                  the D44 old home; −1: the app.json fallback core's status made dead)
Security:  PASS   no keys, tokens or passwords; RFC 5737 addresses and a made-up user only in the test
Diff:      2 files (+52 −35), in scope: backend/tt_robotics/cli/first_screen.py, backend/tests/test_first_screen.py

Overall:   READY for review
Target:    VERIFIED on this box, no TT_ROBOTICS_* variable (slice2-human.md): the first screen and ui name the app on
           :8710 with the ssh line over SSH; ui and demo up start nothing beside it; demo ingest and demo run SKILL
           --preset quick on it. NOT PERFORMED on the box: the D44 old-home line (no old home here since core's
           migration; covered by a test).
Next permitted step: the lead's gate on 324777b.
```
