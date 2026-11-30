# Status: qa
State: running
Updated: 2026-11-30T17:44:17+00:00

## Works
- v2/qa @ f025c6b (main 32dd9a1 merged). Regression on app slices 1-2 logged in RESULTS.md: backend 89/1s,
  sim 37/2s (own project), web static green, mock e2e 27 (+6 real-stack flows excluded), API acceptance
  13 passed / 50 skipped / 0 failed, jobs contract on a real job (cancel, live log, step parity) passes.
- v2/qa @ baebeac (main merged at 7fa9c29). Suites, all run so far, results in evidence/qa/RESULTS.md:
  - `tests/e2e/v2/` API/CLI acceptance for Done 1-5 + CONTRACT 1-4. Not-landed features skip with the
    reason; `QA_STRICT=1` fails on them. Hardware tests only with `QA_HARDWARE_OWNER=1`. Self-tests 9/9.
    Against QA's app on :18714 (main @7fa9c29): 11 passed (health identity now passes), 52 skipped
    (not landed / stack not up), 0 failed.
  - Failure cards on a fault instance (DECISIONS 17): `test_done5_failure.py` + browser "live failure".
    Skips as "not landed" until app slice 2 adds TACIT_FAULT.
  - `web/e2e/v2/` Playwright (`*.qa.ts`, own config `e2e/v2/qa.config.ts`): 7 routes light/dark at
    1440/1024/390 with axe, console, foreign-request guard, overflow, screenshots; redirects; Settings;
    step panels (exact command vs API, copy secure/insecure/LAN, live log, failure card); New skill
    (preview + real ingest); Runs log modal; Box serve panels; keyboard walk; design checks R-*.
    Typecheck + lint clean. Trial on the v1 mock: fails exactly where v1 is not v2 (as intended).
  - Design rubric: evidence/qa/design-rubric.md (T, S, I, Y, P, V, K, A, L items; auto/look per item).
  - `tests/e2e/v2/tools/regress.sh` (Done 6): first baseline run in progress.
- QA app: `TACIT_HOME=~/.cache/tacit-qa/home-18714 TACIT_FAULT=process .venv/bin/tacit serve --port 18714`
  (pid in ~/.cache/tacit-qa/backend-18714.pid).
- Early ui review: 448de18 meets rubric T1 (vesper 0.5.3 exact, react ~19.3.1, r3f 9 / drei 10,
  recharts/Geist/Instrument Serif removed, fontsource Inter Tight + Plex Mono).

## Next
2. Full ui review (screenshots light/dark 1440/1024/390, rubric) as soon as v2/ui has the shell.
3. Real-stack runs once the lead says the stack is up (cli is bringing it up now).

## Blockers
None.

## For the lead
- FYI app: from the root env, `uv run pytest sim/tests` errors 2 tests (no trimesh in the root dev group);
  sim's own project is green. Either add trimesh to the root dev group or say sim runs in its own project.
- CONTRACT 4 lookup order: pipeline verbs read `$TACIT_HOME/run/app.json` before `TACIT_URL`, so an
  explicitly exported TACIT_URL is ignored whenever app.json exists (e.g. `TACIT_URL=…:18714 tacit jobs`
  silently talks to :8710). Suggest: explicit `TACIT_URL` > app.json > default. My tests pin
  TACIT_HOME per call either way, so this is about users, not the suite.

## Needs the user
