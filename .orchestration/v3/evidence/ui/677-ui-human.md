# 677.UI human pass: running models on main's backend

Done means (ACCEPTANCE 677.UI): "Running models on the Models page: busy/ready/down, Stop and Logs with their
commands." Checked as a person would, in Chromium 1255 (Playwright-driven, headless), against main's real backend
after core's slice 3 (`GET /api/robotics/status`, `POST /stop`, `GET /logs/{name}`). Raw log with times:
`677-ui-human.txt`; script: `677-ui-human.mjs`.

## What ran

- Backend: `~/tacit` at `64756e2` (core slice 3 merged at `640f288`), from main's venv, restarted at 19:24 UTC:
  `TT_ROBOTICS_HOME=/tmp/ui-main-home.5OQz TT_ROBOTICS_WEB_DIST=~/tacit-wt/v3-ui/web/dist ~/tacit/.venv/bin/python -m
  tt_robotics.cli demo serve --port 8740`.
- Web: `v3/ui` at `a51c386` (main merged at `1da4060`), built for the pass; `e628682` after it only adds "---" for a
  model without a role.

## What I did and saw (19:28:34-19:28:41 UTC)

| # | Did | Saw |
|---|---|---|
| 1 | Opened `/` | Running: 8 rows, the same as `GET /api/robotics/status` row by row (name, chip, endpoint, health): hamer, gaze, rfdetr, vggt (vision co-host, chip 0, perception), whisper, s2pro, music3 (speech co-host, chip 1; whisper perception, the other two without a role), llm (gpt-oss, chip 2). All READY ("answers" in the API), with their uptime (7m 32s for the vision co-host, restarted by core; 17h 39m for the others). Under the table: "Free: chip 3. A model you serve goes there." and the reference app line. The status command next to the heading. (`677-ui-real-running-{light,dark}.png`) |
| 2 | Logs on hamer | "hamer log": 213 lines of the vision co-host's container (the last `GET /health HTTP/1.1 200 OK`), and `$ tt robotics logs hamer --follow`. Read only. (`677-ui-real-logs-light.png`) |
| 3 | Stop on hamer | "Stop the vision co-host? tt stops its container and frees chip 0. hamer shares one container with gaze, rfdetr, vggt (the vision co-host): they stop too. The reference stack started it; the rest of that stack keeps running. It was started by tt serve, not by TT-Robotics. Make sure nobody needs it. `$ tt robotics stop vision`". Cancelled: the vision co-host is core's (chip 0); nothing was stopped. (`677-ui-real-stop-light.png`) |
| 4 | Opened llm from its name | `/models/llm`: health, chip 2, up 17h 39m, started by tt serve, endpoint `http://127.0.0.1:21020/v1`, bundle, container, stack reference; its last 500 log lines; one tab (Overview: it is not a policy). |
| 5 | Dark theme | The same page in dark. |

Console errors: only the 404 of `/api/robotics/stacks` (core has not built it yet; the Stacks section says so in one
line, v3 D21).

## Done means, point by point

| Point | Verdict |
|---|---|
| Running models on the Models page, one row per model and per co-host member | PASS (8 of 8, as the API) |
| ready / busy / starting / down | PASS for ready on the real box (every model answered); busy, starting and down with their `why` on the mock (`e2e/models.spec.ts`: gaze busy "a check timed out; it answered 40 s ago", gr00t starting) |
| Logs with its command | PASS (real lines, `tt robotics logs NAME --follow`) |
| Stop with its command | PASS up to the confirmation (`tt robotics stop vision`, what stops with it, the chip it frees); pressing Stop on the real box was not done: every running model belongs to core (chips 0-2). On the mock the stop runs to "Stopped. chip 3 is free." |
