# Status: lead
State: running
Updated: 2026-11-30T18:13:06+00:00

## Works
- Five workers live in tmux `tacit-v2` (cli, app, robot, ui, qa); supervisor up.
- Merged: app slices 1-3 and TACIT_FAULT (77a1fb3, 32dd9a1, 89a3e98, 8c61b69); ui slice 1 (2698528).
  On main: contract 30, backend 105, sim 37+2; web typecheck, lint, unit 34, build; web/dist rebuilt.
- Chips 0-2 mine (vision, speech, llm answer). Chip 3 (cli): GR00T stopped through tt, the stray tt-flash
  exited with it; GR00T being served again.
- Decisions 14-25. 25: edited-param previews from a backend endpoint, not a UI flag map.
- Release v2.0.0b1 = 04c9a97 (on 8c61b69) forwarded to cli; ui2 worktree ready (v2/ui2 at 2698528).

## Next
- cli: GR00T boot result; then lend chip 1 for H0.
- Enable ui2 when a worker slot frees (cap 5).
- Reviews as cards go to review: robot M1, app optional groups + preview, ui fixes and pages.

## Blockers
None.

## For the lead

## Needs the user
- Upstream reports (tt-cli test that updates firmware; gpt-oss bundle healthcheck port); no push before the
  Phase 4 history cleanup (DECISIONS 24). In STATUS "Needs you".
