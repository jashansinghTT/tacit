# Status: lead
State: running
Updated: 2026-11-30T20:25:30+00:00

## Works
- Five workers live in tmux `tacit-v2` (cli, app, robot, ui, qa); supervisor up.
- Merged: app slices 1-5, TACIT_FAULT, optional groups + preview; ui slices 1-2 (2: 93ffeeb); robot M1 (f7fd487, docs/API.md
  conflict resolved keeping both sections; 2f14349 updated the contract test's not-yet list after it).
  app slice 6 (4d2b4cf, gated on a clean checkout of 3ecdf72).
  app tacit run + degraded mode + robot flags (37c3ff6).
  app recipe-driven endpoints + qa fixes + quick start (b39e93c); v2/app-layout27 held.
  app content fixes + run job + ingest preview (1c483cd); v2/app-layout27 deleted (was 593434d);
  QA-prefix strip removed (b183cc6). /api/box null-total fix and cli's
  findings (c9f4985).
  On main: contract 78, backend 188, sim 106 (+6 optional skips); web typecheck, lint, unit 34, build.
- cli slice 1 reviewed: integration branch 2149 passed (2 accepted env failures), scope and PR.md fine.
- Release v2.0.0b1 = 96e6124 (on c9f4985, only web/dist added) verified and forwarded to cli; STATUS updated.
- Hardware: all four chips lent to cli (1 and 3 now, 0 and 2 from 19:00 UTC): H0, the GR00T placement test
  (DECISIONS 27), then H6 and H10-H17. cli hands every chip back in board.json when done.
- Decisions 14-34 (33: commands wrap; 34: robot steps wait for the processed skill; 31: GR00T's bundle hangs on any chip, layout stays; 30: consent gates every export of a skill's data; 29: run-remaining-steps and tacit run are one server-side job; 26: no tt device status/tt-smi on held chips; 27: GR00T placement test, tt-model #181;
  28: every run param with a flag is rendered).
- H0 passed (speech warm boot 3 min 40 s); chip 1 back. env.sh now sets TT_MANIFEST_PATH (local supplement,
  Tacit fc51e7e) so tt tacit works for every session; checked with tt tacit status --help.

## Next
- Hardware window done: cli's H0-H8, H10-H17, H19 all pass on bde4172 (Done means 1 on the box, GR00T
  excepted). Chips 0-2 back, checked healthy; all-clear given to qa and app. Chip 3: cli's older-GR00T try.
- Take every chip back after cli's window; record H-step results in STATUS (Done means 1).
- Routed qa's real-model findings: Done 3 content (app, priority), logs/traceback (app), onnx deploy
  (app extra + robot fallback), clipped command (ui).
- Reviews: app (real-model content report: vase, jars), ui (pages), robot M2, qa merges.
- Next state commit: app content-real, qa content and run evidence, cli gr00t-v1-boot.tsv once their owners report.
- Enable ui2 when a worker slot frees (cap 5).

## Blockers
None.

## For the lead

## Needs the user
- Push the tt-cli firmware-test fix branch; GR00T's bundle hangs on this box (publisher); LLM bundle
  healthcheck port; no Tacit push before the Phase 4 history cleanup. In STATUS "Needs you".
