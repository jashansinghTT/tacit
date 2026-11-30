# Status: lead
State: running
Updated: 2026-11-30T17:44:53+00:00

## Works
- Five workers live in tmux `tacit-v2` (cli, app, robot, ui, qa); supervisor up.
- Merged app: slice 1 (77a1fb3), slice 2 (32dd9a1), TACIT_FAULT + sturdy robot steps (89a3e98).
  On main: backend 98, sim 37+2 skipped, web typecheck and lint clean.
- Chips 0-2 handed over by cli at 17:39 and checked by me: every vision and speech member, the
  status ports and the llm answer; `tt model ps` healthy. Cards told: read-only use.
- Decisions 14-21 (21: runner scratch stays out of evidence; state commits size-checked).
- Local release v2.0.0b1 = cbc18b4 on main's history (app); git+file install verified by app, placement
  verified by me; cli told to resolve the tag at install time.
- app's real-stack check read (processing on the real models, 102 s); notes sent to app (setup 'done'
  with 0 samples; reuse by container name when installed) and qa (judge content on real samples).
- qa's regression on 32dd9a1: 0 failures. Follow-ups: trimesh to the root dev group (app); qa's
  TACIT_E2E_MOCK_PORT in web/playwright.config.ts (ui told to keep it); next regress on current main.

## Next
- GR00T (chip 3, cli): silent at ~100% CPU since 17:16; cli reports by 18:00 UTC. If still stuck, put it
  to the user with the stray tt-flash chain.
- app slice 3 review (tt contract), with release.sh, vision build and CLI output. robot M1, ui shell
  and primitives in review when ready (then enable ui2).
- `pgrep -f tt-flash` each iteration; no model stop or start while it lives (DECISIONS 20).

## Blockers
- Hardware windows (H0, cold restarts) wait on the stray tt-flash (DECISIONS 20).

## For the lead

## Needs the user
- Whether to end the stray tt-flash chain (pytest 2168205, installer 2210655, tt-flash 2215352);
  reporting tt-cli's test_update_refreshes_a_stale_cache_once upstream. In STATUS "Needs you".
