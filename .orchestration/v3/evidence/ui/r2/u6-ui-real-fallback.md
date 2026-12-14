# U6 fallback on the real API: a backend without core's preflight (lead 19:13Z)

When: 2026-12-14 19:25:21-19:25:30 UTC (backend up for 9 s, then stopped by its pid). Where: main's backend at `d8186be` +
onboard's `cc010f6` (GET `/api/robotics/first` on main, core's preflight not yet) from main's venv on :8740, scratch home
`/tmp/ui-main-home.Pf2S`, serving my build of `v3/ui` (`7e5d397`'s pages). Headless Chromium 1440×1000,
`u6-ui-real-fallback.mjs`, log `u6-ui-real-fallback.txt`. Read-only: the Serve dialog was opened and cancelled; nothing
was posted (the script fails any non-GET request). No window open (inbox read at 19:23). The status read probes every
served model's health, as the reference app does.

| Check | Seen |
|---|---|
| `/openapi.json` | 86 paths; `/api/robotics/first` listed, `/api/robotics/serve/preflight` not |
| `GET /api/robotics/first` (onboard, as built) | keys `version, commit, running, free_chips, error, app, ssh, try, newcomer, commands` (the D45 shape the page and the mock follow); running vision (0), speech (1), llm (2), xvla-base-p150 (3, policy); try spec/check/bench of xvla-base-p150; newcomer false |
| Models | no "try this" panel (newcomer false: X-VLA, a policy, runs); "Every chip is in use; stop one to serve another: chip 0: vision Stop · chip 1: speech Stop · chip 2: llm Stop · chip 3: xvla-base-p150 Stop" (nothing pressed) |
| Serve on changh95/GR00T-N1.6-3B-p150 (verified) | subtitle "tt serves it on a free Blackhole chip and waits until it answers."; no preflight line, no "Checking…" line; Serve enabled (`u6-real-fallback-serve-light.png`) |
| Requests | every API read 200 (`/api/jobs, /health, /pipeline, /box, /openapi.json, /robotics/models, /status, /chips, /stacks, /first`); none failed; no request for the preflight |
| Console errors | none |

So the pages work whatever order core's preflight and onboard's `/first` merge in: the preflight is not asked for until
the backend lists it.
