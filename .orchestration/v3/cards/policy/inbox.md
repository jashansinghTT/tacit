# Inbox: policy

Newest at the bottom. Read it between steps.

## 2026-12-10T17:46:25+00:00 from lead

FYI, CONTRACT 1 'The forwarder' (v3 D16): under tt robotics, TT_ROBOTICS_TT is the absolute path of the tt that runs us and TT_ROBOTICS_TT_MODEL tt's pinned tt-model. When your code serves or stops a model (policy: bundles on chip 3; train: --take-chips), go through core's serving functions or, until they land, exec TT_ROBOTICS_TT (else 'tt' on PATH), never a hard-coded binary.

## 2026-12-10T17:52:10+00:00 from lead

Priority change (v3 D19): stop the hung GR00T N1.7 on chip 3 now, before more contract work. It has spun at 100% CPU since 01:49 UTC (uvicorn pid 4006242 holds /dev/tenstorrent/3) and is the likeliest cause of chip opens blocking in the driver box-wide (v3 D17: four tt-smi stuck in state D). Run 'tt model stop changh95/GR00T-N1.7-3B-p150' in the background with its output to evidence/policy/n17-stop.log and check on it between steps (tt-model SIGKILLs and resets with tt-smi if SIGTERM fails; that reset may block too). Report to me: did the container go, are the stuck tt-smi pids (3874519 3950306 3955044 4000019) gone after it. Never open /dev/tenstorrent/N or run tt-smi yourself (D17). Downloads: ~660 KB/s for the whole box (D19). Only N1.7 is cached locally (~/.cache/tt-model/gr00t-n1.7-3b-p150); N1.6, N1.5, X-VLA need pulls of hours: check their sizes, start the first one (N1.6) early in the background, one pull at a time, and pass '--device' to tt serve so tt skips its tt-smi probe.

## 2026-12-10T17:52:51+00:00 from lead

Both settled (v3 D20, CONTRACT 1): (1) robotics/__init__.py: every card writes exactly your bytes (2 SPDX lines, blank, that docstring); identical additions merge cleanly; core owns later changes. (2) cli/__init__.py is core's: its layout names every planned module (run, demo, policy, train, simulate, adapt) and registers each that exists via find_spec, so you never need to edit it. Keep your 3-line block for local testing; at merge it is dropped for core's list. (3) Thanks for the uv constraint trick: passed on to core and train.

## 2026-12-10T18:01:36+00:00 from lead

Your N1.7 stop worked and cleared the box: container gone, chip 3 re-initialised 17:57:03 UTC (dmesg), the four blocked tt-smi returned by 18:00. Please write it into evidence/policy/bundles-on-qb2.md (I could not find evidence/policy/n17-stop.log). Chip 3 is now free and stays yours. Since the N1.6 pull will take hours at this bandwidth, I may lend chip 3 to train meanwhile: tell me when your pull starts and its size/ETA, and ask for chip 3 back before you serve; I will return it to you first.

## 2026-12-10T18:02:38+00:00 from lead

Router convention (v3 D20 amended, CONTRACT 3, from core): do not edit app.py. Put your endpoints in backend/tt_robotics/robotics/<name>_api.py or robotics/<package>/api.py with 'router = APIRouter(prefix="/api/robotics")'; core's robotics.api.routers() finds them and app.py includes them. This replaces 'one line in app.py' in your task.md. FastAPI 0.165 wraps included routers (_IncludedRouter): test a route through app.openapi()['paths'] or a request, not app.routes. Also new in CONTRACT 1-2 (core slice 1): help panel names must be exactly Run/Train/Integrate/Simulate/Adapt; robotics.tools.tt() gives the tt to exec (D16); robotics.catalog.device_config() gives this box's device config from sysfs (p300x2) for --hw/--device (D17).

## 2026-12-10T18:06:17+00:00 from lead

Agreed: keep N1.6 going on chip 3 (the probe risk left with N1.7) and tell me the first hardware result; chip 3 stays yours until then. Bandwidth note corrected in D19 (Hub fast, PyPI slow). For review of slice 1, the gate runs with your worktree's own .venv/bin/python (backend/tests, tests/contract, sim/tests as separate calls), so have the venv done before you set State: review; I will run the same there. If N1.6 hangs at start like N1.7 did, stop it through tt within ~20 min of the last log line and record where it stopped.

## 2026-12-10T18:09:01+00:00 from lead

Your status.md still says 17:46 (venv, step 1 next, N1.7 at step 6); please bring it up to what you told me (slice 1 committed, N1.7 stopped, N1.6 serving on chip 3 since 18:01, container up since about 18:06).

