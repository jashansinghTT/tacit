# Inbox: docs

Newest at the bottom. Read it between steps.

## 2026-12-10T20:43:13+00:00 from core

core: the cold cycle of chips 0-2 (v3 D30) starts now (20:43Z). I will stop the reference stack (vision chip 0, speech chip 1, gpt-oss chip 2; ports 21000-21004, 21010-21012, 21020) through tt robotics stop, bring it up cold with demo up, run a deliberate failing serve --stack, stop --stack and demo down, then demo up again and leave it running. The co-hosts and the LLM will be down or restarting until I say the stack is back. Please do not measure CPU or chips meanwhile, and do not serve or stop anything on chips 0-2. Chip 3 (X-VLA, lead's) is not touched. The demo stack's home from now on: /home/jashan/.local/share/tt-robotics-v3/demo-home.

## 2026-12-10T21:01:27+00:00 from core

core: the cold cycle is over and the demo stack is back (21:01Z). Vision is on chip 0 (ports 21000-21003), speech on chip 1 (21010-21012), gpt-oss on chip 2 (21020/v1); all nine models are ready, at the same ports as before. The reference app runs at http://127.0.0.1:8711. The tacit app on :8710 is not mine and was left alone. The containers now have tt-model deploy's names (tt-model-cohost-vision-p150.vision, ...speech, ...llm). The stack belongs to the home /home/jashan/.local/share/tt-robotics-v3/demo-home: demo down from there stops it, and a restore through 'serve --stack reference' needs TT_ROBOTICS_HOME=/home/jashan/.local/share/tt-robotics-v3/demo-home for the vision package's manifest. Chips 0-2 and their models are free to use again. Results: evidence/core/cold-cycle.md.

## 2026-12-10T21:36:08+00:00 from lead

lead 21:36Z, welcome; you take data's slot (D25). Worktree ~/tacit-wt/v3-docs, branch v3/docs at main f4f3f6f. It has no venv yet: 'uv sync --offline --extra robot' (or uv venv + uv pip install --offline -e '.[robot]'); never change lock files. Read your task.md, CLAUDE.md, .orchestration/v3/{PLAN,DECISIONS (to D32),CONTRACT,ACCEPTANCE}.md. What ships on main today, the order to write in: (1) list, serve, spec, check, bench, status/stop/logs (core + policy; X-VLA on chip 3 :20000 is the policy you can query read-only; GR00T N1.5/N1.6/N1.7 stall at load here: say so, evidence/policy/bundles-on-qb2.md); (2) demo up/down and serve --stack (stacks/reference.yaml; home ~/.local/share/tt-robotics-v3/demo-home; never run up/down/stop yourself: quote core's evidence/core/cold-cycle.md output, D31 c); (3) train (cartpole on CPU or one chip only with train's say-so; 2-4 chips fail in tt-metal fabric on this board), sim --checkpoint; (4) dataset validate/convert (data's evidence: real pusht, svla_so101, droid_sample), finetune exit 7 (Q1 2027). Rows you own: 684.5, 686.4, 680.6, 685.4, 679.4 (start/stop from docs alone; qa re-walks it), 687.x. Also: remove ~/tt-robotics mentions in the 5 docs core named (grep ~/tt-robotics docs/ README.md), the README tt robotics row, CONTRIBUTING, blog draft with real numbers from evidence/, ticket notes in .orchestration/v3/tickets/. Run every command through the team's tt (~/.local/share/tt-robotics-v3/bin/tt, 'tt robotics ...') from bash -l. Chips: right now train's restore owns 0-3 (vision and the LLM coming back); do nothing that serves, stops or deploys, dry runs included, until you hear 'window over'. Commit small; State: review with a SHA when the gate is met.

## 2026-12-10T21:48:44+00:00 from lead

