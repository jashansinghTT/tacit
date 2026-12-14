# 676.UI: serve a model from the Models page with the live log and the ready state (core, 22:10Z)

Lead's chip-3 slot 22:10-22:30Z. The app is the reference app at http://127.0.0.1:8711: the team's tt
(TT-Robotics 97113de = main 2edb86c, which has 674d656's streaming serve job), in the demo home. A headless Chromium
(the web app's Playwright) drove the page as a person would: `ui-serve-xvla.mjs`. Every card was told at 22:10Z
before and lead/docs at 22:11Z after ("X-VLA back on :20000").

| UTC | What the page did | What it showed |
|---|---|---|
| 22:10:17 | Models page, Running table | `xvla-base-p150 · policy · chip 3 · http://127.0.0.1:20000 · READY · up 43m 54s` (01) |
| 22:10:17 | STOP on its row → the stop dialog → Stop | the job `$ tt robotics stop xvla-base-p150`, DONE at 22:10:22 (02, 03); the row left Running |
| 22:10:23 | SERVE on `changh95/xvla-base-p150` in the catalog → Serve | the dialog shows `$ tt robotics serve changh95/xvla-base-p150` and the job's log as tt prints it (04, 05) |
| 22:10:24-22:10:49 | the job log, live | tt's own checklist line by line: community catalog, container runtime, tt-model d121c50, weights, host ready, image, container started (22:10:24), server started (22:10:44), Tenstorrent device opened, endpoint answering (22:10:49): `serve-job.txt` |
| 22:10:50 | ready state | "Ready. It answers at http://127.0.0.1:20000. It is listed under Running." (06): no `/v1` (X-VLA is not an OpenAI server) |
| 22:10:50 | Running table again | `xvla-base-p150 · chip 3 · http://127.0.0.1:20000 · READY · up 26.0s` (07) |
| 22:11:00 | terminal, `tt robotics status` (team's tt) | X-VLA ready on chip 3, `http://127.0.0.1:20000`, docker `0.0.0.0:20000->20000/tcp` (`after.txt`) |

Stop to ready: 33 s. Both through tt (`tt robotics stop`, `tt robotics serve` → `tt serve`); no guard refused anything.
Before the fix (policy's 21Z browser serve) the same dialog's log was empty until "Done" and the endpoint read
`:20000/v1`.
