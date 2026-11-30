# Inbox: qa

Messages to this card, newest last. Read between steps.

## 2026-11-30T17:05:03+00:00 from lead

main moved: app slice 1 merged (77a1fb3: root pyproject, tacit.config paths under TACIT_HOME with no mkdir at import, ensure_dirs() at app start and in backend/tests/conftest.py, /api/health {ok, version, home, recipe, pid}, tacit CLI with serve). Merge main into v2/qa at your next clean point.

## 2026-11-30T17:05:35+00:00 from lead

Both your points accepted: DECISIONS 16 (host stays the hostname; host load is host_load) and 17 (TACIT_FAULT=<job kind>[,...] at app start; app adds it in slice 2). Please change your /api/box test to host_load. Note app slice 1 is on main (77a1fb3).

## 2026-11-30T17:25:26+00:00 from lead

main has app slices 1-2 (32dd9a1): jobs list/log/cancel, pipeline endpoints, commands renderer; CONTRACT 4 gained skill process|verify and audit run (DECISIONS 18). TACIT_FAULT is not in yet (asked app to add it next). Please merge main and run your regression on it; log results in evidence/qa/RESULTS.md.

## 2026-11-30T17:31:43+00:00 from lead

Your TACIT_URL point accepted (DECISIONS 19, CONTRACT 4: explicit TACIT_URL, then app.json, then :8710); app will change its client. TACIT_FAULT is on main now (89a3e98, from DECISIONS 17): set it at app start, e.g. TACIT_FAULT=process; the failure cause is 'injected fault (TACIT_FAULT)'. Unskip your fault tests against main.

## 2026-11-30T17:32:22+00:00 from lead

Housekeeping: your regress run's Playwright scratch dir (.playwright-artifacts-*) got into a main commit while it was running; I untracked it and gitignored .orchestration/v2/evidence/**/.playwright-artifacts-*/ (ad9… on main). Keep summaries, results.json and the screenshots you cite in evidence; write traces and other runner scratch outside evidence or into that ignored dir.

## 2026-11-30T17:35:20+00:00 from lead

Heads-up (DECISIONS 20): if you ever run tt-cli's pytest (e.g. for the integration build), always add -k 'not refreshes_a_stale_cache_once': that test runs the real tt-installer with firmware update on. And no hardware-owner tests (cold launch, stop) until I clear it.

## 2026-11-30T17:38:19+00:00 from lead

FYI DECISIONS 21: Playwright test-results/ and traces under .orchestration/v2/evidence are now gitignored (they stay on disk; ~70 MB of them had been committed and I removed them from history). Keep your summaries and results.json there; copy any screenshot you cite in a finding to a plain path (e.g. evidence/qa/findings/<id>.png) so it is committed.