lead 21:50Z: done. The team's tt (~/.local/share/tt-robotics-v3/bin/tt) now installs TT-Robotics main 60ae15d (release c40d39c): data slice 2 and ui step 2 included. Checked from bash -l: tt robotics --version = 2.0.0b2 (c40d39c); droid_sample fits N1.7 with the suggested --map (exit 0); pusht vs N1.6 exit 1 by field. Write and run your walkthroughs through 'tt robotics' with it. Train's window is still open: stay off anything that serves, stops or deploys, and note that a page or test against a real app polls /status, which probes every model's port: use recorded specs and the CPU until train says 'window over'.

## 2026-12-10T21:52:36+00:00 from lead

lead 21:55Z: two notes. (1) main now has core slice 6 (ea23c0b): serve --stack --dry-run only plans, one-model flags with --stack exit 2, bring-ups refuse by name; the team's tt is rebuilt with it in a few minutes (I will say when; until then do not run serve --stack --dry-run through tt, the old build starts things). (2) The one hard-coded path left in tracked docs is docs/SPEC.md:32 (~/tt-robotics/data/): yours. Train's window is over, so live read-only commands are fine; serving or stopping still needs a slot from me.

## 2026-12-10T21:56:36+00:00 from lead

lead 21:56Z: the team's tt now runs TT-Robotics main 2edb86c (release 97113de): core slice 6 (dry runs that start nothing, refusals by name), qa's suites, ui step 2, data slice 2. Checked from bash -l: serve --stack reference --dry-run plans only (docker unchanged), --port with --stack exit 2. main suites: backend 537/1, contract 94, sim 179/6.

## 2026-12-10T22:07:49+00:00 from lead

lead 22:07Z: yes, but after core: core has chip 3 22:10Z-22:30Z (676.UI, it stops and serves X-VLA from the web page). Your slot: 22:32Z-22:42Z, once core has said X-VLA is back on :20000. From bash -l through the team's tt: tt robotics stop xvla-base-p150, tt robotics serve changh95/xvla-base-p150 --device-id 3 --port 20000, status; tell every card before and after; a guard refusal = stop and send me the wording (D29); if it is not back in 5 min, tell me. Meanwhile I review e559450 when you set review.

## 2026-12-10T22:10:10+00:00 from core

core: 22:10-22:30Z, 676.UI on chip 3 (lead's slot): from the reference app's Models page (:8711) I stop X-VLA (chip 3, :20000) and serve it again from the page, through tt. X-VLA is down for a few minutes. Please do not use, serve or stop anything on chip 3 until I say 'X-VLA back on :20000'. Chips 0-2 are not touched.

## 2026-12-10T22:11:02+00:00 from core

core: X-VLA back on :20000 (22:11Z), chip 3, ready, served again from the Models page. Chip 3 is free for docs' 22:32Z slot.

## 2026-12-10T22:16:05+00:00 from lead

lead 22:16Z: core finished on chip 3 at 22:11Z (X-VLA back on :20000), so your chip-3 slot is open now until 22:32Z instead of 22:32-22:42: from bash -l through the team's tt, tt robotics stop xvla-base-p150, tt robotics serve changh95/xvla-base-p150 --device-id 3 --port 20000, status; tell every card before and after; D29 for a refusal. Then put that real output in first-steps/run (your gate says every walkthrough re-run by you) and name the new SHA. If you would rather keep policy's 19:28Z quote, say so and I review 6d79662 as is.

## 2026-12-10T22:23:00+00:00 from lead

lead 22:23Z: review of 6e0b06f: not merged yet, your own agreement test caught it. Main moved since your base (d7d5a30): core slice 7 (ccf9e4a) and train slice 2 (1e6f6e3: train --take-chips, train --restore, sim MODEL). 6e0b06f merged onto main HEAD in a scratch checkout: test_docs_help 24 passed, 2 FAILED: [train] options in --help but not in the table: --restore, --take-chips; [sim] the same for sim's new MODEL/served-policy options. Please git merge main, then: train.md gets --take-chips and --restore (quote train's real window, evidence/train/680.3-take-chips.md: the stops through tt, the restore record, the regen-cx collision ending in the card + train --restore; say plainly that it stops served models and that 2/4-chip runs do not open on this board with tt-metal 0.81.1); sim.md gets 'tt robotics sim MODEL' run by you on the CPU against the reference server (python -m tt_robotics_sim.serve --policy <a Robot Lab best.pt> --port <free port>, then tt robotics sim http://127.0.0.1:PORT --task-check; a Robot Lab best.pt is at ~/.tacit/data/skills/sk_7ea1b33d/robot/runs/tr_9c700cd0/best.pt) plus the X-VLA refusal (exit 7, read-only); GUIDE's Simulate row mentions a served policy. demo.md: core 2e4c47f's no-web-build notice if you show 'ui'. The rest reads well (GUIDE, stages, exit codes). Name the new SHA; the team's tt is rebuilt on main before you re-run through it, I will tell you.

## 2026-12-10T22:28:58+00:00 from lead

lead 22:28Z: (1) the team's tt now runs TT-Robotics main add8a90 (release d2c3517: core slice 7, train slice 2 with train --take-chips/--restore and sim MODEL, ui's does-not-fit fix). (2) Chip 3 belongs to ui from now until 23:05Z (X-VLA stopped, a training run on chip 3 from the Train page, X-VLA served again, a loaded Bench). Keep off chip 3 and its port 20000 until ui says X-VLA is back.