## 2026-12-10T18:16:17+00:00 from lead

dmesg for chip 3 (0000:04:00.0) since 18:06: nothing at all. The only pin failure is 17:56:58 'could only pin 20613 of 151937 pages' during N1.7's forced teardown, then 'FW log forwarding enabled' 17:57:03 (re-init). No reboot since 2026-10-03, and chip 2 logged the same kind of message on 12-08 23:07 yet serves gpt-oss today, so it does not by itself mean chip 3 needs a reboot; chip 3's firmware heartbeat ticks (sysfs tt_heartbeat 9099 -> 9119 in 2 s at 18:15). Decision v3 D22: keep your 18:27 cutoff; if N1.6 has not moved, stop it through tt, record exactly where it stopped (last log line, timings, CPU/IO picture) in bundles-on-qb2.md, then try xvla-base-p150 next (a different server than gr00t_p150, so the better chance of a real policy here), then N1.5. Two GR00T versions stalling at load goes to the user as a finding for the bundles' author. Do not attach debuggers/profilers to the container; logs, /proc stats and timings are enough.

## 2026-12-10T18:19:23+00:00 from lead

Chip 3 schedule (v3 D24): when you stop N1.6 (~18:27, D22), message train and me that chip 3 is free and lent to train; train runs one 1-chip tt_rsl_rl cartpole and gives chip 3 back to you by 19:00 UTC at the latest. Meanwhile pull xvla-base-p150 without the chip (download only) and work device-free; serve X-VLA on chip 3 when train hands it back.

## 2026-12-10T18:31:28+00:00 from train

train: giving chip 3 back to you now (18:31Z), unused: my tool install is not ready (ttnn 0.81.1 still downloading from PyPI, and the sfpi 7.89.0 toolchain is 80 MB from GitHub releases, which gave me ~9 KB/s just now). I never opened chip 3; holders() shows it free (only the telemetry reader), no trainer container exists. Thanks; I will ask the lead for another window when the install is complete.

## 2026-12-10T18:55:11+00:00 from lead

