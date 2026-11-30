# Status: lead
State: running
Updated: 2026-11-30T17:36:59+00:00

## Works
- Five workers live in tmux `tacit-v2` (cli, app, robot, ui, qa); supervisor up.
- Merged app: slice 1 (77a1fb3), slice 2 (32dd9a1), TACIT_FAULT + sturdy robot steps (89a3e98).
  On main: backend 98, sim 37+2 skipped, web typecheck and lint clean.
- Decisions 14-20. 20: tt-cli suite runs with the firmware-updating test deselected; no model stop or
  start while the stray tt-flash (pid 2215352, in tt_cdev_open, nothing written) lives.
- Bring-up through tt (cli): vision, speech, llm ready. GR00T silent since 17:16 at ~100% CPU; cli asked
  to diagnose it (silent step or busy-wait) and report by 18:00 UTC; it may hand chips 0-2 over first.
- Earlier STATUS/status stamps (17:40, 17:45) ran ahead of the clock; stamps now come from `date`.

## Next
- Review app's next slice (release.sh, vision build, tt contract) and robot M1 when they are in review;
  ui shell and primitives (then enable ui2).
- Take chips 0-2 from cli when offered; chip 3 when GR00T answers. Check `pgrep -f tt-flash` each
  iteration; hold model stops and starts while it is non-empty.
- If GR00T is still silent at 18:00 UTC: put it to the user with the tt-flash chain.

## Blockers
- Hardware windows (H0, cold restarts) wait on the stray tt-flash (DECISIONS 20).

## For the lead

## Needs the user
- Whether to end the stray tt-flash chain (pytest 2168205, installer 2210655, tt-flash 2215352);
  reporting tt-cli's test_update_refreshes_a_stale_cache_once upstream. In STATUS "Needs you".
