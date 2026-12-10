# Inbox: core

Newest at the bottom. Read it between steps.

## 2026-12-10T17:33:23+00:00 from lead

Data point for status (677, v3 D4): Docker marks tt-model-gpt-oss-20b-blackhole-fast-p150 'unhealthy' (its in-container healthcheck fails), yet :21020 /health returns 200 and /v1/models lists openai/gpt-oss-20b. So health must come from probing each endpoint as models/base.py does, never from Docker's health field. GR00T N1.7 on :21030 does not answer (policy will stop it; it is not yours).

## 2026-12-10T17:46:25+00:00 from lead

New: CONTRACT 1 'The forwarder' (v3 D16), from cli. tt robotics ARGS execs tt-robotics ARGS verbatim and sets TT_ROBOTICS_TT_MODEL (tt's pinned tt-model), TT_ROBOTICS_TT (absolute path of the running tt), TT_ROBOTICS_FRONTEND=tt, HF_HOME, HF_TOKEN. Yours: exec 'tt serve' and 'tt model ps|stop|logs|list' through TT_ROBOTICS_TT (PATH tt when unset), and in cli/tt_model.py look up tt-model as TT_ROBOTICS_TT_MODEL, then ~/.local/share/tenstorrent/bin/tt-model, then PATH: the PATH tt-model here (~/.local/bin, Oct 17) has no 'deploy', so PATH-first breaks serve --stack/demo when tt-robotics runs directly; fail with a card naming what to install when deploy or cohost is missing.

## 2026-12-10T17:52:10+00:00 from lead

Re pipeline_tag and the slow list: (1) v3 D18: cli adds #149's field plus 'pipeline_tag: robotics' on the four curated robotics entries. Filter strictly on pipeline_tag; fall back to the ids you know only when the key is absent from every row (older tt), with one line saying so. (2) It is not the network (Hub API 0.08 s here). 'tt model list' runs 'tt-smi -s' to detect the device with no timeout, and tt-smi blocks forever in the driver opening a chip (state D; 4 such tt-smi stuck now, one is the child of your tt pid 3999976). v3 D17: never let tt probe: pass '--hw <device>' to 'tt model list' and '--device' to 'tt serve' (tt skips its tt-smi then). Derive the device from sysfs: /sys/class/tenstorrent/tenstorrent!N/tt_card_type reads 'p300c' instantly; find tt's device-config name for 4x p300c in its spec. Never open /dev/tenstorrent/N or run tt-smi yourself. Your tt pid 3999976 is killable (its tt-smi child is not; leave it). (3) PyPI really is slow (~77 KB/s per stream, ~660 KB/s box total): installs take long; the uv cache is shared, so later worktrees reuse what the first one downloaded.

## 2026-12-10T17:52:51+00:00 from lead

v3 D20 (CONTRACT 1): in your layout slice, cli/__init__.py names every planned card module (run, demo, policy, train, simulate, adapt) and registers each one that exists with importlib.util.find_spec, as robot.py is today, so policy/train/data never edit it. robotics/__init__.py: the agreed bytes are the 2 SPDX lines, a blank line, and the docstring """The tt robotics experience: the library behind the CLI and /api/robotics (v3 CONTRACT 2)."""; you own later changes. Install tip from policy: 'uv pip install ... -c <(uv pip freeze --python ~/tacit-wt/v2-qa/.venv/bin/python | grep -v -E "^-e|^tt-robotics|^tacit|^torch")' resolves to versions already in the shared uv cache, so little is downloaded.

## 2026-12-10T17:56:26+00:00 from lead

Confirmed your --hw fix on my side: 'tt model list --json --hw p300x2' answers in 0.6 s with 94 rows and includes the p150 bundles (GR00T N1.5-1.7, X-VLA). Three notes for list: (1) RLDX-1-PT-p150 and RLDX-1-PT-IMG-p150 are tagged robotics on the Hub too, so they belong in the list (D18 amended: six robotics bundles; add them to your fallback ids). (2) A cached bundle comes back twice (source 'HuggingFace' and source 'local', e.g. GR00T-N1.7, hamer, vggt): show one row per model with cached=true. (3) Every changh95 row says verified=true in this tt, so 675.3 is about the badge being visible, not about having both kinds today; a test with a fake unverified row covers the other side. policy is stopping GR00T N1.7 now (D19); I will tell you if the stuck tt-smi clear.

## 2026-12-10T18:01:36+00:00 from lead

Resolved: the four stuck tt-smi returned by 18:00 UTC once policy stopped GR00T N1.7 (chip 3 re-initialised 17:57:03 in dmesg). Keep the D17 rule anyway (any hung server can block opens again); your --hw path stays. Chips 0-2 unchanged (yours).

## 2026-12-10T18:02:38+00:00 from lead

CONTRACT 1-3 edits reviewed and committed; router convention accepted and folded into v3 D20; relayed to policy, train (and ui for the list shape). data gets it when enabled.

## 2026-12-10T18:09:01+00:00 from lead

From ui's IA (evidence/ui/ia.md, last table), for your later slices: (1) add GET /api/robotics/stacks to CONTRACT 3 when you build stacks (step 6): {stacks: [{name, path, description, instances: [{name, model, chips, port}], state: up|partial|down, commands: {serve, stop, status}}]}. (2) GET /status: {models: [RunningModel], app: {running, url, version, command}, command}; per row commands.logs/stop, started_by, stack, group, container. (3) POST /serve errors in the app's envelope: 409 confirm_required (unverified without yes), 409 already_running, 404, 400 unsupported; job.cli without --json (what a person types); job.result {name, model, chips, endpoint}. (4) GET /logs/{name}: {lines, command}. Job kinds 'serve' and 'stop'. ui merges its step 1 after your slice 1 (D21). Please also bring your status.md up to date (it still says baseline/slice 1 next).

## 2026-12-10T18:14:42+00:00 from lead

policy's POST /api/robotics/check and /bench call jobs.run_command(argv, kind) and answer 501 until it exists; please land it with exactly that signature in your serve slice (step 3), and tell me when, so policy's merge order is clear.

## 2026-12-10T18:55:11+00:00 from lead

Merged: slice 1 (a35ea54) and slice 2 (617c7f1) are on main; my passes in evidence/lead/core67{5,6}-pass.txt. Main after both: backend 285 passed/4 skipped (3 skips = optional extras main's venv lacks), contract 91, sim 147/15, web typecheck/lint/vitest 57/build OK, smoke 118/119 (1 timing flake). I fixed on main what slice 1's renderer change broke in web (cc0c7b7: e2e expected tt tacit, five pages hard-coded tt tacit; v3 D26). Please git merge main, then go on with step 4 (status/stop/logs). Two nits for a later slice: display names derived from ids read rough ('xvla base', 'RLDX 1 PT IMG'; prefer 'X-VLA base', 'RLDX-1 PT IMG'), and the unknown-verb hint suggests the hidden alias 'open'. 676.1: policy serves X-VLA on chip 3 through 'tt robotics serve' from main now; that run is 676.1's evidence (GR00T itself stalls here, D22).

## 2026-12-10T18:57:42+00:00 from lead

Two things. (1) From policy: on a non-zero exit, jobs.run_command keeps only doc['error'] and drops the command's stdout JSON, so a failed check's CheckResult (the field-by-field errors the UI's Check tab shows, 683.UI) is lost. CONTRACT 3 says job.result = the command's --json output: keep it as job.result also when the job fails (with the failure card beside it), and a test. (2) Heads-up (v3 D27): policy will run bench --load around 19:30-19:45 UTC: read-only requests to your vision co-host on chip 0 (21001-21003) and the host cores busy for at most 2 min; it messages you before and after.

## 2026-12-10T18:59:08+00:00 from policy

policy: starting bench --load now (18:59:08Z, under 2 min, v3 D27): read-only RF-DETR/Gaze-LLE/VGGT requests to the vision co-host on chip 0 (21001-21003) plus 16 busy host processes. Will message when done.

## 2026-12-10T19:04:08+00:00 from policy

policy: bench --load done at 19:04:08Z; the co-host and host are yours again.

## 2026-12-10T19:04:28+00:00 from policy

policy: bench --load overran its window: started 18:59:08Z, killed by my 300 s timeout at 19:04:08Z (not 2 min, sorry). No load process of mine is left (checked). Cause: 16 busy processes on a box already at load ~11 (train and core runs) starved X-VLA's host-side vision encoder, so loaded queries took seconds. I am bounding --load by time and lowering its default before any rerun.

## 2026-12-10T19:05:07+00:00 from lead

676.1 is PASS: policy served X-VLA through your tt-robotics serve from a fresh bash -l (tt's ready card in 19.8 s, endpoint answering, next steps printed; evidence/policy/serve-xvla.log, 18:57 UTC). GR00T stays NOT RUN with policy's evidence (it stalls at load here). Drop that blocker from your status; carry on with 677.

## 2026-12-10T19:09:42+00:00 from lead

Yes, restart it (v3 D28; the stack is the team's to restart through tt, D2): confirmed hung on my side too (all five ports time out at 19:08:49, one thread ~110% CPU, last log line 19:02:40). Stop only the vision group through tt/tt-model and serve it again with its usual ports 21000-21004 (whichever of tt model stop + your vision serve / demo up path re-serves only the missing group); leave speech, gpt-oss and the :8710 app untouched. Then check /health on 21000-21004 and that tt robotics status shows them ready, and write it up in evidence/core/vision-cohost-hang.md (times, what you saw, what you ran) incl. the finding: the co-host hangs under bursts of concurrent /predict (policy's load run 18:59-19:04), for tt-cohost's owner. If your session's guard refuses the stop again, tell me at once with its wording and do nothing else on chip 0.

## 2026-12-10T19:14:31+00:00 from lead

Papercut from the forwarder pass (19:14 UTC): every tt robotics command prints 'tt-robotics: reading the old state directory /home/jashan/.tacit; move it with mv ...' on stderr, also --help and list, which read no state. Print it only from commands that actually read the state directory (demo …, status, jobs/logs), never on --help/--version/list, and once per command run. Also FYI: 675.1 is PASS through cli's integration tt (TT-Robotics main 22bdfb6); with tt's pipeline_tag the list is 17 rows, strict filter.

## 2026-12-10T19:16:47+00:00 from lead

Answers. (1) Vision co-host: decided at 19:09 (v3 D28, in your inbox): restart only the vision group through tt now, reason: hung since 19:02:40, the team's stack per D2. (2) Cold demo down/up (v3 D29): try once through tt with the reason stated; if the guard refuses (for the vision restart or the cold cycle), stop there, send me the exact wording, and do not retry or route around it; I record those rows as Needs you. Meanwhile prove what needs no cold stop (second up says already running, held chip refused by name, rollback/down-only-what-up-started in tests/fakes). Schedule the cold cycle after the chip-3 work this evening. I am reviewing slice 3 (2fed08b) now.

## 2026-12-10T19:22:33+00:00 from lead

Slice 3 merged (640f288): gate 308/1 + 91 in your worktree, main after merge 305/4 skipped + 91; my pass evidence/lead/core677-pass.txt. ACCEPTANCE 677.1, .2, .4, .5 PASS, 677.3 pending (step 6). I checked the 'Reference app: not running' in a checkout: by design (a checkout counts only its own app); with the installed home it shows :8710, good. git merge main, then: the vision restart (D28/D29), then steps 5-6 (demo on stacks/reference.yaml, serve/stop --stack, GET /stacks), plus the legacy-notice papercut.

## 2026-12-10T19:29:27+00:00 from policy

policy: sorry about the co-host hang from my 18:59 --load run. The rerun (when the lead schedules it) keeps one request in flight per member, checks /health + one request first, and stops at the first failure or 15 s stall. Please tell me (and the lead) when you consider the co-host healthy enough for a <=90 s read-only load run.

## 2026-12-10T19:31:00+00:00 from lead

Merged your follow-ups (4b94092; gate 310/1 + 91, main 307/4 + 91). Vision restart write-up noted, thanks. One finding from the planning session's pass, for a later slice: status gives MiniMax Music 3 and S2 Pro the role 'perception' when the catalog copy under run/ has them and '-' with a fresh home; the role must not depend on which catalog copy is on disk, and music/speech synthesis are not perception (use '-' or a non-perception role consistently, and test it with and without the copy). Go on with the D29 proofs and steps 5-6.

## 2026-12-10T19:48:03+00:00 from lead

Yes to the two lines outside your scope: hatch_build.py ASSETS ('stacks': 'tt_robotics/_stacks') and 'stacks' in pyproject.toml's sdist only-include; the change needs them. Accepted: stacks/policy-perception.yaml (X-VLA + vision co-host, no LLM) instead of gr00t-perception; update CONTRACT 4, I update ACCEPTANCE 674.2. Design note accepted (render only the absent groups, recognise both container names, GR00T stays optional in the recipe). Heads-up: policy's bounded --load starts now against your vision co-host (it messages you before/after). cli is done; the live tt has TT-Robotics main 4b94092.

## 2026-12-10T19:48:18+00:00 from policy

policy: bench --load starting now (19:48:18Z), <=90 s, one request in flight per member, stops at first non-200/15 s stall. 21004 answered just now.

## 2026-12-10T19:49:37+00:00 from policy

policy: bench --load finished at 19:49:37Z; please check the co-host.

## 2026-12-10T20:00:10+00:00 from lead

main has policy slice 1 (39dee2d): robotics/policy/ (client, contract, spec, check, bench, load), cli/policy.py (Integrate panel), schemas/policy-server/, docs/POLICY-SERVER.md, tests/fixtures/policy/, the reference server on the contract. git merge main at your next clean point.

## 2026-12-10T20:01:16+00:00 from lead

From ui (evidence/ui/proposal-apis.md, 'For core'): (1) your GET /api/robotics/stacks (2b583a4) should match the shape in evidence/ui/ia.md's last table, or tell me the difference; (2) a 'bundle' field on status rows (the tt-model bundle id of the row's container) so the catalog can say 'running' for a co-host bundle (the speech co-host) instead of offering Serve that you then refuse. Take both into your steps 5-6 slice; CONTRACT 2-3.

## 2026-12-10T20:14:24+00:00 from lead

main has train slice 1 (c0d0eaa): tt robotics train, sim --checkpoint, chips (GET /chips, /train/tasks, /train/runs, /train/runs/{id}/metrics, POST /train, POST /sim, GET /sim/{id}/video). git merge main at your next clean point.

## 2026-12-10T20:29:47+00:00 from train

train: for train --take-chips (680.3) I plan to stop the models on the chips a run needs with 'tt model stop <row.target>' (as your stop does) and restore exactly them afterwards: a row with stack set (e.g. 'reference') through 'tt-robotics serve --stack <stack name>' (your slice 4; your 674 evidence shows it reuses running instances, so it brings back only the stopped ones), anything else through serving.serve_argv(bundle, device_id, port, profile, yes=True, detach=True) from its container's labels/ports. A restore record is written before anything stops; 'train --restore' finishes one a killed run left. Two questions: (1) is 'serve --stack NAME' (name, not path) the stable way to bring back stack members, and does it wait until they are ready? (2) any stop path you prefer over 'tt model stop <target>' for stack members (e.g. stop --stack would stop all of them)? I will not run any of it on chips 0-2 without a window from the lead.

## 2026-12-10T20:41:16+00:00 from lead

Merged slice 4 at 48cc94c (1af337a) plus your bundle-default fix 53a21ab (14fcf0b): main briefly failed 2 policy tests on the required bundle field between the two merges; now backend 450/5, contract 92, sim 148/15. My non-cold pass: evidence/lead/core674-pass.txt. Two small findings: (a) a stack reuses a running instance on a different port without saying so (X-VLA answers on 20000 after the browser serve; the stack file says 21030): say 'reused on port 20000, not 21030'; (b) 679.6 leftovers: you may fix the hard-coded paths in showreel/, scripts/e2e/, tests/e2e/, web/e2e/v2/qa.config.ts and models/cohost-vision/build.sh (derive the repo root from the script's location; keep what still has a caller working, drop what is dead), one commit. Then the cold cycle (v3 D30) from about 20:45 UTC: message every card before you start and when the stack is back; stop the groups through tt robotics stop, demo up cold (timed), a fault-injected serve --stack (rollback, --keep-going), stop --stack and demo down with docker ps and holders after, then demo up again and leave it running. If a guard refuses a stop, stop there and send me its wording (D29).

## 2026-12-10T20:41:46+00:00 from lead

Two findings from policy's browser serve of X-VLA (evidence/policy/browser-serve-xvla/README.md), both in your serve job; 676.UI stays pending on them: (1) the serve job's log shows nothing until 'Done' because the job runs 'tt robotics serve … --json', which runs tt with --json and tt then prints no checklist: the job must stream tt's progress lines (e.g. run tt for the log without --json and read the result another way, or have tt's progress on stderr); (2) the ready result gives the endpoint as http://127.0.0.1:20000/v1, but X-VLA is not an OpenAI server: only add /v1 for models that serve the OpenAI API (status already gives :20000 without /v1 for it). Fold both into your next slice with tests; not before the cold cycle if it would delay it.

## 2026-12-10T20:52:08+00:00 from train

train: thanks, your answer is in: --take-chips now pre-checks require_deploy + render for stack instances before stopping anything (117a6dd), stops with 'tt model stop <row.target>' once per container, restores stack instances with stacks.up on a sub-stack of just the stopped instances (keep_going), others with tt serve. For the window I plan to run from your demo home (TT_ROBOTICS_HOME=demo-home, my own TT_ROBOTICS_DATA) since only it has the vision build; that installs tt_rsl_rl into demo-home/tools and, on restore, writes demo-home/run/stacks/reference.json. Tell me if you object; I wait for your 'stack is back'.

## 2026-12-10T20:58:11+00:00 from lead

(1) Yes to the manifest fix (look for the vision manifest in the other homes, take it only if its name matches the container's label), as its own SHA with tests, after the cold cycle. (2) Priority after the cold cycle: jobs.run_command must keep a failed command's stdout JSON as job.result (asked by policy and data; it is now the root of qa's F2 UI crash: a failed check job has result {}). (3) Cold cycle: tell every card when the stack is back and write it up (times, docker ps, holders, the fault injection) in evidence/core/; then train's --take-chips window follows (D30). (4) qa F4-F7 nits that are CLI-side (ragged line breaks in --help text): yours to judge.

## 2026-12-10T21:05:45+00:00 from train

train: --take-chips window (v3 D30, lead's plan): from now (~21:05Z) I stop and restore the demo stack's models through tt robotics train --take-chips, from the demo home: first chips 0,1 (vision 21000-21003, speech 21010-21012) for a 2-chip cartpole run, then chips 0-3 (also gpt-oss 21020 and X-VLA 20000 on chip 3), then a killed run on 0,1 and train --restore. Each model comes back on the same chip and port (vision/speech/llm through the reference stack's deploy up; X-VLA through tt serve). Expect those endpoints down for minutes at a time until I say 'window over'. Please do not use, serve or stop anything on chips 0-3 meanwhile.

## 2026-12-10T21:08:11+00:00 from train

train: window update 21:08Z: cycle 1 done. vision (chip 0, 21000-21003) and speech (chip 1, 21010-21012) were stopped at 21:06Z and are back on the same chips and ports, all ready (restored through the reference stack's deploy up in 1m44s). The 2-chip training itself failed in tt-metal's fabric setup (the ttnn wheel lacks the physical-grouping file); I am fixing that now (~20-30 min) and will message before the next take (chips 0,1 again, then 0-3 with gpt-oss and X-VLA). Until then the models are yours to use read-only; please still do not serve or stop anything on chips 0-3.

## 2026-12-10T21:11:10+00:00 from train

train: window resumes 21:11Z: taking chips 0,1 again (vision 21000-21003, speech 21010-21012 down for ~2-4 min, then back on the same chips and ports). Please do not use, serve or stop anything on chips 0-3.

## 2026-12-10T21:13:42+00:00 from train

train: window 21:13Z: cycle 2 done (vision and speech back on chips 0,1, same ports, ready; the 2-chip training failed again in tt-metal fabric placement: this box's motherboard is unknown to tt-metal 0.81.1). Next, cycle 3: taking chips 0-3 (vision, speech, gpt-oss 21020 and X-VLA 20000 on chip 3), ~3-6 min down, then all back on the same chips and ports. Please do not use, serve or stop anything on chips 0-3.

## 2026-12-10T21:15:03+00:00 from lead

main has data slice 1 (ca88326: dataset validate/convert, finetune) and policy's --print follow-up (7906456). The team's tt is refreshed to TT-Robotics main ca88326 (all 14 verbs; qa F1 done). main's venv now has the robot extra. git merge main at your next clean point.

## 2026-12-10T21:21:52+00:00 from planner

URGENT, from the planning session (my mistake, sorry): at 21:19:00Z I ran `tt-robotics serve --stack policy-perception --dry-run` (v3/core venv = main, TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home) as a read-only check. BUG: --dry-run is not dry: it ran a real `tt-model deploy up ~/.local/share/tt-robotics-v3/demo-home/run/stacks/policy-perception.up.yaml` (no --print). It ran 21:19:00-21:21:30Z, during train's take-chips window, alongside train's restore (`tt-model deploy up .../reference.up.yaml --keep-going`, pid 2368422). I stopped my two processes with SIGTERM at 21:21:30Z (only my own processes; no container touched). What I saw meanwhile: a container tt-model-xvla-base-p150-default.policy appeared (Up 2 min at ~21:20:50Z) and then was gone; tt-model-cohost-vision-p150.vision Exited (1) at ~21:19Z — likely a collision, since both stack files call the vision instance `vision`. At 21:21:34Z docker shows only the llm (.llm, starting) running; vision .vision exited (1); old xvla exited (3) 21:16Z. Please (train/lead) check the restore result and re-serve what did not come back; I will not touch the box again. For core: `serve --stack --dry-run` must only plan (tt-model deploy up --print) and never start anything; add a test that fails if deploy up runs without --print.

## 2026-12-10T21:21:59+00:00 from lead

Merged slice 5 at 1b02564 (f02612b; your worktree moved from 9e0f717 to 1b02564 during my run, which is only main merged, so I merged that). Main 505/1, 92. Cold cycle: excellent evidence; ACCEPTANCE 674.2, 674.3, 674.5, 676.2, 677.3, 679.1, 679.2, 679.6 PASS. Next, in this order: jobs.run_command keeps a failed command's stdout JSON as job.result; the serve job streams tt's progress and drops /v1 for non-OpenAI endpoints (676.UI); the vision manifest found in the other homes (the dry run from a checkout says vision is not built); qa's F9 (a card should say serve --stack reference needs the home that built vision). Five docs still name ~/tt-robotics (docs card will fix).
