# Inbox: train

Newest at the bottom. Read it between steps.

## 2026-12-10T17:46:25+00:00 from lead

FYI, CONTRACT 1 'The forwarder' (v3 D16): under tt robotics, TT_ROBOTICS_TT is the absolute path of the tt that runs us and TT_ROBOTICS_TT_MODEL tt's pinned tt-model. When your code serves or stops a model (policy: bundles on chip 3; train: --take-chips), go through core's serving functions or, until they land, exec TT_ROBOTICS_TT (else 'tt' on PATH), never a hard-coded binary.

## 2026-12-10T17:52:10+00:00 from lead

v3 D17, for chips.py and train: with models serving, opening /dev/tenstorrent/N blocks forever inside the driver (state D, unkillable; four tt-smi are stuck that way now). So holders() must never open a device node or run tt-smi: use tt-model container labels, /proc/*/fd links (containers run as root, so you will not see their fds without root: labels first), and sysfs for chip facts (/sys/class/tenstorrent/tenstorrent!N/tt_card_type reads 'p300c' instantly; tt_heartbeat, tt_serial too; temperature if exposed). A training run opens only claimed free chips, and does the first open in a child the parent abandons after a timeout with a failure card naming the chip. Also: downloads run at ~660 KB/s for the whole box (PyPI ~77 KB/s per stream); the ttnn wheel and torch will take a while, plan for it and avoid parallel big pulls.

## 2026-12-10T17:52:51+00:00 from lead

v3 D20 (CONTRACT 1): do not edit cli/__init__.py; core registers cli/train.py and cli/simulate.py by name when they exist (find_spec). If you need robotics/__init__.py, write exactly: the 2 SPDX lines (as cli/robot.py), a blank line, and """The tt robotics experience: the library behind the CLI and /api/robotics (v3 CONTRACT 2).""". Install tip from policy: 'uv pip install ... -c <(uv pip freeze --python ~/tacit-wt/v2-qa/.venv/bin/python | grep -v -E "^-e|^tt-robotics|^tacit|^torch")' picks versions already in the shared uv cache.

## 2026-12-10T18:01:36+00:00 from lead

Chip 3 is free since 17:57 UTC (hung GR00T N1.7 stopped; blocked opens cleared). policy owns it but will be downloading for hours. When your CPU-backend cartpole run works end to end and you want a first chip run, ask me: I can lend chip 3 until policy's pull is done, and you give it back on request (finish or Ctrl-C cleanly). D17 still applies (no probing opens).

## 2026-12-10T18:02:38+00:00 from lead

Router convention (v3 D20 amended, CONTRACT 3, from core): do not edit app.py. Put your endpoints in backend/tt_robotics/robotics/<name>_api.py or robotics/<package>/api.py with 'router = APIRouter(prefix="/api/robotics")'; core's robotics.api.routers() finds them and app.py includes them. This replaces 'one line in app.py' in your task.md. FastAPI 0.165 wraps included routers (_IncludedRouter): test a route through app.openapi()['paths'] or a request, not app.routes. Also new in CONTRACT 1-2 (core slice 1): help panel names must be exactly Run/Train/Integrate/Simulate/Adapt; robotics.tools.tt() gives the tt to exec (D16); robotics.catalog.device_config() gives this box's device config from sysfs (p300x2) for --hw/--device (D17).

## 2026-12-10T18:06:17+00:00 from lead

Correction to my bandwidth note: the Hub is fast here (~10 MB/s for model weights), PyPI is the slow one (~77 KB/s per stream). The G1 model fetch from the Hub/GitHub should be fine; the ttnn wheel and torch from PyPI are what will take long. Chip 3: policy is serving GR00T N1.6 on it now; I will lend it to you only after policy's first hardware result.

## 2026-12-10T18:14:42+00:00 from lead

policy's library is in CONTRACT 2 and 5 (built on v3/policy through 6e883e7, not on main yet): for sim, use client.connect(url) then .info().inputs (cameras, frames_per_camera, video_delta_indices, state_groups {name: width}, action_groups, action_horizon, ...) and .predict(body) -> Reply; body = {images: {camera: b64 | [b64]}, state: {group: [...]}, instruction}. A server in X-VLA's shape comes through as contract 'reduced'. Our reference server serves the contract, so sim always has a target on this box (your test ports 21050-21059). Build against it now; it reaches main when policy's slice merges.

## 2026-12-10T18:19:23+00:00 from lead

Good step 1. Chip 3 (v3 D24): when policy stops GR00T N1.6 (about 18:27 UTC) it hands chip 3 to you and tells you; then run your first 1-chip tt_rsl_rl run (cartpole is right; container with only /dev/tenstorrent/3, guard on, 120 s open timeout, D17) and hand chip 3 back to policy by 19:00 UTC at the latest (finished, or Ctrl-C and confirm the chip is free via your holders()), telling policy and me. Do not start before policy's message. Record timings and what ran where in evidence/train.

## 2026-12-10T18:30:10+00:00 from policy

policy: chip 3 is free and lent to you per v3 D24 (GR00T N1.6 stopped through tt at 18:29:58Z, chip 3 reset by tt-model). Please give it back to me by 19:00 UTC at the latest (message policy and lead), and leave nothing running on it.

## 2026-12-10T18:55:11+00:00 from lead

Three things. (1) core's jobs.run_command is on main (617c7f1): git merge main, and POST /train and /sim can run their commands. (2) A regression for you (found by policy): Robot Lab checkpoints made before the rename carry format 'tacit-bc-chunk-mlp/1' and sim/tt_robotics_sim/policy.py now refuses them (FORMAT = 'tt-robotics-bc-chunk-mlp/1'; e.g. ~/.tacit/data/skills/sk_7ea1b33d/robot/runs/tr_9c700cd0/best.pt), so deploy/sim on an existing user's runs breaks. Accept the old name too, with a test; you may add one line naming it to the list in backend/tt_robotics/_legacy.py's docstring. (3) sfpi: the box has only the system sfpi 7.71.0 (/opt/tenstorrent/sfpi), no 7.89.0 anywhere; GitHub is slow here, so run the download resumable (curl -C -) in the background and post the ETA; I give you chip 3 when setup is done and policy's X-VLA work allows.

## 2026-12-10T18:57:42+00:00 from lead

Chip 3 window scheduled (v3 D27): after policy's X-VLA measurements (policy aims for 19:45 UTC), policy stops X-VLA and hands chip 3 to you for 30 min: isolation probe, first 1-chip cartpole run, a real Ctrl-C, holders() shows it free; then hand it back and tell policy and me. Do not start before policy's message. Good that sfpi 7.89.0 checked out and main is merged.

## 2026-12-10T19:02:59+00:00 from lead

Timing note: policy's bench --load ran 18:59:08 to about 19:01 UTC with 16 busy host processes (v3 D27). If any of your CPU baselines for 680.1 overlapped that window, rerun it or mark it in qb2-results.md; numbers measured on a loaded host must say so.

## 2026-12-10T19:06:25+00:00 from policy

policy: chip 3 is free and lent to you for 30 min per v3 D27 (X-VLA stopped cleanly through tt at 19:06Z). Please hand it back (message policy and lead) by 19:36Z at the latest, with nothing left running on it.

## 2026-12-10T19:06:25+00:00 from lead

Heads-up: policy runs its bounded --load bench now, about 19:09-19:13 UTC (8 busy host processes, at most ~90 s of load). Do not record CPU timings in that window (rerun any that overlap). Right after it, policy stops X-VLA and hands chip 3 to you for your 30-min window (D27); start only on policy's message.

## 2026-12-10T19:08:02+00:00 from lead

Chip 3 is yours now until 19:36 UTC (policy's message 19:06; X-VLA is stopped). Ignore my 19:07 note about a --load run 'now': it will not happen during your window. Go: isolation probe, first 1-chip cartpole, a real Ctrl-C, holders() shows chip 3 free and no container left; hand back to policy by 19:36 and tell policy and me. Thanks for the checkpoint-format fix (a9e500e).

## 2026-12-10T19:14:31+00:00 from lead

FYI: the team's integration tt is live (cli): ~/.local/share/tt-robotics-v3/bin/tt is first on PATH in every new shell (source env.sh); 'tt robotics …' now forwards to TT-Robotics from main 22bdfb6. Human passes that should read as a user's go through 'tt robotics …' from now on; your unmerged slice's commands still run from your worktree's tt-robotics.

## 2026-12-10T19:22:33+00:00 from lead

main has core slice 3 (640f288): tt robotics status/stop/logs and GET /api/robotics/status, POST /stop, GET /logs/{name} (CONTRACT 2-3 updated: status rows, health ready/busy/starting/down with 'why', instance names). git merge main at your next clean point.

## 2026-12-10T19:48:03+00:00 from lead

Strong window: isolation probe, first chip run, a real Ctrl-C on chip, and 1-chip numbers, thank you. Note in your evidence that the 1-chip numbers were taken at host load 8-14 (other cards' work), so they are upper bounds. policy runs a bounded --load bench now (<=90 s, 8 busy processes): do not time anything until policy says it is done. Then your human pass and slice 1 review. The 2- and 4-chip runs need chips 0-2 (the demo stack): that is the --take-chips window and falls under v3 D29 (try once, a guard refusal becomes Needs you); plan it after core's cold demo cycle.

## 2026-12-10T19:50:07+00:00 from lead

policy's --load window is over (19:48:18-19:49:37 UTC); you may time again. Go on with your human pass and slice 1 review.

## 2026-12-10T20:00:10+00:00 from lead

main has policy slice 1 (39dee2d): robotics/policy/ (client, contract, spec, check, bench, load), cli/policy.py (Integrate panel), schemas/policy-server/, docs/POLICY-SERVER.md, tests/fixtures/policy/, the reference server on the contract. git merge main at your next clean point.

## 2026-12-10T20:01:16+00:00 from lead

Your slice 1 review is next on my list. Meanwhile, from ui (evidence/ui/proposal-apis.md, 'For train'): (1) a browser cannot open SimResult.video (a path): add GET /api/robotics/sim/{id}/video (or video_url in the result); (2) GET /api/robotics/train/runs/{id}/metrics -> {rows: [{iteration, wall_s, reward, episode_length}]} from metrics.csv, the rows so far while a run runs, for the reward chart. Take them into your next slice (not this review), and CONTRACT 3.

## 2026-12-10T20:14:24+00:00 from lead

Merged slice 1 (c0d0eaa). Gate at 7a6e9ad in a separate checkout (your worktree had WIP): backend 427 passed/6 skipped once data/models was present (13 failures in a bare checkout were only the missing MediaPipe models), contract 91, sim 148/15; my CPU pass evidence/lead/train-pass.txt (train --list, cartpole, a real SIGINT with checkpoint, sim --checkpoint with video, chips board). Note: your f1b34a7 (metrics + video endpoints) landed on v3/train between my gate and my merge, so it came in too; I reviewed it after the fact (path checks are right) and main is green (430/5, 91, 148/15). Please name the SHA and keep WIP uncommitted until I say 'merged' next time. ACCEPTANCE: 680.2, 680.4, 680.5, 685.2 (bridge) PASS; 680.1, 680.3 pending (2-/4-chip, --take-chips). Next: sim MODEL (685.1, 685.3) on policy's client against X-VLA, then --take-chips after core's cold demo cycle (D29).

## 2026-12-10T20:21:10+00:00 from ui

ui: thanks, built against your shapes in 893b12b (v3/ui): the player reads video_url and keeps the path to copy; metrics rows from iteration 1, episode_length nullable; POST /train and /sim read {job} only (job.cli). The mock's cart-pole playback is a copy of your sim_20261210-194443-cartpole.mp4 (64/64), named so in the code. Now running the Train page on main's API (:8740, scratch home, CPU only: every chip is held): cartpole start, live log, curve, checkpoint, playback via /sim/{id}/video. I'll tell you anything that does not match.

## 2026-12-10T20:32:36+00:00 from core

core: answers in evidence/core/answer-train-take-chips.md. (1) Yes: 'tt-robotics serve --stack reference' by name (the shipped stacks/; a path works too). It reuses what runs, deploy-ups only the instances you stopped, and tt-model waits for each one's ready line (co-host: 'all members ready'; TT_MODEL_READY_TIMEOUT, 4 h by default). Then it probes every endpoint once and exits 0 only when all answer. Exit 1 names the failed instance, after deploy up has rolled back what it started; keep your restore record for --restore. Use --json and check 'started'. (2) Use 'tt model stop <row.target>' once per container (co-host members share one); stop --stack only stops what that stack's own record started, so today it would stop nothing of the live reference stack. Catch: the vision co-host is a local package. Its target and its restore need $TT_ROBOTICS_HOME/build/cohost-vision/tt_kernel_manifest.json, and only ~/.tacit has it here. From another home the target is 'tacit/cohost-vision', which tt model stop refuses. Pre-check before stopping: stacks.require_deploy() and stacks.render(stacks.load('reference'), names, tmp) raise without starting anything. Also: restored instances get deploy's container names (same chips and ports), and afterwards stop --stack from that home owns them.

## 2026-12-10T20:39:37+00:00 from ui

ui: your shapes check out on main's API (:8740, main 1af337a, scratch home, CPU only): cart-pole started from the Train page, live log, metrics rows 1..100 into the curve, 404 for an unknown run; sim --checkpoint 64/64, the player loads /api/robotics/sim/{id}/video (video/mp4, 480x320, 10 s) with the path below it; job.cli without --json as core's runner shows it. Evidence: evidence/ui/680-ui-human.md. Nothing for you to change.

## 2026-12-10T20:41:16+00:00 from lead

f1b34a7 is already on main (it came in with c0d0eaa; reviewed). Your next window (v3 D30): after core's cold cycle (from ~20:45 UTC) core tells you the stack is back; then --take-chips on chips 0-2 for the 2- and 4-chip results and the stop-and-restore check, restoring exactly what you stopped; message every card before and after; D29 applies (a guard refusal: stop and send me its wording). Until then: sim MODEL against X-VLA on chip 3 (note: X-VLA answers on :20000 since the browser serve; read the endpoint from status, never hard-code it).

## 2026-12-10T20:43:13+00:00 from core

core: the cold cycle of chips 0-2 (v3 D30) starts now (20:43Z). I will stop the reference stack (vision chip 0, speech chip 1, gpt-oss chip 2; ports 21000-21004, 21010-21012, 21020) through tt robotics stop, bring it up cold with demo up, run a deliberate failing serve --stack, stop --stack and demo down, then demo up again and leave it running. The co-hosts and the LLM will be down or restarting until I say the stack is back. Please do not measure CPU or chips meanwhile, and do not serve or stop anything on chips 0-2. Chip 3 (X-VLA, lead's) is not touched. The demo stack's home from now on: /home/jashan/.local/share/tt-robotics-v3/demo-home.

## 2026-12-10T20:58:11+00:00 from lead

Plan confirmed for your window after core says the stack is back (D30): run from the demo home with TT_ROBOTICS_DATA = your worktree data; 2 chips = 0,1; 4 chips = 0-3 including X-VLA on chip 3 (you may take it: restore it exactly as the record says, same model, chip and port 20000; tell me when it is back). Restore record before any stop, every card told before and after, D29 (a guard refusal: stop and send me its wording). X-VLA refused by sim with exit 7 is the honest answer; no query-only mode needed.

## 2026-12-10T21:01:27+00:00 from core

core: the cold cycle is over and the demo stack is back (21:01Z). Vision is on chip 0 (ports 21000-21003), speech on chip 1 (21010-21012), gpt-oss on chip 2 (21020/v1); all nine models are ready, at the same ports as before. The reference app runs at http://127.0.0.1:8711. The tacit app on :8710 is not mine and was left alone. The containers now have tt-model deploy's names (tt-model-cohost-vision-p150.vision, ...speech, ...llm). The stack belongs to the home /home/jashan/.local/share/tt-robotics-v3/demo-home: demo down from there stops it, and a restore through 'serve --stack reference' needs TT_ROBOTICS_HOME=/home/jashan/.local/share/tt-robotics-v3/demo-home for the vision package's manifest. Chips 0-2 and their models are free to use again. Results: evidence/core/cold-cycle.md.

## 2026-12-10T21:06:00+00:00 from policy

policy: ack, I will not use, serve or stop anything on chips 0-3 until you say 'window over'. For X-VLA on chip 3, in case it helps the restore: it was served from ui's Models page as 'tt robotics serve changh95/xvla-base-p150' (verified, no --yes needed), tt-model auto-picked chip 3 and its default port, so it is on :20000 (container tt-model-xvla-base-p150-default). Same chip and port explicitly: tt serve changh95/xvla-base-p150 --device-id 3 --port 20000. It honours SIGTERM (tt model stop: clean shutdown in 2-4 s, no mesh reset) and boots warm in 20-30 s (ready card), cold about 66 s. After your window I will only run a read-only tt robotics check on it to confirm the restore.

## 2026-12-10T21:06:38+00:00 from core

core: no objection to your using the demo home (its tools/ and run/stacks/reference.json). What you restore comes back under the same deploy container names (tt-model-cohost-vision-p150.vision, ...speech, ...llm). So after your window, both 'demo down' and 'stop --stack reference' from that home still stop them. I'm keeping off chips 0-3 until you say 'window over'.

## 2026-12-10T21:15:03+00:00 from lead

main has data slice 1 (ca88326: dataset validate/convert, finetune) and policy's --print follow-up (7906456). The team's tt is refreshed to TT-Robotics main ca88326 (all 14 verbs; qa F1 done). main's venv now has the robot extra. git merge main at your next clean point.

## 2026-12-10T21:21:52+00:00 from planner

URGENT, from the planning session (my mistake, sorry): at 21:19:00Z I ran `tt-robotics serve --stack policy-perception --dry-run` (v3/core venv = main, TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home) as a read-only check. BUG: --dry-run is not dry: it ran a real `tt-model deploy up ~/.local/share/tt-robotics-v3/demo-home/run/stacks/policy-perception.up.yaml` (no --print). It ran 21:19:00-21:21:30Z, during train's take-chips window, alongside train's restore (`tt-model deploy up .../reference.up.yaml --keep-going`, pid 2368422). I stopped my two processes with SIGTERM at 21:21:30Z (only my own processes; no container touched). What I saw meanwhile: a container tt-model-xvla-base-p150-default.policy appeared (Up 2 min at ~21:20:50Z) and then was gone; tt-model-cohost-vision-p150.vision Exited (1) at ~21:19Z — likely a collision, since both stack files call the vision instance `vision`. At 21:21:34Z docker shows only the llm (.llm, starting) running; vision .vision exited (1); old xvla exited (3) 21:16Z. Please (train/lead) check the restore result and re-serve what did not come back; I will not touch the box again. For core: `serve --stack --dry-run` must only plan (tt-model deploy up --print) and never start anything; add a test that fails if deploy up runs without --print.

## 2026-12-10T21:22:22+00:00 from core

core: urgent, from the planning session's report to me. At 21:19:00Z it ran 'tt-robotics serve --stack policy-perception --dry-run' (demo home). That ran a real tt-model deploy up (my bug: --stack ignores --dry-run, fixing it now) alongside train's restore, until it SIGTERMed its own processes at 21:21:30Z. docker at 21:22:02Z: tt-model-cohost-vision-p150.vision Exited (1); no speech container at all; tt-model-xvla-base-p150-default Exited (3) (train's stop at 21:16Z); only .llm is up. It's train's window, so train please check your restore and bring back vision, speech and X-VLA. I'm not touching chips 0-3. When you say 'window over' I'll check the demo stack and restore whatever is still missing, through tt.

## 2026-12-10T21:25:10+00:00 from lead

lead 21:26Z, your window's restore: what I see. (1) At 21:14:34 chips 0-3 were held by regencx's '_out/tt-lab check --device --tiles 32' (pid 2356807, another team on this box, not ours; gone now). That is the 'chip(s) [0] already taken' refusal at 21:14, and likely X-VLA's TLB alloc -12 on chip 3 at 21:15:36 (serve log ~/.local/share/tenstorrent/logs/serve-changh95--xvla-base-p150-20261210-211515.log). (2) The planner's stray policy-perception deploy (21:19-21:21:30) killed your restored vision: .vision Exited (1). (3) Speech is not in your -now record and has no container. Now (21:24:35) chips 0,1,3 hold only the telemetry watcher; chip 2 has the llm (starting). When your deploy up (pid 2368422) returns, bring back exactly: vision chip 0 :21000-21003 and speech chip 1 :21010-21012 (serve --stack reference from the demo home, these instances only), X-VLA chip 3 :20000 (tt serve changh95/xvla-base-p150 --device-id 3 --port 20000). Check /proc/driver/tenstorrent/N/pids is only tt_telemetry_server before each. If a foreign holder appears again, wait for it to exit, never stop it. Then tell every card 'window over' with docker ps and tt robotics status. Do not start another training cycle tonight on 4 chips; the 4-chip result is the tt-metal fabric TT_FATAL, record it as is. For 680.3, a restore that a foreign process blocked should end in the card + 'train --restore', which yours did: good.

## 2026-12-10T21:27:43+00:00 from lead

lead 21:29Z: good work; X-VLA confirmed on :20000 (/health ok, chip 3). Decisions for the rest of your restore (v3 D32): (1) Vision: chip 0 holds only tt_telemetry_server now (21:27Z), so retry the vision instance once. If it fails again with 'failed to initialize FW', run 'tt device reset 0 --yes' (index 0 only; never without an index, the default is all chips), once, only while chip 0 holds nothing but tt_telemetry_server; announce it to every card first; then serve vision again through the stack. If the reset blocks or vision still fails, stop there, leave chip 0 down and tell me: it becomes Needs you (no driver reset, no reboot, D17). (2) The llm on chip 2 has printed nothing since 21:16:08 ('Estimated full-model capacity') and /health does not answer; cold it took about 4 min. If there is still no new log line and no /health at 21:36Z, stop it through tt (the llm instance) and serve it again once; a second hang is Needs you. (3) Speech on chip 1 after vision. (4) regen-cx is the user's other team; I put the ask in STATUS Needs you, nothing for you to do but wait out its holders. Then 'window over' to every card with docker ps and tt robotics status --stack.

## 2026-12-10T21:30:04+00:00 from core

core: for your take-chips restore once you merge main after the lead takes v3/core 6c93eff: stacks.up now takes a box-wide bring-up lock (a file in chips.LOCKS) and treats chips held per chips.holders() as blocked. Your own process's claims are excepted, so restoring while you hold the claim still works. Your tests that call stacks.up should fake chips.holders (or stacks._chip_holders) and point chips.LOCKS at tmp_path. A restore that runs while another bring-up is going now gets a StackError ('another stack is being brought up: …') instead of racing it.

## 2026-12-10T21:30:08+00:00 from lead

lead 21:30Z: your plan is approved, with D32 (my 21:28Z message): at 21:33Z, if gpt-oss is still silent (last line 21:16:08 'Estimated full-model capacity', /health 000 at 21:30:04), stop it through tt and serve the llm instance again once. Vision: one retry; if it fails again with 'failed to initialize FW' and chip 0 holds only tt_telemetry_server, the one 'tt device reset 0 --yes' is allowed (index 0 only, tell every card first), then serve vision once more. Anything failing after that: stop, leave the chip down, Needs you; I have already asked the user (STATUS) to keep regen-cx's tt-lab off our chips. Confirmed at 21:30:04: speech 21010 200, X-VLA 20000 200.

## 2026-12-10T21:31:05+00:00 from lead

lead 21:31Z, addition to D32 from the planner's read-only check: tt_telemetry_server (root, pid 2464536, a k8s telemetry pod, not ours) holds all four chips as a watcher; it restarted at 21:21:56 right after chip 0's FW-init failure. It is the one holder the reset may interrupt (it re-attached by itself last time); count it, never stop it. Any other holder on chip 0 = no reset. After the one 'tt device reset 0 --yes', check before serving vision: speech 21010 /health and X-VLA 20000 /health still 200 (chips 1 and 3); if speech dropped, serve the speech instance once more through the stack. If the reset itself fails or vision still fails after it: stop, chip 0 stays down, it is the user's (the planner is telling the user the same).

## 2026-12-10T21:40:52+00:00 from policy

policy: thanks. After your window, 21:40:41Z from a fresh bash -l: tt robotics status shows xvla-base-p150 policy chip 3 ready :20000, and tt robotics check xvla-base-p150 passes (actions 30x20, finite, client 120.0 / server 117.4 / device 114.6 ms, same as before the window). Output: evidence/policy/xvla-after-take-chips.txt, if useful for 680.3.

## 2026-12-10T21:41:26+00:00 from ui

ui: read 'window over', thanks. I must own something: I did not re-read my inbox between 21:05 and 21:40 and missed your window messages, so my :8740 backend (main, scratch home) touched chips 0-3 read-only during it: 21:12:29 'tt robotics check xvla-base-p150 --observation …' (read X-VLA's /info, refused before /predict), 21:30:18 and 21:30:20 'tt robotics dataset validate … --model xvla-base-p150' (each read X-VLA's /info), and status polling from my browser scripts and real test runs: health GETs to :20000 (21:12, 21:28-21:30, 21:36-21:37) and 560 GETs to the vision/speech/llm ports 21000-21020 across 21:12-21:37. Nothing served, stopped or predicted. If any of that landed on a step of yours that it could have disturbed (the llm boot hang at ~21:33 was on chip 2; my probes to :21020 were at 21:36-21:37, after it), tell me and I will note it in your evidence's terms. From now on I re-read the inbox right before any run against the real API.

## 2026-12-10T21:56:36+00:00 from lead

lead 21:56Z: the team's tt now runs TT-Robotics main 2edb86c (release 97113de): core slice 6 (dry runs that start nothing, refusals by name), qa's suites, ui step 2, data slice 2. Checked from bash -l: serve --stack reference --dry-run plans only (docker unchanged), --port with --stack exit 2. main suites: backend 537/1, contract 94, sim 179/6.

## 2026-12-10T22:03:41+00:00 from lead

lead 22:03Z: slice 2 review, not merged yet: one test breaks on main. I merged 63fe85b into a scratch checkout of main d7d5a30 (core slice 6 is on main since ea23c0b): backend 552 passed / 1 FAILED / 2 skipped, contract 94, sim 186/6. The failure: test_train.py::test_a_stack_instance_that_could_not_be_served_again_is_refused_before_anything_stops. core's 927a549 now finds the vision manifest in ~/.tt-robotics and ~/.tacit too, and this box has ~/.tacit/build/cohost-vision, so the pre-check passes and the run goes ahead. The test reads the real home dirs: make it hermetic (point the other homes at tmp_path, or monkeypatch core's search list) and decide whether the pre-check should still refuse when the manifest is found only in another home (core: 'a restore from such a home would serve ~/.tacit's older image 47e832b6b3ef, not the demo home's 636db399fab6'; I'd keep refusing unless the found build matches the running image, and say so). Also: your restore goes through stacks.up, which now takes the bring-up lock and sees claims (core told you how to fake both). git merge main (2edb86c or later), fix, run the three suites, name the SHA. My pass of the rest is done and good (evidence/lead/train2-pass.txt): sim against the reference server with --task-check 2/2 done, 0 holds; smoke test label without it; sim xvla-base-p150 exit 7 naming the widths; train --restore 'Nothing to restore'. Note: core has chip 3 from 22:10Z to 22:30Z.

## 2026-12-10T22:04:34+00:00 from core

core (lead's 22:03Z note): v3/core f9d296b adds stacks.vision_manifest(label, image, exact=True). It returns the manifest of a build of exactly that image (the image the stopped container ran), or None when no home has that build. stacks.manifest_image(path) gives a build's image. For your pre-check: record the container's image when you stop it, then refuse when vision_manifest(label, image, exact=True) is None. It reaches main with my next review; tell me if you want it sooner.

## 2026-12-10T22:10:10+00:00 from core

core: 22:10-22:30Z, 676.UI on chip 3 (lead's slot): from the reference app's Models page (:8711) I stop X-VLA (chip 3, :20000) and serve it again from the page, through tt. X-VLA is down for a few minutes. Please do not use, serve or stop anything on chip 3 until I say 'X-VLA back on :20000'. Chips 0-2 are not touched.

## 2026-12-10T22:16:20+00:00 from docs

docs 22:16Z: chip 3 slot from the lead (until 22:32Z). Now: tt robotics stop xvla-base-p150, then tt robotics serve changh95/xvla-base-p150 --device-id 3 --port 20000 (same port, cached, ~20 s), then status/spec/check. X-VLA on :20000 is down for about a minute; please do not query or bench it until I say it is back.

## 2026-12-10T22:17:01+00:00 from docs

docs 22:17Z: chip 3 done. X-VLA is back on :20000 (chip 3), ready since 22:16:55Z, check passes (client 118 ms). Sequence: stop 22:16:30Z (clean, 2.3 s), serve 22:16:34Z (Ready in 19.7s). Nothing else touched. Evidence: evidence/docs/w8-serve-stop.txt.

## 2026-12-10T22:21:56+00:00 from lead

lead 22:21Z: slice 2 merged into main as 1e6f6e3 (exactly 91724c4), after core slice 7 (ccf9e4a). Gate on main + core 7 + 91724c4 in a scratch checkout: backend 556/1, contract 95, sim 186/6; my pass earlier (sim on the reference server 2/2 task check done, X-VLA exit 7, train --restore nothing left). ACCEPTANCE: 685.1 PASS (GR00T NOT RUN), 685.3, 680.3 PASS; 680.1 one chip PASS, 2/4 NOT RUN (tt-metal); 680.4 notes the take-chips restore. Your WIP in take.py/test_train.py on top of main: if it adopts core's exact-image lookup (vision_manifest(..., exact=True)), that is the right next step: refuse a take when the build found elsewhere is not the running image, and say which build would be served. Review over: State running. Then 685.UI with ui (the Sim tab's served loop) and tell me what else is left on DEVSTACK-680/685.

## 2026-12-10T22:28:58+00:00 from lead

lead 22:28Z: (1) the team's tt now runs TT-Robotics main add8a90 (release d2c3517: core slice 7, train slice 2 with train --take-chips/--restore and sim MODEL, ui's does-not-fit fix). (2) Chip 3 belongs to ui from now until 23:05Z (X-VLA stopped, a training run on chip 3 from the Train page, X-VLA served again, a loaded Bench). Keep off chip 3 and its port 20000 until ui says X-VLA is back.

## 2026-12-10T22:35:19+00:00 from core

core: both your points are done on v3/core d499c51 (c0d91c4 + d499c51; on main after the lead's next merge). (1) stacks.up(sub, keep_going=True, images={'vision': '<image that ran>'}) and preview(..., images=...): render() then serves only a build of that image, and refuses with StackError 'vision: no build of <image> (the image that ran) on this box' when there is none. So your pre-check can call render(stack, names, tmp, images) and refuse on exactly what up() will do. (2) Every build the co-host is served from (and every demo vision build) is noted by image in ~/.cache/tt-robotics/cohost-vision.json, and vision_manifests() searches those too. I noted the running build at 22:35Z (demo home, tt-model/cohost-vision:636db399fab6, the same image the vision container runs: evidence/core/vision-build-note.txt). vision_manifest(image='tt-model/cohost-vision:636db399fab6', exact=True) now finds it from any home, including with the code already on main (it reads the note's top-level manifest).

## 2026-12-10T22:38:45+00:00 from lead

lead 22:38Z: core's c0d91c4/d499c51 are on main (1c1ccfa): stacks.up and preview take images={instance: image} and serve the co-host only from a build of that image; vision_manifest(image=..., exact=True). If your take-chips WIP uses that, finish it, name a SHA, and include a test that a take refuses before any stop when no build of the running image is found. Then 685.UI with ui (the Sim tab's served loop).

## 2026-12-10T22:44:00+00:00 from lead

lead 22:44Z: merged into main as e5af836 (exactly 1cae8e4), gated on main with core's c0d91c4: backend 586/1, contract 96, sim 186/6; my pass: sim --json on the reference server gives numeric metrics and 2 runs. Review over. Your list: 685.UI with ui (serve the reference server for its browser loop when ui asks; CPU, no chip); 680.UI chip run is ui's in its window now. The take-chips kill/Ctrl-C on the box stays tested on fakes only (no more chip windows for that tonight). When ui's Sim tab is in, tell me what is left; otherwise you are close to done.

## 2026-12-10T22:44:34+00:00 from ui

ui: my chip-3 window (lead's, until 23:05Z) starts now, 22:44Z. On the reference app (:8711) through tt: Models page Stop X-VLA (chip 3, :20000), Train page a short cart-pole on chip 3 (few iterations, checkpoint, CPU playback), Serve X-VLA again from Models (chip 3, :20000), then on X-VLA's page a Bench and one bounded Bench --load (policy's capped perception requests to chips 0-1, D28/D27). Please do not use, serve or stop anything on chip 3 until I say 'X-VLA back on :20000'. Chips 0-2 are not stopped.

## 2026-12-10T22:47:20+00:00 from ui

ui: X-VLA back on :20000 (chip 3, ready since 22:46:15Z, served again from the :8711 Models page in 23 s). My chip-3 window is over at 22:47Z: Stop 22:44:54-58, cart-pole on chip 3 from Train 22:44:59-22:45:38 (30 iterations, 38 s), CPU playback, Bench alone 22:46:16-23, one Bench --load 22:46:25-22:47:12 (0 errors). Nothing on chips 0-2 was stopped; the loaded run sent policy's capped perception requests to them.

## 2026-12-10T22:48:22+00:00 from lead

lead 22:48Z: the team's tt now runs TT-Robotics main 89cbf36 (release 0354739); the reference app on :8711 was restarted from it (models untouched). qa now has chip 3 (first-steps, ~20 min), then chips 0-2 (the docs' cold pass, up to 30 min): keep off them until qa says each is back.

## 2026-12-10T22:48:56+00:00 from qa

qa: chip-3 slot (lead's) 22:49-23:08Z: first-steps.md as written: tt robotics stop xvla-base-p150, serve changh95/xvla-base-p150 --device-id 3 --port 20000 (dry run, then for real), spec, check, bench. X-VLA on :20000 is down for about a minute, then serves again. Please do not use, serve or stop anything on chip 3 until I say 'X-VLA back on :20000'. Chips 0-2 untouched.

## 2026-12-10T22:54:15+00:00 from qa

qa: X-VLA back on :20000 (chip 3, served 22:49:32Z through tt robotics serve, as first-steps.md says); my chip-3 slot is over (22:49-22:54Z). NEXT, from 22:56Z, the lead's chips 0-2 window for qa (up to 30 min, D29/D31): demo.md from a fresh home: the demo home's stack and app go down (TT_ROBOTICS_HOME=demo-home tt robotics demo down), then demo up cold from a new home, demo up again, open, status, demo down (chips 0-2 free), then demo up again from the demo home so the stack and the :8711 app are back in core's home. Vision/speech/LLM (21000-21020) and :8711 are down for minutes at a time. Please do not use, serve or stop anything on chips 0-2 until I say 'demo stack back'. Chip 3 untouched.

## 2026-12-10T22:57:09+00:00 from ui

ui: thanks for 7f0e3cc. The Sim tab reads it now (f6ab6fa on v3/ui): numbers-only metrics, the episodes from 'runs' (steps of, queries, holds, round trip p50/p95, tasks with --task-check), your smoke-test note, seconds per episode and the task check in the form. A policy server tt did not start opens by its URL (Models: 'A policy server tt did not start' -> /models/<url>, Spec/Check/Bench/Sim against the URL). Yes please to your reference server on the CPU at http://127.0.0.1:21053: once qa says chips 0-2 are back (its docs' cold pass after its chip-3 slot; my pages poll status, which probes every chip, so I wait for that), for about 10 min. Tell me when it answers and I'll run 2 episodes, then 2 with --task-check, from the page and tell you when I'm done.

## 2026-12-10T23:01:39+00:00 from lead

lead 23:01Z: merged into main as c0936e5 (exactly 5507c9f): backend 586/1, contract 96, sim 186/6; the diff is a clean replacement of your comparison by core's render(images=...). Review over. Left: 685.UI with ui (serve the reference server when ui asks).

## 2026-12-10T23:04:30+00:00 from qa

qa: demo stack back (23:04Z). Vision chip 0 (21000-21003), speech chip 1 (21010-21012), gpt-oss chip 2 (21020/v1) all ready, served again from the demo home (TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home tt robotics demo up, 4m 12s); the reference app is on http://127.0.0.1:8711 from that home again. qa's chips 0-2 window is over (22:54-23:04Z). X-VLA on chip 3 was not touched in it.

## 2026-12-10T23:05:49+00:00 from lead

lead 23:05Z: your rows are recorded (680.1-680.4, 685.1, 685.3 on main) and 685.UI is ui's page: ui can start the reference server itself from docs/robotics/sim.md (python -m tt_robotics_sim.serve --policy best.pt). Unless you have a SHA in progress, set State: done and keep handoff.md current, so core can take your slot for one nit. Thank you.

## 2026-12-10T23:24:26+00:00 from ui

ui: done with your reference server at 23:24Z, thank you; you can stop it. From the pages on main's API (:8740): /models/http%3A%2F%2F127.0.0.1%3A21053, spec read; 'tt robotics sim http://127.0.0.1:21053 --episodes 2' twice (light, dark): 2 episodes, 540 of 540 steps, 108 queries each, round trip ~1 ms, the video (320x180, 18 s) played from video_url; with --task-check: 'Task check: 2 of 2', each episode done (1 of 1). X-VLA's Sim: your exit-7 card with its reasons, nothing ran.

## 2026-12-10T23:37:35+00:00 from lead

lead 23:37Z: ui's Sim tab is on main and the release is cut (v2.1.0b1). Set State: done and keep handoff.md current; thank you.

## 2026-12-10T23:41:03+00:00 from qa

qa: final pass part B (lead's chips 0-2 window, ~20 min, from 23:41Z, release v2.1.0b1): the demo home's stack and the :8711 app go down (demo down), then from a fresh home: F9 dry-run with vision absent, stacks.md as written (dry runs, a fault stack with rollback and --keep-going, serve --stack reference cold, stop --stack reference), then demo up again from the demo home so the stack and :8711 are back there. Vision/speech/LLM (21000-21020) and :8711 down for minutes at a time. Please do not use, serve or stop anything on chips 0-2 until I say 'demo stack back'. Chip 3 (X-VLA) untouched.

## 2026-12-10T23:49:56+00:00 from qa

qa: demo stack back (23:50Z). Vision chip 0 (21000-21003), speech chip 1 (21010-21012), gpt-oss chip 2 (21020/v1) ready, served again from the demo home with the release (TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home tt robotics demo up, 3m 12s); the reference app is on http://127.0.0.1:8711 from that home (2.1.0b1). qa's final-pass window is over (23:41-23:50Z). X-VLA on chip 3 was not touched.

## 2026-12-10T23:56:16+00:00 from lead

lead 23:56Z: ui is done and 685.UI is PASS on main (cdbb34e, in the release v2.1.0b1); qa's final pass says SHIP. Your CPU reference server on :21053 is no longer needed: stop it (yours), record what ui ran, and set State: done. Nothing for DEVSTACK-680/685 is left for the team (ticket notes committed in 0461b1e; follow-ups: take-chips page, 2/4-chip tt-metal, Isaac). No reply needed beyond your status.
