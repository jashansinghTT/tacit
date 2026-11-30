# Status: lead
State: running
Updated: 2026-11-30T18:23:26+00:00

## Works
- Five workers live in tmux `tacit-v2` (cli, app, robot, ui, qa); supervisor up.
- Merged: app slices 1-5, TACIT_FAULT, optional groups + preview (77a1fb3, 32dd9a1, 89a3e98, 8c61b69, 84b80f7, a38a649); ui slice 1 (2698528).
  On main: contract 37, backend 125, sim 37+2; web typecheck, lint, unit 34, build; web/dist rebuilt.
  app 4-5 was gated on a clean checkout (its worktree had uncommitted work).
- Chips 0-2 mine (vision, speech, llm answer). Chip 3 (cli): GR00T hangs at the same point on both boots;
  stray tt-flash exited. Sent cli the lead that the bundle (b721b26, image 2 weeks old) is newer than v1's.
- Decisions 14-25. 25: edited-param previews from a backend endpoint, not a UI flag map.
- Release v2.0.0b1 = 04c9a97 (on 8c61b69) forwarded to cli; ui2 worktree ready (v2/ui2 at 2698528).

## Next
- cli: GR00T on the v1-era revision (one try) or chip 3 left free; then lend chip 1 for H0.
- Enable ui2 when a worker slot frees (cap 5).
- app: release sha on the new main (to cli), GRAMMAR-vs-CLI contract test, slice 6.
- Reviews as cards go to review: robot M1, ui fixes and pages.

## Blockers
None.

## For the lead

## Needs the user
- Upstream reports (tt-cli test that updates firmware; gpt-oss bundle healthcheck port); no push before the
  Phase 4 history cleanup (DECISIONS 24). In STATUS "Needs you".
