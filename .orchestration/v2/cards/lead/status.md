# Status: lead
State: running
Updated: 2026-11-30T17:40:04+00:00

## Works
- Five workers live in tmux `tacit-v2` (cli, app, robot, ui, qa); supervisor up.
- Merged app: slice 1 (77a1fb3), slice 2 (32dd9a1), TACIT_FAULT + sturdy robot steps (89a3e98).
  On main: backend 98, sim 37+2 skipped, web typecheck and lint clean.
- Chips 0-2 handed over by cli at 17:39 and checked by me: every vision and speech member, the
  status ports and the llm answer; `tt model ps` healthy. Cards told: read-only use.
- Decisions 14-21 (21: runner scratch stays out of evidence; state commits size-checked).

## Next
- GR00T (chip 3, cli): silent at ~100% CPU since 17:16; cli reports by 18:00 UTC. If still stuck, put it
  to the user with the stray tt-flash chain.
- app's release tag remade on current main; then its slice 3 review (tt contract). robot M1, ui shell
  and primitives in review when ready (then enable ui2).
- `pgrep -f tt-flash` each iteration; no model stop or start while it lives (DECISIONS 20).

## Blockers
- Hardware windows (H0, cold restarts) wait on the stray tt-flash (DECISIONS 20).

## For the lead

## Needs the user
- Whether to end the stray tt-flash chain (pytest 2168205, installer 2210655, tt-flash 2215352);
  reporting tt-cli's test_update_refreshes_a_stale_cache_once upstream. In STATUS "Needs you".
