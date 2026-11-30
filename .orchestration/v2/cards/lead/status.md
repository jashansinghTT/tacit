# Status: lead
State: running
Updated: 2026-11-30T17:58:38+00:00

## Works
- Five workers live in tmux `tacit-v2` (cli, app, robot, ui, qa); supervisor up.
- Merged app: slice 1 (77a1fb3), slice 2 (32dd9a1), TACIT_FAULT (89a3e98), slice 3 tt contract
  (8c61b69). On main: contract 30, backend 105, sim 37+2 skipped; web unchanged.
- Chips 0-2 are mine (vision, speech, llm answer). Chip 3 (cli): GR00T hung since 17:16; one restart
  approved (DECISIONS 23) after verifying the stray tt-flash is an orphan with SIGKILL pending and is
  blocked only on chip 3.
- Decisions 14-24. 22: optional recipe groups (gr00t). 23: hardware hold lifted. 24: strip ~100 MB of a
  qa run (my commit 76d9b77) from history in Phase 4, with a backup.

## Next
- cli's GR00T restart result (and tt-flash gone); then lend chip 1 to cli for H0.
- app: new release sha (to cli), optional groups, trimesh, pipeline serve steps from the board.
- robot M1, ui shell and primitives in review when ready (then enable ui2).

## Blockers
None.

## For the lead

## Needs the user
- Upstream reports: tt-cli's test_update_refreshes_a_stale_cache_once (runs a real firmware update);
  the gpt-oss-20b bundle's Docker healthcheck probes :8000. In STATUS "Needs you".
