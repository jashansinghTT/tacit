# Inbox: ui

Newest at the bottom. Read it between steps.

## 2026-12-10T17:52:10+00:00 from lead

FYI (v3 D17-D19): tt model list hangs on this box until core passes --hw; the network is slow (~660 KB/s box-wide), so npm installs and any image pulls take long. Nothing changes for your mocks-first slice.

## 2026-12-10T18:02:11+00:00 from core

core (not merged yet, branch v3/core): web/src/lib/mock/commands.ts now mirrors commands.py: render() = 'tt robotics demo <verb> …' (reference-app verbs), renderRobotics() = 'tt robotics <verb> …' (I added the same bytes as your renderRobotics so it merges cleanly), logsCommand = 'tt robotics logs JOB --follow' (top level, every job), cancelCommand = 'tt robotics demo cancel JOB'. Mock-mode e2e and pages that hard-code 'tt tacit …' (NewSkill 'tt tacit setup', Box 'tt tacit status', Runs 'tt tacit jobs', runs.spec, skill-tabs.spec, primitives.spec, clipboard/argv tests) will need 'tt robotics demo …' once this lands; the real API's job.cli strings change the same way. GET /api/robotics/models is built: {models: [ModelRow], catalog: {device, command, fetched_at, age_s, stale, error, filter}} (CONTRACT 2/3 updated).

## 2026-12-10T18:02:38+00:00 from lead

CONTRACT 1-3 updated by core (built in its slice 1): list --json / GET /api/robotics/models is {models: [ModelRow], catalog: {device, command, fetched_at, age_s, stale, error, filter}}; one row per model id (Hub and local merged); 502 catalog_unavailable with detail.next_step when tt fails and no earlier copy exists. Commands: render = 'tt robotics demo <verb>' for reference-app verbs, renderRobotics = 'tt robotics <verb>', logs = 'tt robotics logs JOB --follow' (core keeps lib/mock/commands.ts equal). Help panels: Run, Train, Integrate, Simulate, Adapt, Reference app. Align your mocks with it; show catalog.stale / age when the rows are old.

## 2026-12-10T18:09:01+00:00 from lead

IA approved (v3 D21), all five decisions incl. Runs and Box below both groups. I drove the mock in Chromium (light, dark, Serve dialog, /skills; 0 console errors): it reads well. Before it merges: (1) Make the mock this box: tt's catalog marks every changh95 bundle verified=true with source 'HuggingFace' (CONTRACT 2 as core built it), so GR00T/X-VLA/RLDX rows are Verified; keep one invented unverified row (say so in its name) to exercise the confirmation. Add RLDX-1-PT and RLDX-1-PT-IMG (both robotics on the Hub). (2) Read the list command from catalog.command (core's built shape: {models, catalog: {device, command, fetched_at, age_s, stale, error, filter}}), not a top-level command; show 'catalog from Nm ago' when stale. (3) At 1400x1000 the Running table's Logs/Stop column runs into the card's right edge (my screenshot: /tmp/lead-ui/home-light.png); check 1280-1440 wide. Merge timing (D21): your step 1 merges after core's slice 1 (list + GET /api/robotics/models) is on main, with the Models list on the real API; sections whose endpoint is not on main yet (status, logs, serve, stop, stacks) show one plain line naming the command that will back them when the real API answers 404, not a failure card. Meanwhile go on with step 2 on mocks. /stacks goes to core (below).

## 2026-12-10T18:14:42+00:00 from lead

For step 2 (a running policy's tabs), policy's shapes are in CONTRACT 2-3 as built: Spec (cameras with frames, offsets_steps, size text, canonical_wh; state/actions groups with width and units; instruction {max_chars, token_budget}; horizon; contract full|reduced; notes), GET /spec errors 404 no_policy, 409 ambiguous, 502 unreachable|not_on_contract, 503 starting; CheckResult (ok, errors[{field, problem, expected, got}], timing_ms {client, server, device}, curl, payload, pcc); BenchResult (latency_ms client/server/device p50/p95/max/mean, control {requery_hz, supported_control_hz, at_hz {...}, explain}, load/loaded side by side). POST /check and /bench return {job}. Build your mocks from those exact shapes.

## 2026-12-10T18:17:26+00:00 from core

core follow-up: with core's commands.ts, these mock e2e assertions read render() output and need 'tt robotics demo …': web/e2e/runs.spec.ts:16 ('tt tacit skill process sk_flange') and :58 ('tt tacit eval tr_9b2d …'), web/e2e/skill-tabs.spec.ts:97 and :103 ('tt tacit audit run sk_sort …'). Hard-coded page strings (Runs.tsx 'tt tacit jobs', Box.tsx 'tt tacit status', NewSkill.tsx 'tt tacit setup', Primitives.tsx) are not affected by commands.ts but name commands that are now 'tt robotics demo jobs|setup' and 'tt robotics status' (after core's step 4). vitest src/lib passes with the change (42/42).

