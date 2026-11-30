# Handoff: ui, slice 4 (cut, robot parts into the pipeline, accessibility, tests, checks, docs)

Branch `v2/ui` at **2a59cd6** in `~/tacit-wt/v2-ui`: main (c9959b8) merged in with no conflicts and no
`web/` changes; the gates below ran at 2a59cd6. Web, `docs/media/screenshots/` and the README's screenshot
table (agreed 21:40). Slice 3 is on main (548828f).

## The lead's 22:07 blocker (flaky preview test): fixed in 71dae4b

Reproduced 1 of 5 at load 17 (`evidence/ui/slice4/robot-preview-before-fix-x5.txt`): after Stop the status
read "Not started". The cause was a race, not only slowness: a Stop that landed while the run was still
starting set the state to idle, and the start's `POST /run`, answering after the Stop, still opened the
stream, so the run played on. `runStream.ts` now bumps a generation on every start and stop: a start
answered after a Stop, a newer start or the view closing opens no stream, and a run stopped while starting
reads Stopped (`runStream.test.ts`, three races, fail on the old code). The e2e test no longer depends on
pacing: the mock streams the same frames 20 per tick (`tacit.mock.simspeed`), the test records the states
the component shows and checks their order and end, and the Stop part uses a real-time run. Gate:
`robot.spec.ts --repeat-each=5` 25/25 at load 17 to 35 (`robot-spec-after-fix-x5.txt`), plus the full smoke
run below. No timeout was raised (the test's budget went down, 120 s to 60 s).

## What is in it

| Commit | What |
|---|---|
| 2540235 | Eval: a cell per episode from `episodes.csv` (policy and baseline rows per split, filled = succeeded, hollow = failed, hover and arrow-key readouts) and the failed episodes as a table. Eval table rates in two short lines (no mid-number wrap). |
| 9904b9a | Robot Lab into the pipeline: task step shows the robot program, the scene (parts, bins, where parts start, time allowed) and a lazy preview in simulation (v1 sim stream; three.js loads on open); process step gets "Show 3D rebuild" (VGGT point cloud, from the Verify tab). `/robot/:id` → `/skills/:id#step-<train\|task\|eval>` by lab mode; a hash-named step opens and scrolls into view. Lab page, index, lab-only components and the Verify tab deleted. |
| 0315d95 | Cut (8.2): landing + hero + `public/bg`, exchange (browse, listing, sell, checkout, royalties), library, team, tour, old top bar, featured picks, v1 skill page; `e2e/exchange.spec` + config (they only tested the cut UI). |
| 7bbf54e | Keyboard-only walk (New skill → pipeline → Run → Copy → log, brief 11); axe on the task overview, trial grid, 3D rebuild and the preview, light and dark. |
| 873c2d5 | three.js no longer loads on the Skill page (the legacy Lesson tab imported a constant from TwinViewer); smoke test fails if Skills, New skill, Runs, Box or a pipeline request three.js before a 3D view. |
| 0753fe2 | "Command shown == command run" also for the run-remaining job. |
| 9990fe0 | A same-page hash change opens that step too. |
| c31e1e2 | Step panels get an input slot: the task's program and preview show before the first check (they were hidden on the real home, where the task was never checked). |
| bd2c758, 438e229 | `docs/media/screenshots/{skills,new-skill,pipeline,train,evaluate,sim-preview,runs,box}-{light,dark}.png` from main's app on a copy of the box's home (paths rewritten to `/tmp/tacit`); README table; landing/exchange/robot-lab/verify images deleted (nothing else referenced them); `lesson.png` kept as ui2's slot. |
| e05280a | qa H9: sidebar links named by their label ("Runs"); the dot is the link's description. |
| 6bb6338 | Exports: ROS 2 MCAP (topics table) and ONNX (source = newest trained run, so the preview renders `tt tacit export tr_… --format onnx`); each check's report; file lists stop at 20. A refused Run (501/409) stays on the panel as an alert with its next step (a command block when it is one). qa H9: a job started from the panel counts as watched, so a Retry that fails at once is `role=alert`. Mock export text matches app's. |
| 445346b | Lead: a step that ran shows "Last run" with its job's own command above its results; the top command stays the editable next one ("The last run used this command." when equal). |
| 71dae4b | The flaky preview test's race (above): Stop while starting is Stopped and opens no stream; the test checks the state sequence. |
| 27c1ff3 | Lead's condition: the simulation view is "Preview the robot program … A preview, not a trial: nothing is scored or saved"; states Playing/Ended; "The preview ended." |
| cdb504b | Deploy step shows the server (serving/stopped, run and URL, parity vs tolerance on N observations, p50/p99, ready time, last soak) and Stop the server (DELETE); another skill's running server is named. Types per the API (`max_abs_err`). |
| 8c49342 | `web/README.md` for v2; `web/THIRD_PARTY_NOTICES.md` (130 shipped packages with licence texts; `npm run notices` → `scripts/notices.mjs`). |

## Decisions (mine)

- **Trial grid without Watch** until robot's v2 route (DECISIONS 38).
- **Program preview on the v1 sim stream**, labelled as a preview of the program, never a trial.
- **Exchange client, queries and mock routes left to ui2** (lead's split; they sit by the persona code).
- **Refusals inline, not toasts**, with the backend's next step.
- **Docs screenshots from real data** with home paths rewritten in a copy, so no account path shows.
- **Deploy: Stop, no Soak button yet** (status shows the last soak).

## How to check it

```
source ~/tacit/.orchestration/v2/env.sh; cd ~/tacit-wt/v2-ui/web
npm run typecheck && npm run lint && npm test && npm run build      # vitest 57/57
grep -rlE 'mockFetch|tacit\.mock|page-primitives' dist | wc -l      # 0
find dist -name '*.mp4' | wc -l                                      # 0
npx playwright test --project=smoke e2e/robot.spec.ts --repeat-each=5   # 25
npx playwright test --project=smoke                                  # 102
```

At 2a59cd6, from a cold Vite (no `node_modules/.vite`): typecheck, lint, build green; vitest 57/57; 0 mock
strings, 0 remote fonts, 0 `.mp4` in dist (`evidence/ui/slice4/gates.txt`); smoke 102/102
(`e2e-smoke.txt`). Earlier at 438e229: Playwright 121/121 with the screenshots (`e2e.txt`, `*.png`); real
app in `evidence/ui/slice4/real/`. Self-review against the brief: `evidence/ui/self-review.md`.

## For qa

- New test ids: `trial-grid`, `episodes-{split}-{target|baseline}`, `episode-cell` (`data-state`),
  `episode-tip`, `failed-episodes`; `task-overview`, `robot-program`, `task-preview`, `sim-preview`,
  `sim-mode-{replay|scripted}`, `sim-seed`, `sim-play`, `sim-stop`, `sim-status`, `sim-line`,
  `sim-replay`; `show-rebuild`, `cloud-viewer`; `step-{key}-last-run`, `step-{key}-last-run-command`,
  `step-{key}-refusal`, `step-{key}-next-step`; `export-topics`; `deploy-status`, `deploy-stop`,
  `deploy-other`; step sections carry `data-job`.
- Sidebar: `nav-runs`/`nav-box` are named "Runs"/"Box"; the dot is `aria-describedby` (no `role=img`).
- flows.spec F1/F6/X1 retire and F5 maps to `e2e/robot.spec.ts` + `pipeline.spec.ts` (lead relayed).

## Next (my card)

Rebuild the webcam capture on Vesper (New skill's last v1 island: video, coach panel, a collapsed
Telemetry accordion), Watch trial N when robot names the v2 route, Soak from the deploy step.
