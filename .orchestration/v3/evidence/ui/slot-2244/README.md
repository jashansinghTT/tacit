# ui's chip-3 window (lead 22:28Z, until 23:05Z): a chip run from Train and a loaded Bench, as a person on the pages

When: 2026-12-10 22:44:54-22:47:12 UTC (every card told before at 22:44 and after at 22:47). Where: the reference app
on :8711 (TT-Robotics release 97113de, demo home `/home/jashan/.local/share/tt-robotics-v3/demo-home`), headless
Chromium 1440×1000 driving its pages (`slot-chip.mjs`; its log in `stop-train.txt`, `serve-bench.txt`; each job as
the app recorded it in `jobs.json`). Through tt only (the pages run `tt robotics …` as jobs); no guard refused anything;
nothing on chips 0-2 was stopped.

| When (UTC) | Page, what it showed | Command (job.cli) | Screenshot |
|---|---|---|---|
| 22:44:54-58 | Models: Stop on xvla-base-p150: "tt stops its container and frees chip 3. It was started by tt serve, not by TT-Robotics. Make sure nobody needs it."; "Stopped. chip 3 is free." | `tt robotics stop xvla-base-p150` | |
| 22:44:58 | Train: chip 3 "FREE · A run can use it"; cart-pole, Blackhole chips, chip 3 ticked, 30 iterations | | `680-ui-real-chip-form-light.png` |
| 22:44:59-22:45:38 | the live log: "Training cartpole on 1 Blackhole chip (3; tt_rsl_rl TTPPO, mesh 1x1): 1024 envs × 24 steps × 30 iterations", the first iteration at 34.8 s (kernel compile), then iterations 1-30; "Done: cartpole, 30/30 iterations, reward 261.5, on 1 Blackhole chip (3 …)"; the run (38.0 s), its curve "from 22.12 at iteration 1 to 262 at iteration 30", the checkpoint `…/tr_20261210-224459-cartpole/model_29.pt` | `tt robotics train cartpole --backend tt --chips 3 --iterations 30` | `680-ui-real-chip-live-light.png`, `680-ui-real-chip-run-light.png` |
| 22:45:38-43 | Play it in the simulator (CPU): 64 episodes, mean return 243.4, "Task check: 0 of 64" (30 iterations do not keep the pole up for 500 steps: an honest answer), the video from `/api/robotics/sim/sim_20261210-224539-cartpole/video` | `tt robotics sim --checkpoint tr_20261210-224459-cartpole` | `685-ui-real-chip-playback-light.png` |
| 22:45:44 | Train: chip 3 free again (the run's claim released) | | |
| 22:45:52-22:46:15 | Models: Serve changh95/xvla-base-p150: the live log streamed tt's checklist (12 lines: catalog, container runtime, tt-model, weights, image, container started, server started, device opened, endpoint answering); "Ready. It answers at http://127.0.0.1:20000. It is listed under Running." (23 s; chip 3, :20000, as before) | `tt robotics serve changh95/xvla-base-p150` | `676-ui-real-serve-back-light.png` |
| 22:46:16-23 | X-VLA's Bench, alone: 50 requests, 8.5/s, 0 errors; client p50 110.6 / p95 164.1 ms; server and device; control rate 182.8 Hz pipelined | `tt robotics bench xvla-base-p150 --requests 50` | `684-ui-real-bench-alone-light.png` |
| 22:46:25-22:47:12 | one bounded Bench --load (47 s, D27): Quiet and Under load side by side: quiet client p50 107.8 / p95 114.6 ms, 9.3/s; under load (8 busy CPU processes on 16 cores, 4.8 perception requests a second, one in flight per model: rfdetr 83, gaze 83, vggt 40; none stopped answering) client p50 758.3 / p95 1334.3 ms, 1.2/s, 0 errors; control rate 261.7 Hz quiet vs 22.5 Hz loaded | `tt robotics bench xvla-base-p150 --requests 50 --load` | (the page's result was read, `serve-bench.txt`; the script stopped on the notes before the screenshot, numbers in `jobs.json`) |

Status after: xvla-base-p150, chip 3, ready, http://127.0.0.1:20000. Console errors on the pages: none.

## Rows

- 680.UI on chips: PASS for one chip (free/held chips, a run from the page on a freed chip, live log, curve,
  checkpoint, playback). Multi-chip runs from the page: not tried (tt-metal's fabric setup fails here, train 21:13).
- 684.UI: PASS (a run, split latencies, the control rate, alone vs loaded side by side) on X-VLA.
- 676.UI: the live log and the ready state, from the page, on the real box (core saw the same at 22:10).
- 685.UI checkpoint playback: on the demo home as on my scratch home (20:22).