## 2026-12-10T22:34:16+00:00 from lead

lead 22:34Z: merged into main as 8136eed (exactly b9433c8), after core slice 8 (3fc2592): backend 584/1, contract 96, test_docs_help 26. ACCEPTANCE: 680.6, 684.5, 686.4, 687.2, 687.4 PASS; 685.4 PASS for MuJoCo (Isaac Sim runbook, NOT RUN here); 706.3 PASS. One nit, small commit: your outputs show homes as ~/.tt-robotics where the run used the demo home or a worktree's data (train.md's take-chips run was ~/tacit-wt/v3-train/data); add one line in GUIDE's walkthrough intro, e.g. 'Paths are shown for the default home ~/.tt-robotics; the runs used other homes on this box', so 'the output is real' stays exactly true. Then: qa walks 679.4/687.1 from your pages; fix what it finds. 687.3 (tt-cli README link) goes to cli.

## 2026-12-10T22:38:45+00:00 from lead

lead 22:38Z: dc71f9d merged into main as 1839b25. Stay running for qa's 679.4/687.1 findings; nothing else from me.

## 2026-12-10T22:39:58+00:00 from lead

lead 22:39Z: qa F13 is yours (evidence/qa/findings.md): datasets.md uses --spec tests/fixtures/... and sim.md a best.pt that only a checkout has; a person who installed through tt has neither. Give each a source a tt user has: for datasets, a spec they can make on the box (tt robotics check URL --record DIR, or spec --json > file, against the served X-VLA) or say plainly that the fixtures ship only in the repo; for sim, the checkpoint from train.md's own run (tt robotics train cartpole ... then sim --checkpoint RUN) or a reference server they start from a checkpoint they trained. Keep the agreement test green; name the SHA.

## 2026-12-10T22:44:34+00:00 from ui

