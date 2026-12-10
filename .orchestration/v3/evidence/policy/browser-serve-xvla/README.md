# X-VLA served from the browser, and its Spec / Check / Bench tabs (676.UI, 682.UI, 683.UI, 684.UI)

ui's app on :8740 (main's backend), headless Chromium driven by Playwright (`serve-xvla.mjs`, `tabs.mjs`, kept in
the policy card's scratch dir; logs here: `run.log`, `tabs.log`). Chip 3 was the only free chip (`tt-robotics
status`: "Free chips: 3"), so tt-model's auto-pick put X-VLA there.

| When (UTC) | What the page did | Screenshot |
|---|---|---|
| 20:16:47 | Models page; Serve on `changh95/xvla-base-p150` opens the dialog: bundle, role policy, Verified, p150, on disk, the command `tt robotics serve changh95/xvla-base-p150` | 1-models.png, 2-serve-dialog.png |
| 20:16:48 | Serve clicked: job RUNNING, "Waiting for the first line…" | |
| 20:17:18 | DONE; "Ready. It answers at http://127.0.0.1:20000/v1. It is listed under Running." (30 s) | 3-serve-live-log-and-ready.png |
| 20:17:23 | Running: xvla-base-p150, policy, chip 3, READY | 4-models-running.png |
| 20:18:11 | Model page, Spec tab: "Reduced: through an adapter", cameras image/image2/image3, state 8, actions 20 x 30, the notes | 5-model-page.png, 6-spec-tab.png |
| 20:18:12-13 | Check tab, "Run the check": CHECK PASSED, shape as /info says, finite, nothing to compare (no /demo), client 133.8 / server 130.8 / device 127.7 ms, actions [30x20], the curl | 7-check-tab.png |
| 20:18:15-24 | Bench tab, defaults (50, no load): `tt robotics bench xvla-base-p150 --requests 50`; client p50 138.7 / p95 180.4 / max 206.6 ms, server, device; 5.5 fresh chunks/s; supports 166 actions/s pipelined | 8-bench-tab.png |

HTTP errors seen: `GET /api/robotics/stacks` 404 on the Models page (known: ui asked core for it); none on the
model page. Console errors: those 404s only.

What 676.UI asks and what it showed: confirmation for an unverified bundle (not exercised: X-VLA is verified in
tt's catalog), the command (yes), a live log (only "Done": the serve job streams nothing while tt boots the model,
because `tt robotics serve --json` runs tt with `--json`, which prints no checklist; a finding for core), the ready
state (yes, with the endpoint, but given as `…:20000/v1`, while X-VLA is not an OpenAI server: its base URL is
`http://127.0.0.1:20000`; a finding for core). The browser flow sends no port, so X-VLA is now on :20000, not
:21030; consumers should find it by name (`tt robotics status`: xvla-base-p150).