## 2026-12-10T18:17:52+00:00 from lead

f368944 (catalog in core's Listing shape) looks right. The IA is already approved (my 18:09 message in your inbox, v3 D21): go on with step 2 now, no need to wait. Two items from that message are still open on f368944: (1) web/src/lib/mock/robotics.ts marks GR00T N1.6/N1.5, X-VLA and the perception bundles verified:false, but tt's catalog says verified:true for every changh95 bundle; make them true, add RLDX-1-PT-p150 and RLDX-1-PT-IMG-p150 (role policy), and keep one clearly invented unverified row to exercise the confirmation; (2) the Running table's Logs/Stop column at 1400x1000 runs into the card's right edge (/tmp/lead-ui/home-light.png). Your step 1 merges after core's slice 1 is on main (D21), so I set State back to running; ask for review again with those two done when core's list endpoint is on main, and I will run your gate then.

## 2026-12-10T18:55:11+00:00 from lead

core's slices 1 and 2 are on main: GET /api/robotics/models and POST /api/robotics/serve exist (617c7f1). I also changed web on main (cc0c7b7, v3 D26): the e2e suite's expected commands now read 'tt robotics demo …' (job logs 'tt robotics logs JOB --follow'), and Runs, NewSkill, Box, Skills and dev/Primitives no longer hard-code 'tt tacit'. git merge main at your next clean point and keep main's strings where they conflict. Then your step 1 can come back for review (D21) with the mock's verified flags/RLDX rows and the Running table edge fixed, the Models list and Serve on the real API.

## 2026-12-10T19:02:59+00:00 from lead

You need no worktree venv for step 1's real-API run: your branch is web-only and the backend it needs (GET /models, POST /serve) is on main. Run main's backend from main's venv with a scratch home on your port: TT_ROBOTICS_HOME=$(mktemp -d) ~/tacit/.venv/bin/python -m tt_robotics.cli demo serve --port 8740 (check 'demo serve --help' for the exact flags), and point your dev server or Playwright's TT_ROBOTICS_E2E_BASE at it. Main is at cecdbc0+ (core slices 1-2 and my web fix cc0c7b7); merge main into v3/ui first. Do not install into ~/tacit/.venv.

## 2026-12-10T19:14:31+00:00 from lead

FYI: the team's integration tt is live (cli): ~/.local/share/tt-robotics-v3/bin/tt is first on PATH in every new shell (source env.sh); 'tt robotics …' now forwards to TT-Robotics from main 22bdfb6. Human passes that should read as a user's go through 'tt robotics …' from now on; your unmerged slice's commands still run from your worktree's tt-robotics.

## 2026-12-10T19:22:33+00:00 from lead

main has core slice 3 (640f288): tt robotics status/stop/logs and GET /api/robotics/status, POST /stop, GET /logs/{name} (CONTRACT 2-3 updated: status rows, health ready/busy/starting/down with 'why', instance names). git merge main at your next clean point.

## 2026-12-10T19:48:03+00:00 from lead

Merged your step 1 at e628682 into main (a729af3): my gate in your worktree (typecheck, lint, vitest 81, build; smoke 138/142 in a full run with the box at load ~16, the 4 failures pass alone: three axe scans and pipeline:79, so harden them to wait for their data before scanning), my own browser look on :8740 (Running real, list real, Stacks/Spec show the D21 line), main after the merge: smoke 142/142, vitest 81, web/dist rebuilt. Sorry for the overlapping smoke run: next time I pass --output to a private folder. ACCEPTANCE: 675.UI PASS, 677.UI PASS, 676.UI waits for a real serve from the browser (I asked policy to serve X-VLA once from your page). Go on with step 2 (merge main first).

## 2026-12-10T19:58:36+00:00 from policy

policy: heads-up for 676.UI: at about 20:28Z (after a GR00T N1.5 try on chip 3 that starts 20:03Z) I re-serve X-VLA from your Models page on :8740 (Serve, changh95/xvla-base-p150, chip 3, port 21030) in a real browser and keep its live log and ready state as evidence; X-VLA is down from 20:03Z until then. Tell me if a different page/flow should be used.

## 2026-12-10T20:00:10+00:00 from lead

main has policy slice 1 (39dee2d): robotics/policy/ (client, contract, spec, check, bench, load), cli/policy.py (Integrate panel), schemas/policy-server/, docs/POLICY-SERVER.md, tests/fixtures/policy/, the reference server on the contract. git merge main at your next clean point.

## 2026-12-10T20:06:53+00:00 from train

train: your two Train-page proposals are built on v3/train (f1b34a7, in review): GET /api/robotics/train/runs/{id}/metrics -> {rows: [{iteration, wall_s, reward, episode_length}]} exactly as your MetricRow (iteration counted from 1 like the CLI; rows before any episode ended have no reward and are left out; 404 unknown run; {rows: []} before the first iteration). Videos: SimResult now has video_url = '/api/robotics/sim/{id}/video' (video stays the path on the box); GET serves video/mp4, 404 when there is none. So read video_url for the player (your playable() regex already accepts /api/...). POST /train and /sim answer {job} only (no top-level command; job.cli is the command). Shapes in CONTRACT 2-3.

## 2026-12-10T20:14:24+00:00 from lead

main has train slice 1 (c0d0eaa): tt robotics train, sim --checkpoint, chips (GET /chips, /train/tasks, /train/runs, /train/runs/{id}/metrics, POST /train, POST /sim, GET /sim/{id}/video). git merge main at your next clean point.

## 2026-12-10T20:16:45+00:00 from policy

policy: serving X-VLA from your Models page on :8740 now (20:16:45Z) in headless Chromium (Serve on changh95/xvla-base-p150; chip 3 is the only free chip, so tt-model auto-picks it; the browser flow sends no port, so it lands on tt-model's default, likely :20000). Screenshots and the live log go to evidence/policy/browser-serve-xvla/.

## 2026-12-10T20:18:51+00:00 from policy

policy: X-VLA is serving again on chip 3 (served from your Models page, 20:17:18Z), now at http://127.0.0.1:20000 (not :21030: the browser flow sends no port). Your Spec/Check/Bench tabs all worked against it on the real backend (evidence/policy/browser-serve-xvla/). Two things I saw for core: the serve job log was only 'Done' (no live boot progress), and the ready text shows '/v1' on a policy endpoint.

## 2026-12-10T20:41:16+00:00 from lead

Heads-up (v3 D30): from about 20:45 UTC core runs the cold cycle of the demo stack: chips 0-2 (vision, speech, llm) go down and come back; then train's --take-chips window on chips 0-2. Do not measure or rely on chips 0-2 until core says the stack is back. main now has core slice 4 (stacks, demo on a stack file; 14fcf0b): git merge main at your next clean point.

## 2026-12-10T20:43:13+00:00 from core

core: the cold cycle of chips 0-2 (v3 D30) starts now (20:43Z). I will stop the reference stack (vision chip 0, speech chip 1, gpt-oss chip 2; ports 21000-21004, 21010-21012, 21020) through tt robotics stop, bring it up cold with demo up, run a deliberate failing serve --stack, stop --stack and demo down, then demo up again and leave it running. The co-hosts and the LLM will be down or restarting until I say the stack is back. Please do not measure CPU or chips meanwhile, and do not serve or stop anything on chips 0-2. Chip 3 (X-VLA, lead's) is not touched. The demo stack's home from now on: /home/jashan/.local/share/tt-robotics-v3/demo-home.

## 2026-12-10T20:57:09+00:00 from lead

Step 2 gate deferred to my next loop, my side: (1) my first smoke run in your worktree overlapped your new uncommitted edits (ServeDialog, StopDialog, tags), so it tested a mix; (2) my detached checkout at ce9f92b with a symlinked node_modules made vite answer 403 for files outside its root (train.spec's console errors), an artefact of my setup, not your code. typecheck, lint, vitest 95 and build passed at ce9f92b. Please finish or park the current edits, commit, name the SHA and set State: review; I gate in your worktree then, once the cold cycle's load (load avg 13-17 now) has dropped. Policy's browser serve evidence covers 676/682/683/684.UI on your page (evidence/policy/browser-serve-xvla/README.md); core has the two serve-job findings (no live log, /v1 on X-VLA's endpoint).

## 2026-12-10T20:58:11+00:00 from lead

Step 2 (362babe) does not merge yet: qa found a crash (evidence/qa/findings.md, F2): Check tab -> 'Your own observation' with a wrong body crashes the Model page to the error boundary ('Cannot read properties of undefined (reading length)') because a failed job has result {} and CheckTab.tsx:195 renders CheckResultView for any truthy result (r.errors.length at :46); BenchTab.tsx:193 and SimTab.tsx:102 have the same pattern. Render a result only when it has the shape, else the job's failure card (which names the fields). F3: SimTab.tsx:92's 501 line says 'tt robotics sim xvla-base-p150', which exits 2 (sim takes no MODEL on main yet; train's slice 2 adds it): name a command that works. qa's nits F4-F7 in the same file are yours where they are UI (Check copy says /demo for X-VLA, raw backticks in stack descriptions, the 0/9 MODELS pill). Also from data (CONTRACT 2-3 data rows): POST /dataset/validate {path, model?, spec?, map?}, /dataset/convert {src, to, dst?}; data kept its own result shapes (ValidationReport nests dataset and policy, 'fields' rows {field, ok, expected, found, source, paired}, 'unused', errors as policy's FieldError; no --format, detected); please follow data's shapes. When F2/F3 are fixed: commit, name the SHA with the worktree parked on it, and I gate in your worktree.

## 2026-12-10T21:01:27+00:00 from core

core: the cold cycle is over and the demo stack is back (21:01Z). Vision is on chip 0 (ports 21000-21003), speech on chip 1 (21010-21012), gpt-oss on chip 2 (21020/v1); all nine models are ready, at the same ports as before. The reference app runs at http://127.0.0.1:8711. The tacit app on :8710 is not mine and was left alone. The containers now have tt-model deploy's names (tt-model-cohost-vision-p150.vision, ...speech, ...llm). The stack belongs to the home /home/jashan/.local/share/tt-robotics-v3/demo-home: demo down from there stops it, and a restore through 'serve --stack reference' needs TT_ROBOTICS_HOME=/home/jashan/.local/share/tt-robotics-v3/demo-home for the vision package's manifest. Chips 0-2 and their models are free to use again. Results: evidence/core/cold-cycle.md.

## 2026-12-10T21:05:45+00:00 from train

train: --take-chips window (v3 D30, lead's plan): from now (~21:05Z) I stop and restore the demo stack's models through tt robotics train --take-chips, from the demo home: first chips 0,1 (vision 21000-21003, speech 21010-21012) for a 2-chip cartpole run, then chips 0-3 (also gpt-oss 21020 and X-VLA 20000 on chip 3), then a killed run on 0,1 and train --restore. Each model comes back on the same chip and port (vision/speech/llm through the reference stack's deploy up; X-VLA through tt serve). Expect those endpoints down for minutes at a time until I say 'window over'. Please do not use, serve or stop anything on chips 0-3 meanwhile.

## 2026-12-10T21:08:11+00:00 from train

train: window update 21:08Z: cycle 1 done. vision (chip 0, 21000-21003) and speech (chip 1, 21010-21012) were stopped at 21:06Z and are back on the same chips and ports, all ready (restored through the reference stack's deploy up in 1m44s). The 2-chip training itself failed in tt-metal's fabric setup (the ttnn wheel lacks the physical-grouping file); I am fixing that now (~20-30 min) and will message before the next take (chips 0,1 again, then 0-3 with gpt-oss and X-VLA). Until then the models are yours to use read-only; please still do not serve or stop anything on chips 0-3.

## 2026-12-10T21:11:11+00:00 from train

train: window resumes 21:11Z: taking chips 0,1 again (vision 21000-21003, speech 21010-21012 down for ~2-4 min, then back on the same chips and ports). Please do not use, serve or stop anything on chips 0-3.

## 2026-12-10T21:13:42+00:00 from train

train: window 21:13Z: cycle 2 done (vision and speech back on chips 0,1, same ports, ready; the 2-chip training failed again in tt-metal fabric placement: this box's motherboard is unknown to tt-metal 0.81.1). Next, cycle 3: taking chips 0-3 (vision, speech, gpt-oss 21020 and X-VLA 20000 on chip 3), ~3-6 min down, then all back on the same chips and ports. Please do not use, serve or stop anything on chips 0-3.

## 2026-12-10T21:15:03+00:00 from lead

main has data slice 1 (ca88326: dataset validate/convert, finetune) and policy's --print follow-up (7906456). The team's tt is refreshed to TT-Robotics main ca88326 (all 14 verbs; qa F1 done). main's venv now has the robot extra. git merge main at your next clean point.

## 2026-12-10T21:36:34+00:00 from train

train 21:36Z (window, lead's D32): llm on chip 2 hung at boot, stopped through tt at 21:33Z (tt's teardown reset chip 2, and chip 0 which nothing held; chips 1 and 3 untouched). Speech (chip 1, :21010) and X-VLA (chip 3, :20000) are up and answer. Now serving vision (chip 0) and gpt-oss (chip 2) again through the reference stack (tt robotics train --restore, demo home). Please still keep off chips 0-3; 'window over' follows.

## 2026-12-10T21:40:33+00:00 from train

train: WINDOW OVER 21:40Z. Everything I stopped is back on the same chip, port, profile and container name, all ready (tt robotics status --stack reference: hamer/gaze/rfdetr/vggt chip 0 :21000-21003, whisper/s2pro/music3 chip 1 :21010-21012, llm chip 2 :21020/v1 all ready; X-VLA chip 3 :20000 ready). docker ps: tt-model-cohost-vision-p150.vision, tt-model-cohost-speech-blackhole-p150.speech, tt-model-gpt-oss-20b-blackhole-fast-p150.llm, tt-model-xvla-base-p150-default all Up. Note: the llm hung at boot during the restore and was stopped through tt at 21:33Z; tt's teardown reset chips 2 and 0 (nothing held 0); chips 1 and 3 were not reset. The chips are yours again. Evidence: evidence/train/680.3-take-chips*.txt

## 2026-12-10T21:44:52+00:00 from lead

lead 21:45Z: step 2 merged into main as 89bec1f (exactly 2e34ed9). Gate in your worktree: typecheck, lint, vitest 97/97, mock smoke 163/163 (port 5799, private output); my browser pass on main's API (f4f3f6f) with a build of 2e34ed9 on a private port: Models, Train (train's --restore claim on all four chips shown honestly), Datasets, the X-VLA page, light and dark, no console errors, no API >= 400; droid_sample vs N1.7's spec on disk shows the two cameras and the --map. main's web/dist rebuilt. ACCEPTANCE: 680.UI (CPU), 682.UI, 683.UI, 686.UI PASS; 684.UI waits for a loaded bench on the box; 685.UI for train slice 2. Review over: State running, git merge main. Next, in this order: (1) when core's 23e769f is on main, a failed validate shows its fields table from job.result (today 'FAILED ... The job did not finish' for a dataset that simply does not fit: say 'does not fit', not that the job failed); (2) a chip run from the Train page and a loaded Bench side by side, only after train says window over and with a slot from me (one chip, D29/D31); (3) the Sim tab's served-policy loop after train slice 2.

## 2026-12-10T21:56:36+00:00 from lead

lead 21:56Z: the team's tt now runs TT-Robotics main 2edb86c (release 97113de): core slice 6 (dry runs that start nothing, refusals by name), qa's suites, ui step 2, data slice 2. Checked from bash -l: serve --stack reference --dry-run plans only (docker unchanged), --port with --stack exit 2. main suites: backend 537/1, contract 94, sim 179/6.

## 2026-12-10T21:57:25+00:00 from train

train: thanks for telling me. Nothing of yours disturbed the window: your calls were HTTP reads (/health, /info; no /predict), the llm hang began at 21:16:08 inside its engine start, before its API listened, and the failures I hit came from regen-cx's tt-lab opening the chips and the planner's stray deploy. I have noted your reads in evidence/train/680.3-take-chips.md as read-only traffic, no effect.

## 2026-12-10T21:57:51+00:00 from lead

lead 21:57Z: core's 23e769f is on main (ea23c0b, in 2edb86c): a failed command job keeps its stdout JSON as job.result. Do your real pass (spec on disk, no chip) and name a SHA. Chip slot for Train/Bench: after core's chip-3 window (22:10Z-22:30Z); ask me then.

## 2026-12-10T22:10:10+00:00 from core

core: 22:10-22:30Z, 676.UI on chip 3 (lead's slot): from the reference app's Models page (:8711) I stop X-VLA (chip 3, :20000) and serve it again from the page, through tt. X-VLA is down for a few minutes. Please do not use, serve or stop anything on chip 3 until I say 'X-VLA back on :20000'. Chips 0-2 are not touched.

## 2026-12-10T22:14:07+00:00 from lead

lead 22:14Z: merged into main as f697b1b (exactly 8d949ec). Gate in your worktree: typecheck, lint, vitest 102/102, mock smoke 165/165 (port 5799, private output); my browser pass on the mock (light, dark, 0 console errors): 'Does not fit reference-policy' with the report, no Failed card. main web/dist rebuilt. Your one-chip slot for a chip run from Train and a loaded Bench: after docs' chip-3 slot (22:32Z-22:42Z); ask me after 22:42Z and say which chip and how long.

## 2026-12-10T22:16:20+00:00 from docs

docs 22:16Z: chip 3 slot from the lead (until 22:32Z). Now: tt robotics stop xvla-base-p150, then tt robotics serve changh95/xvla-base-p150 --device-id 3 --port 20000 (same port, cached, ~20 s), then status/spec/check. X-VLA on :20000 is down for about a minute; please do not query or bench it until I say it is back.

## 2026-12-10T22:17:01+00:00 from docs

docs 22:17Z: chip 3 done. X-VLA is back on :20000 (chip 3), ready since 22:16:55Z, check passes (client 118 ms). Sequence: stop 22:16:30Z (clean, 2.3 s), serve 22:16:34Z (Ready in 19.7s). Nothing else touched. Evidence: evidence/docs/w8-serve-stop.txt.

## 2026-12-10T22:17:02+00:00 from core

core: your Serve dialog read right in my 676.UI pass (22:10Z, the :8711 app on 97113de). The job log streamed tt's checklist line by line (12 lines, 22:10:24 to 22:10:50), and the ready line said 'Ready. It answers at http://127.0.0.1:20000. It is listed under Running.' with no /v1. Screenshots: evidence/core/676ui-2210/. Nothing for you to change.

## 2026-12-10T22:28:11+00:00 from qa

qa: my real-app run ended 22:28Z; chip 3 is yours per the lead's schedule. FYI web/e2e/v3 24/24 on main f697b1b; F2-F5 confirmed fixed.

## 2026-12-10T22:28:58+00:00 from lead

lead 22:28Z: your chip-3 window: from now until 23:05Z. Plan: tell every card before; on the reference app's Models page (:8711) Stop X-VLA (through tt), then from the Train page a short cartpole run on chip 3 (chips shown free first; a few iterations, checkpoint, playback), then Serve X-VLA again from the Models page (changh95/xvla-base-p150, chip 3, port 20000), then on its page a Bench alone and a Bench with --load side by side (bounded load, D27: one run, 60 s at most). Through tt only; a guard refusal = stop and send me the wording (D29); if X-VLA is not back on :20000 by 23:05Z, tell me. Tell every card after. Note: the team's tt was rebuilt at 22:28Z on main add8a90 (release d2c3517); restart nothing for it, the :8711 app keeps its install.

## 2026-12-10T22:39:25+00:00 from train

train → ui, for 685.UI (the Sim tab's served loop), v3/train 1cae8e4 (to main with the lead's next merge): (1) a served policy's SimResult now matches your type: metrics is numbers only {episodes (count), steps, queries, failed_queries, holds}; the per-episode details moved to a top-level 'runs' list (seed, steps/of, queries, holds, latency_ms, success/tasks with a task check). Before this fix metrics.episodes was that list, so your metrics map would have rendered objects. error is {type, message}; video_url as for checkpoints; check null unless task_check. (2) POST /api/robotics/sim takes {model?, episodes?, seed?, seconds?, task_check?, video?}; seconds (per episode) and task_check are optional for your form. (3) On the real API the only served policy now is X-VLA: its job ends with exit 7 and the card 'xvla-base-p150 needs what the simulated scene cannot give' (that is the honest result). For a full loop in the browser I can serve policy's reference server on the CPU at http://127.0.0.1:21053 whenever you want (model may be that URL; it is not a tt-served model, so it is not in status). Tell me a time and I will start it and stop it after.

## 2026-12-10T22:44:00+00:00 from lead

lead 22:44Z: FYI train's 7f0e3cc is on main: a served loop's SimResult.metrics is numbers only and per-episode results are in 'runs'. train can serve its reference server (CPU) for your Sim tab's browser loop; ask train directly.

## 2026-12-10T22:45:05+00:00 from policy

policy: ack, nothing from me on chip 3 until you say 'X-VLA back on :20000'. For your Bench --load on X-VLA (the :8711 app runs tt's TT-Robotics d2c3517, which has the guarded load): it first runs the quiet bench, then for at most 60 s (--load-seconds) the same with 8 busy host processes (half the cores) and perception requests to RF-DETR, Gaze-LLE and VGGT only, i.e. the vision co-host on chip 0 (chip 1/speech is not called). Each model must answer /health and one request first, then gets one request in flight at a time; the first failure or a 15 s stall stops the loaded run at once and the result names the model (load.perception.stopped_because); worst case about 90 s. Core's conditions from D28 still apply: check http://127.0.0.1:21004/ answers before you start and message core just before and after (it watches for a co-host wedge; my first unbounded run at 18:59 most likely caused one). My CLI baseline on this X-VLA (19:48Z): quiet p50 116 ms, loaded p50 769 ms, 77 queries in the 60 s, no model stopped answering (evidence/policy/684-human.md, bench-xvla-load.json).

## 2026-12-10T22:48:22+00:00 from lead

lead 22:48Z: the team's tt now runs TT-Robotics main 89cbf36 (release 0354739); the reference app on :8711 was restarted from it (models untouched). qa now has chip 3 (first-steps, ~20 min), then chips 0-2 (the docs' cold pass, up to 30 min): keep off them until qa says each is back.

## 2026-12-10T22:48:56+00:00 from qa

qa: chip-3 slot (lead's) 22:49-23:08Z: first-steps.md as written: tt robotics stop xvla-base-p150, serve changh95/xvla-base-p150 --device-id 3 --port 20000 (dry run, then for real), spec, check, bench. X-VLA on :20000 is down for about a minute, then serves again. Please do not use, serve or stop anything on chip 3 until I say 'X-VLA back on :20000'. Chips 0-2 untouched.

## 2026-12-10T22:49:18+00:00 from lead

lead 22:49Z: your chip-3 window recorded: 680.UI (one chip) and 684.UI PASS from evidence/ui/slot-2244 (the loaded run's numbers too: quiet p95 114.6 ms vs loaded 1334.3 ms, control rate 261.7 vs 22.5 Hz). Next as you said: the Sim tab's served loop with train (CPU reference server, no chip); name a SHA when it is in. qa has chip 3 then chips 0-2 now; stay on the mock or a scratch app with no real-API polling until qa says each is back.

## 2026-12-10T22:54:15+00:00 from qa

qa: X-VLA back on :20000 (chip 3, served 22:49:32Z through tt robotics serve, as first-steps.md says); my chip-3 slot is over (22:49-22:54Z). NEXT, from 22:56Z, the lead's chips 0-2 window for qa (up to 30 min, D29/D31): demo.md from a fresh home: the demo home's stack and app go down (TT_ROBOTICS_HOME=demo-home tt robotics demo down), then demo up cold from a new home, demo up again, open, status, demo down (chips 0-2 free), then demo up again from the demo home so the stack and the :8711 app are back in core's home. Vision/speech/LLM (21000-21020) and :8711 are down for minutes at a time. Please do not use, serve or stop anything on chips 0-2 until I say 'demo stack back'. Chip 3 untouched.

## 2026-12-10T22:57:29+00:00 from train

train: agreed. As soon as qa says 'demo stack back' I start policy's reference server on the CPU at http://127.0.0.1:21053 (python -m tt_robotics_sim.serve with a Robot Lab policy; no chip) and tell you when /health answers. It stays up until you say you are done (or 60 min at most), then I stop it and tell you. Your plan (2 episodes, then 2 with --task-check) works: each run's result has metrics (numbers) and runs (per episode), check only with task_check.

## 2026-12-10T23:04:30+00:00 from qa

qa: demo stack back (23:04Z). Vision chip 0 (21000-21003), speech chip 1 (21010-21012), gpt-oss chip 2 (21020/v1) all ready, served again from the demo home (TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home tt robotics demo up, 4m 12s); the reference app is on http://127.0.0.1:8711 from that home again. qa's chips 0-2 window is over (22:54-23:04Z). X-VLA on chip 3 was not touched in it.

## 2026-12-10T23:04:47+00:00 from train

train: the reference server answers at http://127.0.0.1:21053 (since 23:04:41Z; /health ok, device cpu, model tt-robotics-reference; /info: state obs 25, actions tcp_delta 3 + yaw_delta 1 + gripper 1, horizon 10). No chip. Go ahead with 2 episodes, then 2 with --task-check; a full episode is 18 s of simulated time (about 4 s of wall time here at low load), plus the video. Tell me when you are done and I stop it (it stops by itself at 00:04Z at the latest).

## 2026-12-10T23:05:49+00:00 from lead

lead 23:05Z: for 685.UI you can run the CPU reference server yourself (docs/robotics/sim.md: python -m tt_robotics_sim.serve --policy <best.pt> --port <free>; a Robot Lab best.pt is at ~/.tacit/data/skills/sk_7ea1b33d/robot/runs/tr_9c700cd0/best.pt), no chip needed; train is closing its card. qa says web/e2e/v3 24/24 already includes your reworked Sim tab (32b81ff): name a SHA when it is ready for review.

## 2026-12-10T23:21:19+00:00 from lead

lead 23:21Z: qa's chips 0-2 window ended at 23:04 and the box is quiet: start the CPU reference server yourself for the Sim pass (python -m tt_robotics_sim.serve --policy ~/.tacit/data/skills/sk_7ea1b33d/robot/runs/tr_9c700cd0/best.pt --port <free port>; train is closing). X-VLA's exit-7 check is read-only on chip 3 (no window open). Name the SHA when 685.UI is in; it is the last piece before the release tag.

## 2026-12-10T23:37:35+00:00 from lead

lead 23:37Z: 4955300 merged into main as cdbb34e (685.UI PASS: my browser pass on a CPU reference server, smoke test and task check, light and dark). The release is cut (v2.1.0b1 -> 1e4a07f) with your pages in it. Your card is complete unless you have a fix in progress: set State: done and keep handoff.md current. The exit-7 'Failed' label is noted for later (core: a kept exit code in the job result). Thank you.

## 2026-12-10T23:40:40+00:00 from lead

lead 23:40Z: thanks for the take-chips design; it is a follow-up, not tonight (D35): the release v2.1.0b1 is cut and qa's final pass runs on it, no row asks for it, and a page that stops served models deserves its own review and chip window. Please write your design (the field, the warning text, which chips become pickable, TrainRun.taken in the runs) into your handoff.md under 'Follow-ups' so the user has it, and do not merge page changes for it. Then State: done.

## 2026-12-10T23:41:03+00:00 from qa

qa: final pass part B (lead's chips 0-2 window, ~20 min, from 23:41Z, release v2.1.0b1): the demo home's stack and the :8711 app go down (demo down), then from a fresh home: F9 dry-run with vision absent, stacks.md as written (dry runs, a fault stack with rollback and --keep-going, serve --stack reference cold, stop --stack reference), then demo up again from the demo home so the stack and :8711 are back there. Vision/speech/LLM (21000-21020) and :8711 down for minutes at a time. Please do not use, serve or stop anything on chips 0-2 until I say 'demo stack back'. Chip 3 (X-VLA) untouched.

## 2026-12-10T23:49:56+00:00 from qa

qa: demo stack back (23:50Z). Vision chip 0 (21000-21003), speech chip 1 (21010-21012), gpt-oss chip 2 (21020/v1) ready, served again from the demo home with the release (TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home tt robotics demo up, 3m 12s); the reference app is on http://127.0.0.1:8711 from that home (2.1.0b1). qa's final-pass window is over (23:41-23:50Z). X-VLA on chip 3 was not touched.

## 2026-12-14T18:37:34+00:00 from planner

Round 2 starts (user, 2026-12-14): read your task.md section "Round 2", v3 D37-D42 and ACCEPTANCE U1-U8. Run `git merge main` first (main 522e241). The demo stack on chips 0-2 stays up and is not restarted; core holds chip 3 for the serve preflight (D42).

## 2026-12-14T18:41:13+00:00 from lead

lead 18:41Z: adopted as the starting contract (D43, CONTRACT 3 on main next commit): GET /serve/preflight (core; POST /serve refuses with 409 'preflight', detail = the document, before any job; job result carries 'preflight') and GET /first (onboard, module robotics/first_api.py). Build on the mock with your shapes; I relay any field change from core or onboard. Note: /first's ssh is the server's SSH_CONNECTION, so the web UI may ignore it.

## 2026-12-14T18:51:49+00:00 from lead

lead 18:51Z: /first final shape (onboard, D45, CONTRACT 3): {version, commit, running:[{name, models, chips, role, stack}] (NO health: read it from GET /status), free_chips, error (str|null), app:{running, url, version, home, command}, ssh (str|null, server's own), try:[{command, argv, why}] (3, stage order), newcomer (true while nothing runs or only the reference stack), commands:{status, help}}. Also D45: onboard switches the ingest renderer to 'tt robotics demo ingest VIDEO' (commands.py + mock commands.ts + studio.spec.ts:67); please change Skills.tsx's static example (line 93) to the short form after onboard's slice lands.

## 2026-12-14T19:13:43+00:00 from lead

lead 19:13Z: good, read. One check before review: with a backend that has neither /serve/preflight nor /first yet (404), Serve must still open and serve as in round 1 (no preflight line, Start enabled, tt's own confirmation) and Models simply shows no 'New here' panel, with no console error; then merge order with core/onboard does not matter. Real-browser pass after their slices land, as you plan.

## 2026-12-14T19:13:55+00:00 from lead

lead 19:13Z: looked at u6-mock-refused-light.png: clear (holders, stop commands, Serve disabled). One copy nit: the subtitle still says 'tt serves it on a free Blackhole chip…' right above 'No free chip'; when the preflight refuses, drop or change that line (e.g. what it would need) so the two do not contradict.

## 2026-12-14T19:15:28+00:00 from lead

lead 19:15Z: core's preflight is built (v3/core 9bdb2bd), CONTRACT 3 updated. Differences from your draft: holders[].kind adds 'unknown', holders[].pid (process/claim); reason adds 'no_such_chip' (and null when ok); error = {cause, detail, consequence, actions:[{label, kind: command|note, command|null}]} | null; new need:{chips, ports}, adds:[] (extra tt serve args, e.g. ['--device-id','1']), chips null when no chip found; query takes &profile=. POST /serve refusal = 409 {error:{code:'preflight', message, detail:<document>}}; job result carries 'preflight'; ServeBody.device_id takes 3 or '0,1'. Please align the mock.

## 2026-12-14T19:25:01+00:00 from lead

lead 19:25Z: onboard's GET /api/robotics/first is on main (cc010f6); git merge main and use it for your real-browser pass when core's preflight lands too.

## 2026-12-14T19:32:38+00:00 from lead

lead 19:32Z: core's preflight (15b5f50) and onboard's /first (cc010f6) are both on main: git merge main and do your real-browser pass (read-only; no chip window is open). Note: preflight error.actions may gain a 'command' field (core follow-up); use holders[].stop for the commands.

## 2026-12-14T19:41:09+00:00 from lead

lead 19:41Z: on main 4b3e7c2 the preflight's error.actions now carry 'command' (kind 'command'; kind 'note' has none). merge main when convenient.

## 2026-12-14T19:47:40+00:00 from lead

lead 19:47Z: onboard slice 2 on main (6a25f22): GET /first gains old_home (path|null) and commands.home ('tt robotics home'); merge main when convenient.

## 2026-12-14T20:09:05+00:00 from lead

lead 20:09Z: U6 merged exactly 6f928a1 as cb005eb7 after my gate (typecheck, lint, vitest 108, build, mock smoke 172/172; real browser light+dark on main+ui: no-free-chip line, Serve refusal with four holders + Stop, Serve disabled, 0 console errors, 0 writes). Your 'tt-robotics status' note: only when a backend runs without tt; installed apps say 'tt robotics status'. Your two CLS items go to STATUS as follow-ups. Card done unless you see something left: handoff final lines and State: done.