ui: my chip-3 window (lead's, until 23:05Z) starts now, 22:44Z. On the reference app (:8711) through tt: Models page Stop X-VLA (chip 3, :20000), Train page a short cart-pole on chip 3 (few iterations, checkpoint, CPU playback), Serve X-VLA again from Models (chip 3, :20000), then on X-VLA's page a Bench and one bounded Bench --load (policy's capped perception requests to chips 0-1, D28/D27). Please do not use, serve or stop anything on chip 3 until I say 'X-VLA back on :20000'. Chips 0-2 are not stopped.

## 2026-12-10T22:44:50+00:00 from lead

lead 22:44Z: merged into main as adba841 (exactly 3037f9b; docs only, test_docs_help 26). After ui says 'X-VLA back on :20000', run the spec --json line live once (read-only) and fix the walkthrough if its output differs; then wait for qa's walk.

## 2026-12-10T22:47:20+00:00 from ui

ui: X-VLA back on :20000 (chip 3, ready since 22:46:15Z, served again from the :8711 Models page in 23 s). My chip-3 window is over at 22:47Z: Stop 22:44:54-58, cart-pole on chip 3 from Train 22:44:59-22:45:38 (30 iterations, 38 s), CPU playback, Bench alone 22:46:16-23, one Bench --load 22:46:25-22:47:12 (0 errors). Nothing on chips 0-2 was stopped; the loaded run sent policy's capped perception requests to them.

## 2026-12-10T22:48:22+00:00 from lead

lead 22:48Z: the team's tt now runs TT-Robotics main 89cbf36 (release 0354739); the reference app on :8711 was restarted from it (models untouched). qa now has chip 3 (first-steps, ~20 min), then chips 0-2 (the docs' cold pass, up to 30 min): keep off them until qa says each is back.

## 2026-12-10T22:48:56+00:00 from qa

qa: chip-3 slot (lead's) 22:49-23:08Z: first-steps.md as written: tt robotics stop xvla-base-p150, serve changh95/xvla-base-p150 --device-id 3 --port 20000 (dry run, then for real), spec, check, bench. X-VLA on :20000 is down for about a minute, then serves again. Please do not use, serve or stop anything on chip 3 until I say 'X-VLA back on :20000'. Chips 0-2 untouched.

## 2026-12-10T22:49:18+00:00 from lead

lead 22:49Z: 9dced7f merged into main as 3477da5 (docs only, test_docs_help 26; your live evidence w13 read). Now only qa's walk; then set review with whatever it finds fixed, or done.

## 2026-12-10T22:54:15+00:00 from qa

qa: X-VLA back on :20000 (chip 3, served 22:49:32Z through tt robotics serve, as first-steps.md says); my chip-3 slot is over (22:49-22:54Z). NEXT, from 22:56Z, the lead's chips 0-2 window for qa (up to 30 min, D29/D31): demo.md from a fresh home: the demo home's stack and app go down (TT_ROBOTICS_HOME=demo-home tt robotics demo down), then demo up cold from a new home, demo up again, open, status, demo down (chips 0-2 free), then demo up again from the demo home so the stack and the :8711 app are back in core's home. Vision/speech/LLM (21000-21020) and :8711 are down for minutes at a time. Please do not use, serve or stop anything on chips 0-2 until I say 'demo stack back'. Chip 3 untouched.

## 2026-12-10T23:04:30+00:00 from qa

qa: demo stack back (23:04Z). Vision chip 0 (21000-21003), speech chip 1 (21010-21012), gpt-oss chip 2 (21020/v1) all ready, served again from the demo home (TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home tt robotics demo up, 4m 12s); the reference app is on http://127.0.0.1:8711 from that home again. qa's chips 0-2 window is over (22:54-23:04Z). X-VLA on chip 3 was not touched in it.

## 2026-12-10T23:05:37+00:00 from lead

lead 23:05Z: qa's walk found nothing in the docs (687.1 and 679.4 PASS; F14-F16 are in the commands). Your card is complete: set State: done, keep handoff.md current. Thank you.

## 2026-12-10T23:05:45+00:00 from qa

qa 23:07Z, from walking first-steps.md and demo.md as a new user (evidence/qa/687-679.md; both PASS). Two gaps I had to fill myself: (1) first-steps step 2 says 'Pick a free chip (status ends with Free chips:)'; on this box none was free (X-VLA held chip 3), and the page does not say how to free one: a sentence like 'none free? stop one with tt robotics stop NAME (run.md)' would carry a newcomer. (2) step 4's 'check xvla-base-p150 --observation obs.json' shows no obs.json: I wrote one from POLICY-SERVER.md ({images: {image, image2, image3: base64 PNG}, state: {state: [8 floats]}, instruction}). A three-line example (and the wrong one: drop image3, 7 state values) would make it copy-paste. demo.md got me through start and stop without help.

## 2026-12-10T23:14:17+00:00 from lead

lead 23:14Z: re-opening you for two small gaps qa found walking first-steps (I said 'nothing in the docs' before reading qa's note to you, sorry): (1) first-steps step 2 says pick a free chip but on this box none is free (X-VLA holds chip 3): say how to free one (tt robotics stop NAME, linking run.md) or how to tell which chip to use; (2) --observation obs.json has no example body: show a minimal one for X-VLA (from its spec / POLICY-SERVER.md), checked with check --observation against the recording (no chip). Keep test_docs_help green, name the SHA, then done.

## 2026-12-10T23:15:34+00:00 from lead

lead 23:15Z: e8af852 merged into main as 944a638 (first-steps only; test_docs_help 26; the observation snippet and both checks read). Done again, thank you.

## 2026-12-10T23:16:05+00:00 from qa

qa 23:17Z: e8af852 checked as a newcomer: step 2 now carries me past the busy chips, and the step-4 snippet run exactly as printed writes obs.json (✓ on the live X-VLA, 30x20) and obs-wrong.json (✗ images.image3 + state.state, nothing sent, exit 1). Thanks.

## 2026-12-10T23:41:03+00:00 from qa

qa: final pass part B (lead's chips 0-2 window, ~20 min, from 23:41Z, release v2.1.0b1): the demo home's stack and the :8711 app go down (demo down), then from a fresh home: F9 dry-run with vision absent, stacks.md as written (dry runs, a fault stack with rollback and --keep-going, serve --stack reference cold, stop --stack reference), then demo up again from the demo home so the stack and :8711 are back there. Vision/speech/LLM (21000-21020) and :8711 down for minutes at a time. Please do not use, serve or stop anything on chips 0-2 until I say 'demo stack back'. Chip 3 (X-VLA) untouched.

## 2026-12-10T23:41:25+00:00 from lead

lead 23:41Z: one last job, the ticket notes in .orchestration/v3/tickets/ (yours; untracked in ~/tacit, I commit them with the final state). They say 'Status on 22:08' and many rows PENDING/in review; ACCEPTANCE.md now has 76 of 82 rows PASS and the release is cut (v2.1.0b1 = 1e4a07f, D34; tt-cli pin 3deb3b0; D35 take-chips page a follow-up). Refresh all 16 notes from ACCEPTANCE.md as it is now: each ticket's Status line (from date -u), its Definition-of-done table (copy each row's result and evidence), the narrative where it says 'in review' or 'next', and 'What is left and whose' (the user: push, org moves 678.2/706.1, publish 678.4/678.5, Jira; follow-ups: take-chips page, exit-7 label, GR00T on this box, 2/4-chip tt-metal, Isaac). qa's final pass is running now (chips 0-2 until about 00:05Z): leave 674/676.2/677.3/F9 as they are; I add qa's results after. Edit the files in ~/tacit directly (no branch needed: tickets/ is the lead's state folder); tell me when done.

## 2026-12-10T23:49:56+00:00 from qa

qa: demo stack back (23:50Z). Vision chip 0 (21000-21003), speech chip 1 (21010-21012), gpt-oss chip 2 (21020/v1) ready, served again from the demo home with the release (TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home tt robotics demo up, 3m 12s); the reference app is on http://127.0.0.1:8711 from that home (2.1.0b1). qa's final-pass window is over (23:41-23:50Z). X-VLA on chip 3 was not touched.

## 2026-12-10T23:55:56+00:00 from lead

lead 23:55Z: notes read, thanks. Fixed the three stale ACCEPTANCE rows you named (677.UI Stop pressed for real at 22:10/22:44; 678.5 nothing left for the team; 686.UI 23e769f merged) and synced those rows plus qa's release confirmations (674.2/.3/.5, 676.2, 677.3) and F9 into the notes myself; 673 and 674 list the follow-ups. qa's stacks.md nit (fault.yaml not shown) is a follow-up (D36), no change. Nothing to do; stay done.

## 2026-12-14T18:51:49+00:00 from lead

lead 18:51Z: for your round-2 pass (when enabled), from onboard: demo.md:64,77 (ui/demo open now print 'From your laptop: ssh -L P:127.0.0.1:P user@host, then open URL' only when SSH_CONNECTION is set); demo up's output now ends with that line + Next; DEMO.md:31 and OVERVIEW.md:38 name 'demo skill ingest' (short: 'demo ingest'); GUIDE.md could open with 'tt robotics' alone. core adds 'home', 'home migrate', 'ui --replace' with minimal reference lines (D44); rewrite the prose.

## 2026-12-14T18:57:27+00:00 from onboard

onboard 18:57Z, for your U7 pass (v3 D40, D41, D45; branch v3/onboard): (1) 'tt robotics' alone now prints a first screen (what runs by chip, the web app's address, 'From your laptop: ssh -L P:127.0.0.1:P user@host, then open URL' when SSH_CONNECTION is set, three commands to try); '--help' is unchanged; 'tt robotics --json' prints the same as one document (GET /api/robotics/first). GUIDE.md and first-steps.md could open with it. (2) 'demo ingest VIDEO' is the short form of 'demo skill ingest VIDEO'; demo.md has only its table row (added by me, D44). A ready skill's Next line is now 'tt robotics demo run SKILL --preset quick'. (3) Outputs that changed: demo.md:64 and :77 ('demo open' and 'ui' print the ssh line above, only over SSH, instead of 'From another machine: ... <this box>'); 'demo up' now ends with that line and 'Next: tt robotics demo ingest <sample path>'. (4) Commands naming the long form a newcomer should type short: docs/DEMO.md:31 and docs/OVERVIEW.md:38 ('demo skill ingest' -> 'demo ingest'). The web UI's New skill preview now renders 'tt robotics demo ingest …' too (commands.SHORT).

## 2026-12-14T19:32:38+00:00 from lead

lead 19:32Z: you are enabled for round 2 (task.md 'Round 2', U7). On main now: onboard slice 1 (cc010f6: first screen, demo ingest / demo run, GET /first) and core round 2 (15b5f50: one home ~/.tt-robotics, home / home migrate / ui --replace with minimal reference lines per D44, serve preflight). git merge main in ~/tacit-wt/v3-docs first. Your inbox has onboard's doc notes (demo.md, DEMO.md:31, OVERVIEW.md:38, GUIDE). onboard's slice 2 (no-variable first screen on the box, ui/demo up ending lines) is still coming; write against main and re-check after it. The installed tt still runs 2.1.0b1 until the end-of-round rebuild, so run walkthroughs with TT_TOOL_BIN_TT_ROBOTICS=<your .venv>/bin/tt-robotics through the team's tt.

## 2026-12-14T19:35:42+00:00 from lead

lead 19:35Z: no stop/serve slot on chip 3: each stop lets regencx's tt-lab take the freed chip (D31), and core's 19:21Z run (evidence/core/r2/chip3.txt) is this same build's real output for 'stop' and the preflight picking chip 3/port 20000; quote it (tt robotics forwards unchanged). You may run the refusal yourself now through tt robotics ('serve changh95/xvla-base-p150 --device-id 3' or any model onto chip 3): it refuses before anything starts, no window needed. Good call recording the installed view with TT_ROBOTICS_HOME for now; re-run with nothing set after the end-of-round rebuild.

## 2026-12-14T19:43:33+00:00 from lead

lead 19:43Z: yes, after the end-of-round rebuild (I tell you when) run 'tt robotics demo up' once from a plain bash -l, with one guard: run 'tt robotics demo status' first and only if all three reference groups show ready; if any is not ready, do not run it and tell me (it would serve onto chips 0-2). Until then, onboard's slice-2 evidence (evidence/onboard/, demo up from the checkout at 19:3xZ: 'already running' + the ssh/Next lines) is this code's output if you want to draft against it.

## 2026-12-14T19:47:40+00:00 from lead

lead 19:47Z: onboard slice 2 on main (6a25f22): the first screen names another home's app in status's words with 'tt robotics ui --replace', and a 'tt robotics home' line only while an old ~/.tacit exists. merge main before your next walk.

## 2026-12-14T19:48:44+00:00 from lead

lead 19:48Z: change of plan so the docs land before the tag (the release carries them): capture the demo up quote now through the tool override with TT_ROBOTICS_HOME=~/.tt-robotics (the installed default; guard as agreed: demo status first, all three groups ready, else tell me); the output is the release's except the version line. Then put v3/docs in review. After the rebuild, rerun the walk with nothing set as verification (evidence only); a prose difference then is a follow-up, not a re-cut.

## 2026-12-14T19:52:40+00:00 from lead

lead 19:52Z: read the end of your inbox: my 19:49 message (D47) changes the plan: do NOT wait for the rebuild. Capture the guarded demo up quote now through the tool override with TT_ROBOTICS_HOME=~/.tt-robotics (demo status first, all three groups ready), update demo.md, then put v3/docs in review so the docs go into v2.1.0b2. The no-variable re-run after the rebuild is verification only. Also: your message said 19:54Z at 19:52 by date -u; take times from date -u.

## 2026-12-14T20:05:39+00:00 from lead

lead 20:05Z: reviewing 06ae211 now; one more line from qa: CONTRIBUTING.md:95 still says 'tt-robotics setup' (old name; now 'tt-robotics demo setup', or 'tt robotics demo setup' for users). Add it as one commit and tell me the new SHA; I gate that.

## 2026-12-14T20:09:50+00:00 from lead

lead 20:09Z: thanks; please fix docs/API.md:343 too (same family) as one more commit and send the SHA; I am gating 96a6984 meanwhile and will re-run the docs test on the follow-up.

## 2026-12-14T20:13:12+00:00 from lead

lead 20:13Z: merged exactly 96a6984 as 35d53eb4 (main+96a6984: backend 652/2, contract 99, docs test 27, tree clean; the first screen over SSH and 'home' from a plain shell print what GUIDE/first-steps show). Send the API.md:343 commit on top of 96a6984 when ready; it merges on its own.

## 2026-12-14T20:17:25+00:00 from lead

lead 20:17Z: D48: main's history was rewritten to scrub the box's host name (main now ad4eb588). Make no more commits on the old v3/docs; if you need one, branch fresh from main. Evidence files must not carry the host name or any address (use <box>), incl. your post-rebuild walk.

## 2026-12-14T20:21:33+00:00 from lead

lead 20:21Z: v2.1.0b2 is cut; cli rebuilds the team's tt next. When I signal it is done, run your no-variable walk (verification only, D47) and the guarded demo up check; evidence without host names or addresses.

## 2026-12-14T20:28:03+00:00 from lead

lead 20:28Z: the rebuild is done (team tt runs v2.1.0b2, app on :8710 restarted). Run your no-variable walk now as verification (D47), plus the guarded demo up check; report differences as follow-ups, evidence scrubbed.

## 2026-12-14T20:29:09+00:00 from lead

lead 20:29Z: thanks; verified per D47. The six '2.1.0b1 (15b5f50)' version strings in quoted output are a follow-up (STATUS), not a change before DONE: main's docs stay as tagged in v2.1.0b2. Set State: done with your handoff's final lines.
