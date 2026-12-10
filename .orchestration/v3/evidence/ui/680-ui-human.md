# 680.UI and 685.UI (checkpoint playback): the Train page on the real API, as a person uses it

When: 2026-12-10, 20:21:06-20:22:04 UTC. Where: main's backend at `2924ff9` (train slice 1 merged at `c0d0eaa`) on
:8740, run from main's venv with a scratch home (`TT_ROBOTICS_HOME=/tmp/ui-main-home.Pf2S`), serving my web build of
`893b12b` (`v3/ui`). Headless Chromium at 1440×1000, driven by `680-ui-human.mjs`; its log is `680-ui-human.txt`.
CPU only: every chip was held (cohost vision, speech, LLM, and X-VLA on chip 3, which policy served from the Models
page at 20:17), so no chip was opened or claimed.

| When (UTC) | What I did, what the page showed | Screenshot |
|---|---|---|
| 20:21:06 | `/train`: chips 0-3 each "Held by" its model (cohost-vision, cohost-speech-blackhole, gpt-oss-20b-blackhole-fast, xvla-base-p150), with temperature and power; the five tasks; "Where" already on the CPU (no chip free); the note that the first run installs tt_rsl_rl's base | `680-ui-real-train-form-light.png` |
| 20:21:06 | Cart-pole, Start training: the command `tt robotics train cartpole --backend cpu`, job RUNNING | |
| 20:21:07-08 | Live log: fetch tt_rsl_rl 69b06dc (0.9 s), its Python 3.12 environment, torch 2.11 (CPU) and rsl_rl (1.1 s, from uv's cache), then "Training cartpole on the CPU (upstream rsl_rl PPO, 8 threads): 1024 envs × 24 steps × 100 iterations, seed 0" | `680-ui-real-train-live-light.png` |
| 20:21:57 | "Done: cartpole, 100/100 iterations, reward 500.0, on the CPU (upstream rsl_rl PPO, 8 threads). It is the newest run below." (47.5 s with the box busy; the task's reference is about 20 s) | |
| 20:21:57 | The run in Runs (DONE, 100/100, 500.0, 46.7 s); its curve from the real metrics endpoint: "Reward from 22.08 at iteration 1 to 500 at iteration 100"; the checkpoint `…/tr_20261210-202106-cartpole/model_99.pt` to copy | `680-ui-real-run-curve-light.png`, `-dark.png` |
| 20:21:57-22:00 | Play it in the simulator: `tt robotics sim --checkpoint tr_20261210-202106-cartpole`; "Task check: 64 of 64", the rule "the pole stays up for the whole 500-step episode", the metrics | |
| 20:22:00-02 | The player reads `video_url` = `/api/robotics/sim/sim_20261210-202157-cartpole/video`: loaded (readyState 4), 480×320, 9.98 s, played 2 s without error; the path on the box below it to copy | `685-ui-real-playback-light.png` |

Console errors: none. The raw answers behind the page (curl, 20:22):

- `GET /train/runs/tr_20261210-202106-cartpole/metrics`: 100 rows, first `{iteration: 1, wall_s: 0.844, reward: 22.08,
  episode_length: 22.08}`, last `{iteration: 100, …, reward: 500.0}`; an unknown run: 404.
- `GET /sim/sim_20261210-202157-cartpole/video`: 200 `video/mp4`, 54 498 bytes; an unknown playback: 404.
- The jobs: `cli` = `tt robotics train cartpole --backend cpu` and `tt robotics sim --checkpoint …`, without
  `--json` (CONTRACT 3); the sim result has `video` and `video_url`.

## What this found

- My mocks showed every job's command with `--json`; the contract and core's runner show it without. Fixed in the
  mocks and tests (`3237df9`), so the mock and the box show the same command.
- The install note read "installs base for tt_rsl_rl; later runs reuse them": reworded (`afa6973`).
- axe on the opened real run with its playback (20:30, `680-685-ui-real-axe.mjs`): `label-content-name-mismatch` on the
  runs table's button, which reads "Shown below" once pressed while its name stayed "Open <run>" (WCAG 2.5.3). Fixed
  (`18a7e34`); the mock's axe test now opens a run and plays it before scanning, so it would have caught it. Re-run on
  main `1af337a` (20:33): no violations, light and dark, on the run detail with its playback and on the Sim tab.
- For core (policy saw it first, 20:18): the serve job's result gives X-VLA's endpoint as `http://127.0.0.1:20000/v1`
  and `role: null`, while `/status` gives `http://127.0.0.1:20000` and `policy`. The Serve dialog's ready line prints
  the serve result as it comes, so it shows `/v1` on a policy.

## Verdict

680.UI on the CPU: PASS (chips and holders, a run from the page, live log, curve, checkpoint). 685.UI checkpoint
playback: PASS (task check, video in the browser, the path). A run on chips from the page: NOT RUN (no free chip; train
ran chip runs from the CLI, `evidence/train/680.2-680.4-chip-run-and-ctrl-c.md`). The policy closed loop (`POST /sim`
with a model) answers 501 on main: the Sim tab shows the line naming the command.
