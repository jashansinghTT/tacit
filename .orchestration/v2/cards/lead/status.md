# Status: lead
State: running
Updated: 2026-11-30T17:45:00+00:00

## Works
- Five workers live in tmux `tacit-v2` (cli, app, robot, ui, qa); supervisor up.
- Merged app: slice 1 (77a1fb3), slice 2 (32dd9a1), TACIT_FAULT + sturdy robot steps (89a3e98).
  On main: backend 98, sim 37+2 skipped, web typecheck and lint clean.
- Decisions 14-20. 20: tt-cli's suite runs with the firmware-updating test deselected; no model is
  stopped or started while the stray tt-flash (pid 2215352, blocked in tt_cdev_open, nothing written)
  lives. LEAD.md step 3 updated to match. cli, app, qa told.
- Bring-up through tt (cli): vision, speech, llm ready; gr00t compiling (R state, ~99% CPU).

## Next
- Take the chips from `cli` once GR00T answers. Hold every hardware window that stops or starts a
  model until `pgrep -f tt-flash` is empty; check it each iteration.
- Review app's next slice (release.sh, pinned vision build, tt contract), robot M1, ui shell and
  primitives (then enable ui2).

## Blockers
- Hardware windows (H0, cold restarts) wait on the stray tt-flash (DECISIONS 20).

## For the lead

## Needs the user
- Whether to end the stray tt-flash chain (pytest 2168205, installer 2210655, tt-flash 2215352);
  reporting tt-cli's test_update_refreshes_a_stale_cache_once upstream. In STATUS "Needs you".
