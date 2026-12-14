# U6 on the real API: the Serve dialog's preflight and Models with no free chip, as a person, light and dark

When: 2026-12-14 19:52:43-19:52:59 UTC (backend up 16 s, stopped by its listener's pid). Earlier runs at 19:36:52 and
19:38 (browser-qa) the same. Where: main's backend at `ab15e61` (core's preflight `15b5f50` + `4b3e7c2`, onboard's
`/first` `cc010f6` + slice 2) from main's venv on :8740, scratch home `/tmp/ui-main-home.Pf2S`, serving my build of
`v3/ui` `43b51bd` (`index-DMkOhVdu.js`; `6f928a1` adds only a type and mock data). Headless Chromium 1440×1000,
`u6-ui-real.mjs`, log `u6-ui-real.txt`. Read-only: any request that is not a GET fails the script; one Stop dialog was
opened and cancelled. No chip window open (inbox at 19:52; lead 19:32: none). The box: every chip held, chips 0-2 the
lead's demo stack, chip 3 core's X-VLA.

| What a person does | What the page shows | Screenshot |
|---|---|---|
| Opens Models | under Running: "Every chip is in use; stop one to serve another: chip 0: vision Stop · chip 1: speech Stop · chip 2: llm Stop · chip 3: xvla-base-p150 Stop" (each Stop opens the Stop dialog for that model); no "New here?" panel: `GET /first` says newcomer false (X-VLA, a policy, runs; onboard's rule) | `u6-real-held-{light,dark}.png` |
| Serve on GR00T N1.6 3B (verified) | subtitle "It needs a free Blackhole chip, and none is free now."; core's preflight (`GET /api/robotics/serve/preflight`, no_free_chip): "No free chip for changh95/GR00T-N1.6-3B-p150. Nothing starts until one is free.", then Chip 0: vision (tt-robotics/cohost-vision) `tt robotics stop vision` Stop, Chip 1: speech, Chip 2: llm, Chip 3: xvla-base-p150 (changh95/xvla-base-p150) `tt robotics stop xvla-base-p150` Stop; Serve disabled | `u6-real-refused-{light,dark}.png` |
| Stop on vision, in the dialog | the Stop dialog over it: "Stop the vision co-host? tt stops its container and frees chip 0. hamer shares one container with gaze, rfdetr, vggt (the vision co-host): they stop too. … It was started by tt serve, not by TT-Robotics. Make sure nobody needs it." `tt robotics stop vision`; Cancel: nothing stopped | `u6-real-stop-from-preflight-light.png` |

axe (WCAG 2.2 AA): 0 violations on Models and on the refused dialog, light and dark. Console errors: none. Failed
requests: none. Requests other than GET: none.

Not shown on the real box, and why: the dialog's "It will use chip N, port P" needs a free chip, and every chip is held
by its owner (D42; freeing one is not mine); core proved that path on chip 3 for U3, and the mock shows it
(`u6-ui-mock.md`, `u6-mock-ok-*.png`). The "New here?" panel needs a newcomer's box (nothing runs, or only the
reference stack); `/first` said false here, as it should; the mock shows it (`u6-mock-try-*.png`) and a browser test
covers the reference-only box. A backend without the preflight: `u6-ui-real-fallback.md`. browser-qa:
`u6-browser-qa.md`.

## Rows

- U6: PASS (light and dark, on the real API: the preflight's refusal with each holder and the command that frees it
  before Start, Serve disabled while it refuses; Models names what holds each chip with Stop; the "try this" commands
  follow `/first` and show only for a newcomer).
