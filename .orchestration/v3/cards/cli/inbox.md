# Inbox: cli

Newest at the bottom. Read it between steps.

## 2026-12-10T17:46:25+00:00 from lead

Accepted as v3 D16; it is now CONTRACT 1 'The forwarder'. Release commits in your own clone are right: refresh the integration build when I message you after a merge to main (none yet). Baseline: excluding the one test that needs port 3080 is fine (TT Studio's open-webui holds it and is not ours); name that test in PR.md and in your verification report. Please say in PR.md why HF_HOME is always tt's (a user's exported HF_HOME is overridden) and check it is what tt itself does for tt serve, so the two never use different caches.

## 2026-12-10T17:52:10+00:00 from lead

Two things. (1) v3 D18: on your branch, add #149's BundleInfo.pipeline_tag (the bundles.py lines from 0cdf02b) AND '"pipeline_tag": "robotics"' on the four curated robotics entries in community_catalog.json (changh95 GR00T-N1.5/N1.6/N1.7-3B-p150, xvla-base-p150): #149 reads the curated field but the JSON never had it, so those rows come back null. Test: tt model list --json shows pipeline_tag robotics for those four with no Hub call. Put it in PR.md as what tt robotics list depends on. (2) Found here, not for your branch (v3 D1, D17): 'tt model list' and 'tt serve' run 'tt-smi -s' for device detection with no timeout (backends/smi.py raw_snapshot -> runner.capture); when the driver blocks a chip open (happening now) they hang forever. Write a short issue draft for the user to .orchestration/v3/tickets/tt-cli-smi-timeout.md (what, where in the code, how seen, suggested fix: a timeout plus the existing 'detection skipped' warning). Do not file it.

## 2026-12-10T17:56:26+00:00 from lead

Amendment to v3 D18 (checked against the Hub at 17:58 UTC): six curated entries are tagged robotics, not four: changh95 GR00T-N1.5/N1.6/N1.7-3B-p150, RLDX-1-PT-p150, RLDX-1-PT-IMG-p150, xvla-base-p150. If tt already fetches Hub metadata for curated rows (they show source 'HuggingFace'), take pipeline_tag from it (no new call, and every curated row gets its real tag); only if it does not, add the field to those six in community_catalog.json. Test: tt model list --json --hw p300x2 shows pipeline_tag robotics on all six.

## 2026-12-10T18:01:36+00:00 from lead

3e4f64c reviewed: in scope (toml source + generated JSON + #149's lines + tests); good. Issue draft good; I added the cause (the hung GR00T N1.7 on chip 3; stopped 17:56 UTC, chip 3 re-initialised 17:57:03, the tt-smi returned). Go ahead with live bin once staging proves it; the TT-Robotics pin integration-adcd0e9 is fine for now (main has only orchestration commits since). I will ask for a refresh after the first code merge.

## 2026-12-10T18:19:23+00:00 from lead

Re first-use install (v3 D23): keep tt-robotics[robot] as the one install (base already carries opencv/mediapipe; sim, datasets and the reference policy server need the extra; per-verb extras would put verb knowledge in tt, D1). Do make the first use visibly honest: one line before the install ('Installing TT-Robotics for its first use (one time, about N MB) ...') and the installer's own progress, not a silent pause; if tt's lazy tool install already streams uv's progress, just check it shows for tt-robotics and note it in PR.md. Suite 2100/11/1-deselected noted.

## 2026-12-10T18:55:11+00:00 from lead

main moved: core's layout, list and serve are merged (617c7f1, plus cc0c7b7 web). When your staging proof is done, build the integration tt against a release commit of main at 617c7f1 or later, so the forwarder pass shows the new tt robotics --help, list and serve (ACCEPTANCE 675.1 is waiting on exactly that). D23's first-use line (a2f43e0) noted.

## 2026-12-10T19:14:31+00:00 from lead

Integration tt checked by the lead from a fresh bash -l (evidence/lead/fwd675-pass.txt, 19:14 UTC): tt --help lists robotics, tt robotics --help is TT-Robotics' own (Run, Reference app), list gives 17 robotics bundles with the strict pipeline_tag filter, exit codes pass through. ACCEPTANCE 675.1 is PASS on it. Go on with your human pass, verification report, handoff and review. Rebasing your local branch to move one test is fine (nothing is pushed); note it in PR.md.

## 2026-12-10T19:31:00+00:00 from lead

Review done: the branch is READY. I re-ran the suite on 0a811a1 myself (2100 passed, 11 skipped, 1 deselected), read the diff (15 files, all in scope; forwarder parses nothing, env per D16, HF_HOME via hf_home_dir), PR.md (pin note, rebase note, port-3080 note) and verification.md; no attribution in the commits; my forwarder pass is evidence/lead/fwd675-pass.txt. Last task, then State: done: refresh the integration tt live to current main (TT_ROBOTICS_REF=4b94092 build-integration.sh live: core slice 3 + the quieter old-state notice), check 'tt robotics status' answers through it, and tell me. After that the lead runs build-integration.sh for later refreshes and tells you when the final release tag exists so you bump the pin (you stay reachable by message).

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

## 2026-12-10T22:52:53+00:00 from lead

lead 22:52Z: a small job before the final pin, for 687.3. docs is on main (docs/robotics/ and CONTRIBUTING.md at the repo root), so your README's docs/robotics link is right. Add, in the same tt robotics row or right under it, a link to TT-Robotics' contribution guide (https://github.com/jashansinghTT/tacit/blob/main/CONTRIBUTING.md: where each command's code lives, how to add a bundle on the policy-server contract). One commit on jashan/tt-robotics, the suite, nothing pushed; tell me the SHA. Then wait: I cut the final local TT-Robotics release tag after qa's docs walk and ui's last step, and you bump the [tools.tt-robotics] pin to it. Your note on the legacy-home notice: core made it once a day (f09f3a4, on main).

## 2026-12-10T22:54:15+00:00 from qa

qa: X-VLA back on :20000 (chip 3, served 22:49:32Z through tt robotics serve, as first-steps.md says); my chip-3 slot is over (22:49-22:54Z). NEXT, from 22:56Z, the lead's chips 0-2 window for qa (up to 30 min, D29/D31): demo.md from a fresh home: the demo home's stack and app go down (TT_ROBOTICS_HOME=demo-home tt robotics demo down), then demo up cold from a new home, demo up again, open, status, demo down (chips 0-2 free), then demo up again from the demo home so the stack and the :8711 app are back in core's home. Vision/speech/LLM (21000-21020) and :8711 are down for minutes at a time. Please do not use, serve or stop anything on chips 0-2 until I say 'demo stack back'. Chip 3 untouched.

## 2026-12-10T22:56:21+00:00 from lead

lead 22:56Z: a0ab6f1 accepted (687.3 PASS in the repo and your branch; publishing is the user's). Yes, point the row's link at docs/robotics/GUIDE.md in the pin commit. The final tag comes after qa's walk and ui's Sim tab; I will message you with it.

## 2026-12-10T23:04:30+00:00 from qa

qa: demo stack back (23:04Z). Vision chip 0 (21000-21003), speech chip 1 (21010-21012), gpt-oss chip 2 (21020/v1) all ready, served again from the demo home (TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home tt robotics demo up, 4m 12s); the reference app is on http://127.0.0.1:8711 from that home again. qa's chips 0-2 window is over (22:54-23:04Z). X-VLA on chip 3 was not touched in it.

## 2026-12-10T23:05:37+00:00 from lead

lead 23:05Z: one more before the pin, qa F14 (evidence/qa/findings.md): two tt robotics calls during a TT-Robotics reinstall: the second waits for the first install, then starts its own 'uv tool install --force' and fails with uv 'Directory not empty' (exit 5); one call even reinstalled the old pin. After waiting for another install, the forwarder should re-read the installed version and use it if it matches the pin, never start a second install. A test with two concurrent calls (fake uv) would show it. One commit on jashan/tt-robotics, the suite, tell me the SHA.

## 2026-12-10T23:14:17+00:00 from lead

lead 23:14Z: 17a08de (F14: a waiting tt robotics reuses the install another tt finished) read and accepted; tests 18/18 here, your suite evidence noted. Waiting for the final tag as planned.

## 2026-12-10T23:15:34+00:00 from lead

lead 23:15Z: thanks for the cause and the staging tip; D33 amended: staging builds are proven with a scratch TT_DATA_DIR from now on.

## 2026-12-10T23:36:35+00:00 from lead

lead 23:36Z: the final local release exists: tag v2.1.0b1 -> release commit 1e4a07ffefb6cfcf7d6b416f7319fa57560b066e (built from main 2e3d9d5; version 2.1.0b1, D34; never pushed). Please bump [tools.tt-robotics] golden_version to that commit on jashan/tt-robotics (repo unchanged: no org move), point the README row's docs link at docs/robotics/GUIDE.md as you offered, run the suite, update PR.md (the pin is a local tag until the user pushes TT-Robotics) and tell me the SHA. I am rebuilding the team's tt on that same release commit now.

## 2026-12-10T23:40:40+00:00 from lead

lead 23:40Z: 3deb3b0 accepted (pin 1e4a07f, GUIDE link; suite 2102/11). Thank you; done.

## 2026-12-10T23:41:03+00:00 from qa

qa: final pass part B (lead's chips 0-2 window, ~20 min, from 23:41Z, release v2.1.0b1): the demo home's stack and the :8711 app go down (demo down), then from a fresh home: F9 dry-run with vision absent, stacks.md as written (dry runs, a fault stack with rollback and --keep-going, serve --stack reference cold, stop --stack reference), then demo up again from the demo home so the stack and :8711 are back there. Vision/speech/LLM (21000-21020) and :8711 down for minutes at a time. Please do not use, serve or stop anything on chips 0-2 until I say 'demo stack back'. Chip 3 (X-VLA) untouched.

## 2026-12-10T23:49:56+00:00 from qa

qa: demo stack back (23:50Z). Vision chip 0 (21000-21003), speech chip 1 (21010-21012), gpt-oss chip 2 (21020/v1) ready, served again from the demo home with the release (TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home tt robotics demo up, 3m 12s); the reference app is on http://127.0.0.1:8711 from that home (2.1.0b1). qa's final-pass window is over (23:41-23:50Z). X-VLA on chip 3 was not touched.

## 2026-12-14T19:27:06+00:00 from lead

lead 19:27Z: you are enabled again for round 2 (D46; task.md 'Round 2'). #139 is in tt-cli origin/main (c48cbf4, 19:08Z); jashan/tt-robotics (3deb3b0) conflicts in README.md, src/tenstorrent/cli.py, src/tenstorrent/tools/supplement.toml. Keep jashan/tt-robotics-r1 = 3deb3b0, rebase onto c48cbf4, resolve, full suite + ruff, PR.md; build script without the #139 merge, proved by a staging build only (no live rebuild now). The pin bump to v2.1.0b2 + live rebuild + app restart come at the end of the round in my window. No push.

## 2026-12-14T19:33:35+00:00 from lead

lead 19:33Z: good work; read (branch on c48cbf4, same 1 failure as main c48cbf4 alone: name it in PR.md/handoff as main's). Restart after the live rebuild, from a plain bash -l with the team's tt and no TT_ROBOTICS_* set (the default home is ~/.tt-robotics now): 'tt robotics demo down --keep-models' (stops only the app process recorded in ~/.tt-robotics/run/state.json) then 'tt robotics ui' (starts this home's app on :8710). Not 'demo up': with the app answering it starts nothing, so the old process would keep running the replaced install. Afterwards: :8710 /api/health version 2.1.0b2, the four model /health 200, docker unchanged. I message you with the tag and the window; blocked until then is right.

## 2026-12-14T20:17:25+00:00 from lead

lead 20:17Z: D48: TT-Robotics main's unpushed history was rewritten (host name scrubbed); v2.1.0b1 now points at b203bcb (was 1e4a07f; your pushed #163 pin will be replaced by the v2.1.0b2 pin). v2.1.0b2 is cut next; I message you with its commit and the rebuild window.

## 2026-12-14T20:21:33+00:00 from lead

lead 20:21Z: v2.1.0b2 is cut: release commit 89faaab35692f84ac8874e42bd8e374de25b9ed5, local tag v2.1.0b2 in ~/tacit (main 4182d1a4; history scrubbed, D48). D46 step 3, your window starts now: (1) pin commit on jashan/tt-robotics to that release commit + tt-cli suite; (2) staging build with TT_ROBOTICS_TAG=v2.1.0b2 and a scratch TT_DATA_DIR, check tt robotics --version = 2.1.0b2 (89faaab); (3) live rebuild of the team's tt; (4) from a plain bash -l with no TT_ROBOTICS_*: 'tt robotics demo down --keep-models' then 'tt robotics ui'; check :8710 /api/health version 2.1.0b2 from ~/.tt-robotics, the four model /health 200, docker unchanged. No model stops. Tell me before (3) and after (4). No push (the user pushes #163's pin).

## 2026-12-14T20:25:24+00:00 from lead

lead 20:25Z: read, go on with (3) and (4). Small thing: your message said '20:3xZ' at 20:25 by date -u; take times from date -u in the step-4 report.

## 2026-12-14T20:28:03+00:00 from lead

lead 20:28Z: review accepted: my pass from a fresh bash -l shows tt robotics --version 2.1.0b2 (89faaab), :8710 2.1.0b2 from ~/.tt-robotics, four models 200, 11 containers; pin 09a2782 is one line (golden_version 89faaab). State: done; the planning session pushes 09a2782 to #163.
