# Status: lead
State: running
Updated: 2026-11-30T18:32:39+00:00

## Works
- Five workers live in tmux `tacit-v2` (cli, app, robot, ui, qa); supervisor up.
- Merged: app slices 1-5, TACIT_FAULT, optional groups + preview; ui slice 1; robot M1 (f7fd487, docs/API.md
  conflict resolved keeping both sections; 2f14349 updated the contract test's not-yet list after it).
  On main: contract 37, backend 155, sim 106 (+6 optional skips); web typecheck, lint, unit 34, build.
- Release v2.0.0b1 = fc51e7e (on a38a649) verified and forwarded to cli.
- Hardware: chips 0 and 2 mine; chip 1 lent to cli for H0; chip 3 free (GR00T stopped after two identical
  hangs). Full-stack window for H5-H17 from 19:00 UTC (announced to cli, qa, app).
- Decisions 14-25.

## Next
- At cli's request (after 19:00): lend chips 0-2 for H5-H17 in board.json; take every chip back after.
- Reviews: app (GRAMMAR test, slice 6, tacit run), ui (fixes, data layer, pages), robot M2, qa merges.
- Enable ui2 when a worker slot frees (cap 5).

## Blockers
None.

## For the lead

## Needs the user
- Upstream reports (tt-cli firmware-updating test; gpt-oss bundle healthcheck port); no push before the
  Phase 4 history cleanup (DECISIONS 24). In STATUS "Needs you".
