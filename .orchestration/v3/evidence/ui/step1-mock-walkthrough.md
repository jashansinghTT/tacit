# ui step 1: Models page walked through on the mock

What this is: the Models page used once as a person would, on the in-app mock backend (`npm run dev:mock`
equivalent: `VITE_TT_ROBOTICS_MOCK=1 npx vite --port 5719` in `~/tacit-wt/v3-ui/web`), in Chromium 1255 driven
click by click (Playwright, headless; no display on this box), at 1440x900/1000, 1100x760 and 800x900, light and
dark. Branch `v3/ui` at `9540b7f`, then `1f267da` (QA suite paths only). Run 2026-12-10 17:44-17:57 UTC.

What it is not: the v3 D14 human pass. That needs the real `/api/robotics/*` (core's, not merged yet) and a real
browser on the real backend; it comes with step 3 (`675-ui-human.md`, `676-ui-human.md`, `677-ui-human.md`).

| # | Did | Saw | Picture |
|---|---|---|---|
| 1 | Opened `/` | Header "Models", tab title "Models · TT-Robotics". Sidebar: Robotics › Models (current), Reference app › Skills, New skill, Lessons, then Runs, Box. Running: 10 rows (policies first: reference-policy on CPU "CPU reference server", gr00t chip 3 STARTING; hamer, gaze BUSY, rfdetr, vggt on chip 0 "vision co-host · reference stack"; whisper, s2pro, music3 chip 1; llm chip 2). A note: "gr00t on chip 3 has not answered yet". Reference app line: "running at http://127.0.0.1:8710 (3.0.0.dev0). It is an example of what the models can do, not the product." | `models-light.png`, `models-dark.png` |
| 2 | Read the catalog | 9 rows; GR00T N1.7 and Whisper with a green shield "Verified", the rest amber "Unverified"; rows that run say "Running as <name>" instead of Serve. Under it `$ tt robotics list`. | same |
| 3 | Clicked Policies, then On disk only, then Other boards too | 4 policy rows; the command changed to `tt robotics list --cached`, then `--all`; the n300 bundle showed "Needs n300" and no Serve. | (e2e) |
| 4 | Serve on GR00T N1.6 3B | Dialog: bundle id, policy, community + Unverified, p150, "7.1 GB first"; amber note; checkbox "Serve this unverified bundle"; `$ tt robotics serve changh95/GR00T-N1.6-3B-p150`. SERVE disabled until the box was ticked. | `serve-confirm-{light,dark}.png` |
| 5 | Ticked it, pressed Serve | The job's command `tt robotics serve changh95/GR00T-N1.6-3B-p150 --yes`; checklist: Find the bundle ✓, Pick a free chip ✗; failure card "No free chip", evidence naming every chip's holder, "Nothing was started.", Retry, and "Stop gr00t to free chip 3 · `tt robotics stop gr00t`". Pull stayed pending: nothing downloaded. | `serve-nochip-light.png` |
| 6 | Stop on hamer, read, Cancel | "Stop hamer? tt stops its container and frees chip 0." and "hamer shares one container with gaze, rfdetr, vggt (the vision co-host): they stop too." "The reference stack started it; the rest of that stack keeps running." `$ tt robotics stop hamer`. Cancel closed it; nothing stopped. | `stop-cohost-light.png` |
| 7 | Stop on gr00t, Stop | Job `tt robotics stop gr00t`, ✓ Stop tt-model-gr00t-n1.7-3b-p150-default, "Stopped. chip 3 is free." Closed: gr00t gone from Running; GR00T N1.7 in the catalog offers Serve again; the reference stack still "Partly up". | |
| 8 | Serve GR00T N1.6 again (ticked) | Live: status RUNNING, the checklist moving (chip 3, 7,100 MB pulled, container, /health), the log filling line by line; then DONE and "Ready. It answers at http://127.0.0.1:21032. It is listed under Running." Closed: Running has gr00t-n1.6 on chip 3, READY; the catalog row says "Running as gr00t-n1.6". | `serve-ready-light.png` |
| 9 | Logs on gr00t-n1.6 | "gr00t-n1.6 log · The last lines of tt-model-gr00t-n1.6-default, updated every two seconds", the container's lines without an invented time or level, `$ tt robotics logs gr00t-n1.6 --follow`. | `logs-light.png` |
| 10 | 1100 px wide (rail) | Sidebar as icons with hairlines between the groups; the Running table scrolls inside its box instead of breaking "chip 3" over two lines. | `sidebar-rail-dark.png` |
| 11 | 800 px wide, menu | Drawer: "Models, the reference app, runs and the box.", the same groups with their names. | `sidebar-drawer-light.png` |
| 12 | `/skills`, `/models`, `/robot`, `/no-such-page` | Skills table (recent skills back in the sidebar); `/models` → `/`; `/robot` → `/skills`; not-found offers "Go to Models". | (e2e) |

Console errors during the walk: none (the scripts collect `console` errors and `pageerror`; the list stayed empty).
