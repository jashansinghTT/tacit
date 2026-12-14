# qa: ui step 2 on main (2edb86c) in a real browser, and the through-tt rows on 97113de (21:58-22:01 UTC)

qa's app on :8760 runs main 2edb86c (web/dist rebuilt, scratch home with qa's CPU run), the real models; the team's tt
is `tt-robotics 2.0.0b2 (97113de)`. Chip 3 was used only before core's 22:10 slot. Headless Chromium, light and dark.

| Row | What was checked | Result |
|---|---|---|
| 683.UI field errors (F2) | wrong observation → the page names `images.image2`, `images.image3`, `state.state`, nothing sent, no crash | PASS (fixed in ui step 2) |
| 685.UI (F3) | Sim tab names only a command the CLI has | PASS (fixed) |
| 680.UI | Train: each chip's free/held as `/api/robotics/chips` (all four held, named), the five tasks, the CPU run `tr_20261210-214224-cartpole` with its reward curve and checkpoint; with every chip held the chip backend says no chip is free; axe clean | PASS (`shots/train-light.png`); starting a run and playback from the page: ui's evidence, and qa's with `QA_LOAD=1` |
| 686.UI | Datasets: `lerobot-v21-mismatch` against GR00T N1.7's recording on disk → the job `tt robotics dataset validate … --spec …` fails naming `images.wrist_image_left`, `images.exterior_image_1_left`, `state.joint_position`, `actions.eef_9d`, no report table; `lerobot-v3-droid` → fits; finetune says why not and what a job would need; axe clean | PASS (`shots/datasets-dark.png`) |
| 684.UI | Bench on X-VLA, 5 requests: `tt robotics bench xvla-base-p150 --requests 5`, client/server latency rows, supported control rate in Hz; axe clean | PASS (alone; loaded side by side not run by qa: it loads the host and the vision co-host) |
| 675-677.UI, 682.UI, 683.UI run + curl | as before | PASS |

web/e2e/v3: 24 passed, light and dark (`pw-20261210T2158Z-v3/`; the first run had 2 failures from qa's own wrong guess of
the bench command text, `-n 5` for `--requests 5`, fixed in a42e774 and re-run: 2 passed). tests/e2e/v3 through the team's
tt 97113de: 45 passed, 3 opt-in skipped, 22:00:00-22:00:56 UTC (`raw/qa-fwd-97113de.txt`).