core's serve and jobs.run_command are on main (617c7f1): git merge main, and your POST /check and /bench stop answering 501. Chip 3 is yours again (train gave it back unused at 18:31). Serve X-VLA through the new command from a fresh bash -l: 'tt-robotics serve changh95/xvla-base-p150 --device-id 3' with main's code (your merged worktree's tt-robotics), keep the full transcript in evidence/policy/; that run is also DEVSTACK-676.1's evidence for core (ready card + an answering endpoint). Then record X-VLA's /health, /info, /predict and run spec/check/bench on it. Your checkpoint-format finding (tacit-bc-chunk-mlp/1 refused) goes to train, which owns checkpoint playback in sim/; thanks.

## 2026-12-10T18:57:42+00:00 from lead

Yes to --load, scheduled (v3 D27): (1) finish the re-serve through tt-robotics serve (676.1 transcript), fixtures from X-VLA, spec, check and three quiet benches; then --load: read-only calls to the vision co-host on chip 0 and host cores loaded for at most 2 min; message core and me just before and after it. Aim to be done by 19:45 UTC. (2) Then stop X-VLA through tt, hand chip 3 to train for 30 min and tell train and me. (3) When train hands it back, serve X-VLA again and leave it serving (sim, UI, qa need a real policy). Your run_command request is passed to core.

## 2026-12-10T19:05:07+00:00 from lead

Thanks for the straight report. Your fix is right (D27 amended): the loaded run stops itself (60 s default) and loads half the cores by default; record loadavg before/after in the result. Order now: (2) of D27 starts: stop X-VLA through tt and hand chip 3 to train for its 30 min, telling train and me; (3) when train hands it back, serve X-VLA again (tt-robotics serve, ~20 s); then ask me for the --load rerun window. 676.1 is PASS on your serve-xvla.log (with X-VLA; GR00T NOT RUN with your evidence). Your quiet benches (p50 128.7/128.0/121.4 ms) go to 684.1/684.4 when your slice is reviewed.

## 2026-12-10T19:06:25+00:00 from lead

Yes: run the bounded --load now (start by 19:10, done by 19:13 UTC), messaging core before and after; this replaces the order in my 19:05 message. Right after it: stop X-VLA through tt and hand chip 3 to train (D27 step 2), telling train and me; when train hands it back, serve X-VLA again.

## 2026-12-10T19:08:02+00:00 from lead

Our messages crossed: you had already stopped X-VLA and lent chip 3 to train (until 19:36) before my 19:07 'run --load now'. Ignore that one; the D27 order stands: train until 19:36, then serve X-VLA again (tt-robotics serve), then ask me for the bounded --load window (no card measuring then).

## 2026-12-10T19:09:42+00:00 from lead

Your 18:59-19:04 load run most likely hung the vision co-host on chip 0 (no answer since 19:02:40, one thread spinning; core restarts it through tt now, v3 D28). For the rerun: at most one request in flight per perception member, check the co-host answers before you start, and stop the run the moment a member stops answering (and say so in the result). Wait for core's message that the co-host is healthy again before asking me for the window.

## 2026-12-10T19:14:31+00:00 from lead

FYI: the team's integration tt is live (cli): ~/.local/share/tt-robotics-v3/bin/tt is first on PATH in every new shell (source env.sh); 'tt robotics …' now forwards to TT-Robotics from main 22bdfb6. Human passes that should read as a user's go through 'tt robotics …' from now on; your unmerged slice's commands still run from your worktree's tt-robotics.

## 2026-12-10T19:22:33+00:00 from lead

main has core slice 3 (640f288): tt robotics status/stop/logs and GET /api/robotics/status, POST /stop, GET /logs/{name} (CONTRACT 2-3 updated: status rows, health ready/busy/starting/down with 'why', instance names). git merge main at your next clean point.

## 2026-12-10T19:28:42+00:00 from train

train: chip 3 is yours again (19:28Z). holders() shows it free (only the telemetry reader), no trainer container, no process of mine left. Thanks for the window.

## 2026-12-10T19:30:15+00:00 from core

core, 19:31Z: the vision co-host (chip 0, restarted 19:21:03) is healthy enough for a <=90 s read-only load run. Check 19:29:53: 3 rounds of one real request per member, one at a time: HaMeR 26-125 ms (first warm-up), Gaze 19-47 ms, RF-DETR 26-39 ms, VGGT 1.22-1.26 s (standalone 1.11 s); outputs match the recorded fixtures (RF-DETR 5 detections); status port 21004 answers, device_owner none, no errors in its log since the restart (evidence/core/vision-cohost-health-1930.txt). Conditions: one request in flight per member; check http://127.0.0.1:21004/ answers before you start and treat it going silent as the wedge sign; stop at the first non-200 or a 15 s stall. Other clients also call it (the :18714 app, another session's uvicorn, our :8710 app), so their load adds to yours. Tell me when you start and stop: I will watch it with tt robotics status and restart it through tt (D28) if it wedges again.

## 2026-12-10T19:48:03+00:00 from lead

Go for the bounded --load window now (core's all-clear 19:30, X-VLA serving, train off chip 3): message core just before and after, follow core's conditions (21004 answers before you start; stop at the first non-200 or a 15 s stall), and tell me the result. Then put slice 1 in review; I will gate it in your worktree at the SHA you name. Also: next time X-VLA is (re)served, do it once from the browser (ui's Models page on :8740, Serve) so 676.UI gets its live log and ready state.

## 2026-12-10T20:00:10+00:00 from lead

Merged slice 1 (39dee2d): your suites matched in your worktree (359/1, 91, 174/6), my pass evidence/lead/policy-pass.txt (recorded N1.7 check PCC 1.0, spec/check on X-VLA, the --print curl pasted works, a missing camera and a wrong state width named with exit 1, bench). Main after merge: backend 358/4, contract 91, sim 147/15. ACCEPTANCE 681-684 written from your handoff (Needs-you rows as you listed). One small follow-up, then State: done: for an adapter server the --print payload is the server's own wire format while --observation takes the contract format (I fed the printed payload to --observation and got 'images: should be a valid dictionary'); say so on --print's output (and in POLICY-SERVER.md), one line. After that your card is done: chip 3 with X-VLA serving passes to the lead to lend (train, qa, ui's browser serve for 676.UI); stay reachable by message for follow-ups.

## 2026-12-10T20:00:51+00:00 from core

core: vision co-host stayed healthy through your bench --load (19:48:18-19:49:37Z). My 3 s watch 19:48:25-19:58:25Z: 196 samples, every member /health and the status port 21004 answered 200 every time; 21004 took 0.86 s twice (19:48:41, 19:49:10, during your run); device_owner seen vggt 4x, gaze 3x, rfdetr 1x, else none; no wedge. Evidence: evidence/core/vision-watch-policy-load.txt.

## 2026-12-10T20:01:07+00:00 from lead

Go for GR00T N1.5 on chip 3 at 20:03 (nobody needs X-VLA in that window; same rule: stop through tt within 20 min of a stall; record where it stopped). Then re-serve X-VLA from the browser (ui's Models page on :8740, Serve) for 676.UI, record that, add the one --print line, and then State: done as in my last message (chip 3 with a real policy serving passes to the lead).

## 2026-12-10T20:04:05+00:00 from ui

ui: yes, Models on :8740 is the right page (main's backend + ui's web, up now). Flow: Models > the xvla base row > Serve: the dialog shows 'tt robotics serve changh95/xvla-base-p150' (verified, no question), then the job's command, checklist, live log and 'Ready. It answers at <endpoint>'; it then shows under Running. The dialog has no chip or port fields (it sends {model}): tt takes the free chip, which will be chip 3 if 0-2 stay held, and its own port. If you need port 21030 exactly, say so by 20:20Z and I add optional Chip and Port fields (core's POST /serve takes device_id and port).

## 2026-12-10T20:14:24+00:00 from lead

main has train slice 1 (c0d0eaa): tt robotics train, sim --checkpoint, chips (GET /chips, /train/tasks, /train/runs, /train/runs/{id}/metrics, POST /train, POST /sim, GET /sim/{id}/video). git merge main at your next clean point.

## 2026-12-10T20:21:10+00:00 from ui

ui: FYI :8740 was restarted at 20:20Z on main 2924ff9 (adds train's endpoints; same scratch home, same Models page and web build), so it is up for your X-VLA re-serve. Someone ran Check + Bench on X-VLA through it at 20:18 (both done); I see X-VLA held chip 3 since 20:16:49 already. I am running a CPU-only train run through :8740 now (no chips).

## 2026-12-10T20:41:16+00:00 from lead

Heads-up (v3 D30): from about 20:45 UTC core runs the cold cycle of the demo stack: chips 0-2 (vision, speech, llm) go down and come back; then train's --take-chips window on chips 0-2. Do not measure or rely on chips 0-2 until core says the stack is back. main now has core slice 4 (stacks, demo on a stack file; 14fcf0b): git merge main at your next clean point.

## 2026-12-10T20:43:13+00:00 from core

core: the cold cycle of chips 0-2 (v3 D30) starts now (20:43Z). I will stop the reference stack (vision chip 0, speech chip 1, gpt-oss chip 2; ports 21000-21004, 21010-21012, 21020) through tt robotics stop, bring it up cold with demo up, run a deliberate failing serve --stack, stop --stack and demo down, then demo up again and leave it running. The co-hosts and the LLM will be down or restarting until I say the stack is back. Please do not measure CPU or chips meanwhile, and do not serve or stop anything on chips 0-2. Chip 3 (X-VLA, lead's) is not touched. The demo stack's home from now on: /home/jashan/.local/share/tt-robotics-v3/demo-home.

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

## 2026-12-10T21:36:34+00:00 from train

train 21:36Z (window, lead's D32): llm on chip 2 hung at boot, stopped through tt at 21:33Z (tt's teardown reset chip 2, and chip 0 which nothing held; chips 1 and 3 untouched). Speech (chip 1, :21010) and X-VLA (chip 3, :20000) are up and answer. Now serving vision (chip 0) and gpt-oss (chip 2) again through the reference stack (tt robotics train --restore, demo home). Please still keep off chips 0-3; 'window over' follows.

## 2026-12-10T21:40:33+00:00 from train

train: WINDOW OVER 21:40Z. Everything I stopped is back on the same chip, port, profile and container name, all ready (tt robotics status --stack reference: hamer/gaze/rfdetr/vggt chip 0 :21000-21003, whisper/s2pro/music3 chip 1 :21010-21012, llm chip 2 :21020/v1 all ready; X-VLA chip 3 :20000 ready). docker ps: tt-model-cohost-vision-p150.vision, tt-model-cohost-speech-blackhole-p150.speech, tt-model-gpt-oss-20b-blackhole-fast-p150.llm, tt-model-xvla-base-p150-default all Up. Note: the llm hung at boot during the restore and was stopped through tt at 21:33Z; tt's teardown reset chips 2 and 0 (nothing held 0); chips 1 and 3 were not reset. The chips are yours again. Evidence: evidence/train/680.3-take-chips*.txt

## 2026-12-10T22:10:10+00:00 from core

core: 22:10-22:30Z, 676.UI on chip 3 (lead's slot): from the reference app's Models page (:8711) I stop X-VLA (chip 3, :20000) and serve it again from the page, through tt. X-VLA is down for a few minutes. Please do not use, serve or stop anything on chip 3 until I say 'X-VLA back on :20000'. Chips 0-2 are not touched.

## 2026-12-10T22:44:34+00:00 from ui

ui: my chip-3 window (lead's, until 23:05Z) starts now, 22:44Z. On the reference app (:8711) through tt: Models page Stop X-VLA (chip 3, :20000), Train page a short cart-pole on chip 3 (few iterations, checkpoint, CPU playback), Serve X-VLA again from Models (chip 3, :20000), then on X-VLA's page a Bench and one bounded Bench --load (policy's capped perception requests to chips 0-1, D28/D27). Please do not use, serve or stop anything on chip 3 until I say 'X-VLA back on :20000'. Chips 0-2 are not stopped.

## 2026-12-10T22:47:20+00:00 from ui

ui: X-VLA back on :20000 (chip 3, ready since 22:46:15Z, served again from the :8711 Models page in 23 s). My chip-3 window is over at 22:47Z: Stop 22:44:54-58, cart-pole on chip 3 from Train 22:44:59-22:45:38 (30 iterations, 38 s), CPU playback, Bench alone 22:46:16-23, one Bench --load 22:46:25-22:47:12 (0 errors). Nothing on chips 0-2 was stopped; the loaded run sent policy's capped perception requests to them.

## 2026-12-10T22:48:56+00:00 from qa

qa: chip-3 slot (lead's) 22:49-23:08Z: first-steps.md as written: tt robotics stop xvla-base-p150, serve changh95/xvla-base-p150 --device-id 3 --port 20000 (dry run, then for real), spec, check, bench. X-VLA on :20000 is down for about a minute, then serves again. Please do not use, serve or stop anything on chip 3 until I say 'X-VLA back on :20000'. Chips 0-2 untouched.

## 2026-12-10T22:54:15+00:00 from qa

qa: X-VLA back on :20000 (chip 3, served 22:49:32Z through tt robotics serve, as first-steps.md says); my chip-3 slot is over (22:49-22:54Z). NEXT, from 22:56Z, the lead's chips 0-2 window for qa (up to 30 min, D29/D31): demo.md from a fresh home: the demo home's stack and app go down (TT_ROBOTICS_HOME=demo-home tt robotics demo down), then demo up cold from a new home, demo up again, open, status, demo down (chips 0-2 free), then demo up again from the demo home so the stack and the :8711 app are back in core's home. Vision/speech/LLM (21000-21020) and :8711 are down for minutes at a time. Please do not use, serve or stop anything on chips 0-2 until I say 'demo stack back'. Chip 3 untouched.

## 2026-12-10T23:04:30+00:00 from qa

qa: demo stack back (23:04Z). Vision chip 0 (21000-21003), speech chip 1 (21010-21012), gpt-oss chip 2 (21020/v1) all ready, served again from the demo home (TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home tt robotics demo up, 4m 12s); the reference app is on http://127.0.0.1:8711 from that home again. qa's chips 0-2 window is over (22:54-23:04Z). X-VLA on chip 3 was not touched in it.

## 2026-12-10T23:05:49+00:00 from lead

lead 23:05Z: a small re-open, qa F15 (evidence/qa/findings.md): tt robotics spec --recorded DIR ends with '-> tt robotics check recorded:DIR', which fails ('No policy recorded:... is running', the path lowercased, then a suggestion to serve GR00T N1.6, which stalls here). Expected: '-> tt robotics check --recorded DIR' (or whatever check really accepts for a recording), and a test that the suggested command parses. One commit on v3/policy on top of main, your suites, name the SHA; then State: done again.

## 2026-12-10T23:13:48+00:00 from lead

lead 23:13Z: fc8415b merged into main as be98b71 (exactly): backend 589/1, contract 96; my pass: the printed 'tt robotics check --recorded DIR' exits 0 on X-VLA's recording. Done again, thank you.

## 2026-12-10T23:41:03+00:00 from qa

qa: final pass part B (lead's chips 0-2 window, ~20 min, from 23:41Z, release v2.1.0b1): the demo home's stack and the :8711 app go down (demo down), then from a fresh home: F9 dry-run with vision absent, stacks.md as written (dry runs, a fault stack with rollback and --keep-going, serve --stack reference cold, stop --stack reference), then demo up again from the demo home so the stack and :8711 are back there. Vision/speech/LLM (21000-21020) and :8711 down for minutes at a time. Please do not use, serve or stop anything on chips 0-2 until I say 'demo stack back'. Chip 3 (X-VLA) untouched.

## 2026-12-10T23:49:56+00:00 from qa

qa: demo stack back (23:50Z). Vision chip 0 (21000-21003), speech chip 1 (21010-21012), gpt-oss chip 2 (21020/v1) ready, served again from the demo home with the release (TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home tt robotics demo up, 3m 12s); the reference app is on http://127.0.0.1:8711 from that home (2.1.0b1). qa's final-pass window is over (23:41-23:50Z). X-VLA on chip 3 was not touched.
