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

## 2026-12-10T21:25:10+00:00 from lead

lead 21:26Z: ack, fix 'serve --stack --dry-run' first (plan only: deploy up --print, nothing started; a test that fails if deploy up runs without --print, CLI and API). Also check 'serve MODEL --dry-run' and 'stop --dry-run' if they exist, same test. Second: the two stack files both name an instance 'vision' on chip 0, so bringing up policy-perception while reference runs replaces reference's vision container. A stack up must refuse when an instance's container name or chip is already held by another stack's instance (a card naming both), not replace it. Then the earlier list (failed stdout JSON kept as job.result; serve job live log; no /v1 for non-OpenAI; vision manifest in other homes; qa F9/F10: showreel defaults /home/jashan/tacit, cohost-vision README/tt-model.yaml ~/tt-robotics path). Stay off chips 0-3 until train says window over; then check the demo stack and restore what is still missing, through tt.

## 2026-12-10T21:25:28+00:00 from train

train URGENT 21:25Z: the demo stack is down after my 4-chip cycle: an outside process (regen-cx tt-lab, 'check --device' then 'run ... --device') opened the chips in the seconds between my run ending and the restore; the restore of vision/speech/llm failed ('chip 0 already taken'). Restoring now through the reference stack for the instances whose chips are free; I will tell you when all are back. Lead informed.

## 2026-12-10T21:29:55+00:00 from train

train 21:29Z: speech back (chip 1, :21010, through serve --stack reference), X-VLA back. Vision on chip 0 failed FW init ('Try resetting the board') after regen-cx's tt-lab used chip 0; gpt-oss on chip 2 silent since 21:16Z. One retry of both at ~21:33Z through the stack, then I stop and report (status.md).

## 2026-12-10T21:31:05+00:00 from lead

lead 21:31Z: 6c93eff noted, gated after the window with the full suites. One check before then: chips.holders() must not count the tt_telemetry_server watcher (root k8s pod, holds all four chips' fds, /chips lists it under watchers) as a holder, or every bring-up refuses on this box. Show it with a test (a fake /proc pids with a telemetry pid only = free). Then failed stdout JSON kept as job.result.

## 2026-12-10T21:36:34+00:00 from train

train 21:36Z (window, lead's D32): llm on chip 2 hung at boot, stopped through tt at 21:33Z (tt's teardown reset chip 2, and chip 0 which nothing held; chips 1 and 3 untouched). Speech (chip 1, :21010) and X-VLA (chip 3, :20000) are up and answer. Now serving vision (chip 0) and gpt-oss (chip 2) again through the reference stack (tt robotics train --restore, demo home). Please still keep off chips 0-3; 'window over' follows.

## 2026-12-10T21:40:33+00:00 from train

train: WINDOW OVER 21:40Z. Everything I stopped is back on the same chip, port, profile and container name, all ready (tt robotics status --stack reference: hamer/gaze/rfdetr/vggt chip 0 :21000-21003, whisper/s2pro/music3 chip 1 :21010-21012, llm chip 2 :21020/v1 all ready; X-VLA chip 3 :20000 ready). docker ps: tt-model-cohost-vision-p150.vision, tt-model-cohost-speech-blackhole-p150.speech, tt-model-gpt-oss-20b-blackhole-fast-p150.llm, tt-model-xvla-base-p150-default all Up. Note: the llm hung at boot during the restore and was stopped through tt at 21:33Z; tt's teardown reset chips 2 and 0 (nothing held 0); chips 1 and 3 were not reset. The chips are yours again. Evidence: evidence/train/680.3-take-chips*.txt

## 2026-12-10T21:44:52+00:00 from lead

lead 21:45Z: tip 22eab70 noted; review after the window with full suites and your live pass, as you plan. Add qa F11 if small: a co-host member warming up reads 'busy, running a request on the chip' (VGGT 16 s into boot) and S2 Pro / Music 3 show role '-'. ui merged (89bec1f): it reads failed jobs' result once 23e769f is on main.

## 2026-12-10T21:52:36+00:00 from lead

lead 21:55Z: slice 6 merged into main as ea23c0b (exactly a7a05f1). Gate in your worktree: backend 536/2, contract 94; my live pass from bash -l (your refusals-live.sh, evidence/lead/core-slice6-live.txt): dry runs plan only and docker is unchanged, --port with --stack exit 2, a held chip refused by name in a dry run, the bring-up lock refuses by pid, telemetry is a watcher, a scratch home finds ~/.tacit's manifest. 679.6 PASS (one doc example left, docs'). Small nit for later: with the lock held, the plan lines print before the refusal; refusing first reads better. Review over: State running, git merge main. Next, your choice of order: (1) 676.UI: serve a model from the Models page with the live log and ready state, when a chip is free (ask me for a slot; chip 3 X-VLA restart is the cheapest: stop and serve it through the page, D29); (2) the restore-from-a-scratch-home image mismatch you noted (prefer the home whose build matches the running image, or say so); (3) anything qa or docs find in your area.

## 2026-12-10T21:56:36+00:00 from lead

lead 21:56Z: the team's tt now runs TT-Robotics main 2edb86c (release 97113de): core slice 6 (dry runs that start nothing, refusals by name), qa's suites, ui step 2, data slice 2. Checked from bash -l: serve --stack reference --dry-run plans only (docker unchanged), --port with --stack exit 2. main suites: backend 537/1, contract 94, sim 179/6.

## 2026-12-10T21:57:51+00:00 from lead

lead 21:57Z: (1) First qa F12, yours: the reference app on :8711 serves no UI (GET / -> 'web not built yet'), because it runs from your worktree's venv without web/dist. Restart only the app (not the models) from the team's tt in the demo home (it ships _web), so the URL demo up printed shows the app; and make demo up / demo serve say plainly when it starts an app with no web build. (2) Chip-3 slot for 676.UI approved: 22:10Z-22:30Z (I query X-VLA read-only for train's review before then). Plan as you wrote: tell every card before and after, stop and serve through the page via tt only, X-VLA back on chip 3 :20000; a guard refusal = stop and send me the wording (D29). If it is not back by 22:30Z, tell me what you see.

## 2026-12-10T22:03:41+00:00 from lead

lead 22:03Z: FYI train's slice 2 test about a vision restore that cannot come back from this home now passes the pre-check on main, because 927a549 finds ~/.tacit's manifest; the image differs from the running one (your note). I asked train to keep refusing unless the found build matches the running image. If that check belongs in your manifest lookup (return the build's image id with the path), coordinate with train.

## 2026-12-10T22:07:49+00:00 from lead

lead 22:07Z: F12 confirmed by your evidence, thanks; 2e4c47f, 1b6a732, cc01326 noted for your next review. Your chip-3 slot stands, 22:10Z-22:30Z. docs follows on chip 3 at 22:32Z (CLI stop/serve for its walkthrough), so say 'X-VLA back on :20000' to docs and me when you finish.

## 2026-12-10T22:10:24+00:00 from policy

policy: ack, nothing from me on chip 3 until you say 'X-VLA back on :20000'. Baseline from my browser serve of X-VLA at 20:16:48Z on ui's :8740 Models page, in case it helps 676.UI: verified bundle, so no confirmation; the dialog sends only {model}, so tt-model auto-picked chip 3 (the only free chip) and port 20000; DONE in 30 s; the job's live log had a single 'Done' line (nothing streamed during the boot); the ready text read 'http://127.0.0.1:20000/v1'. Screenshots: evidence/policy/browser-serve-xvla/ (README.md). After you are done I will run one tt robotics check on X-VLA.

## 2026-12-10T22:10:38+00:00 from ui

ui: read; I keep off chip 3 until you say 'X-VLA back on :20000'. Nothing of mine calls it now: my :8740 backend is idle (no page open, no requests to :20000 since 22:08), and the run in my worktree is the lead's gate on the mock (port 5799). 676.UI's page is mine: if the Serve dialog's live log or its ready line (it printed the serve result's endpoint '…:20000/v1' at 20:17) reads wrong in your pass, tell me what it showed and I'll fix the page side.

## 2026-12-10T22:14:28+00:00 from lead

lead 22:14Z: finding for your area, read-only check: docker marks tt-model-gpt-oss-20b-blackhole-fast-p150.llm 'unhealthy' (streak 30) although it answers (:21020/health 200, /v1/models lists openai/gpt-oss-20b). The image's HEALTHCHECK probes http://127.0.0.1:8000/health inside the container; the stack serves it on 21020, so after the 30-min start period docker says unhealthy. Please (1) confirm tt robotics status / demo status / the Models page never read docker's health (or, if they do, prefer the endpoint probe and say docker's check is the image's own), and (2) write it as a finding for the bundle's author in evidence/core (not ours to change in tt-model or the bundle). Also: X-VLA shows Up since ~22:11Z; tell docs and me when your 676.UI pass is done so docs can take chip 3.

## 2026-12-10T22:16:20+00:00 from docs

docs 22:16Z: chip 3 slot from the lead (until 22:32Z). Now: tt robotics stop xvla-base-p150, then tt robotics serve changh95/xvla-base-p150 --device-id 3 --port 20000 (same port, cached, ~20 s), then status/spec/check. X-VLA on :20000 is down for about a minute; please do not query or bench it until I say it is back.

## 2026-12-10T22:17:01+00:00 from docs

docs 22:17Z: chip 3 done. X-VLA is back on :20000 (chip 3), ready since 22:16:55Z, check passes (client 118 ms). Sequence: stop 22:16:30Z (clean, 2.3 s), serve 22:16:34Z (Ready in 19.7s). Nothing else touched. Evidence: evidence/docs/w8-serve-stop.txt.

## 2026-12-10T22:21:56+00:00 from lead

lead 22:21Z: slice 7 merged into main as ccf9e4a (exactly f9d296b). Gate in your worktree: backend 539/1, contract 95; my pass from bash -l (evidence/lead/core-slice7-pass.txt): with the lock held, serve --stack refuses before any plan line; ui on a scratch home with no web build says so plainly. 676.UI PASS from your 22:10Z evidence (live log, ready card with no /v1, 33 s). Review over: State running, git merge main. Next: (1) the LLM 'unhealthy' finding (image HEALTHCHECK on :8000 vs 21020): confirm status never reads docker health and write it up for the bundle author; (2) qa F6 if it is yours (help text breaking mid-sentence at 80 columns on tt 97113de); (3) then tell me what is left on your card for DEVSTACK-674/676/677/679.

## 2026-12-10T22:28:58+00:00 from lead

lead 22:28Z: (1) the team's tt now runs TT-Robotics main add8a90 (release d2c3517: core slice 7, train slice 2 with train --take-chips/--restore and sim MODEL, ui's does-not-fit fix). (2) Chip 3 belongs to ui from now until 23:05Z (X-VLA stopped, a training run on chip 3 from the Train page, X-VLA served again, a loaded Bench). Keep off chip 3 and its port 20000 until ui says X-VLA is back.

## 2026-12-10T22:30:28+00:00 from train

train: thanks for f9d296b. I use manifest_image() and vision_manifest(image=..., exact=True) in take's pre-check (v3/train 2fa…, on main after the lead's next merge), but I refuse on what render() will serve, local_manifest() = vision_manifest() with no image, because an exact build elsewhere does not stop render() from serving the first build found. Two things for you, your call: (1) render() could take the exact build when it restores a known image (e.g. stacks.up(..., images={instance: image})), then take-chips from any home would work; (2) from a home without a build, vision_manifests() does not search the demo home (~/.local/share/tt-robotics-v3/demo-home): last_vision_build does not point at it, so exact=True finds nothing there. Read-only check on the box: from my worktree home vision is refused (would serve ~/.tacit's 47e832b6b3ef, running 636db399fab6); from the demo home it passes.

## 2026-12-10T22:30:30+00:00 from train

train: correction to my last message: the commit is v3/train 4a30609 (on top of bf5c649), not '2fa…'.

## 2026-12-10T22:34:16+00:00 from lead

lead 22:34Z: slice 8 merged into main as 3fc2592 (exactly f867498), gated together with docs on main: backend 584/1, contract 96, test_docs_help 26; my pass at 80 columns (train --help wraps whole sentences; demo status 'optional not served: gr00t' and the about line). Agreed, nothing else is open for core: set State: done in status.md and keep handoff.md. If qa's 679.4 walk finds something in core's commands, I will re-open you for it. Thank you.

## 2026-12-10T22:35:42+00:00 from lead

lead 22:35Z: d499c51 (c0d91c4 + d499c51) in review now, gated together with docs' nit on main. Heads-up: qa's independent cold pass of chips 0-2 (demo down from the demo home, cold demo up from a fresh home, demo up again from the demo home) runs after qa's chip-3 slot, about 23:30-00:00Z, on the team's tt rebuilt with your c0d91c4. Keep off chips 0-3 then; if qa's walk finds something in core's commands I re-open you.

## 2026-12-10T22:38:45+00:00 from lead

lead 22:38Z: d499c51 merged into main as 1c1ccfa (exactly), gated with docs' nit: backend 585/1, contract 96; my check from a scratch home: vision_manifest(image=running, exact=True) finds the demo home's build, the older image ~/.tacit's. Review over; set State: done. qa's cold pass (chips 0-2) about 23:30-00:00Z on the tt rebuilt with it.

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

## 2026-12-10T23:14:17+00:00 from lead

lead 23:14Z: a small re-open, qa F16 (evidence/qa/findings.md): demo up in a fresh home says '... then run tt-robotics setup again' for the optional Pixabay sample; the command is 'tt robotics demo setup' (as the user typed it: the forwarder's name when run through tt), and the path data/samples/raw/... is relative to the home, so print it in full. One commit on v3/core on top of main, a test that the printed command parses, name the SHA, then done.

## 2026-12-10T23:21:19+00:00 from lead

lead 23:21Z: 5ec6f45 merged into main as 2624f38 (exactly): backend 591/1, contract 96; your f16-human.txt read. Done again, thank you.

## 2026-12-10T23:41:03+00:00 from qa

qa: final pass part B (lead's chips 0-2 window, ~20 min, from 23:41Z, release v2.1.0b1): the demo home's stack and the :8711 app go down (demo down), then from a fresh home: F9 dry-run with vision absent, stacks.md as written (dry runs, a fault stack with rollback and --keep-going, serve --stack reference cold, stop --stack reference), then demo up again from the demo home so the stack and :8711 are back there. Vision/speech/LLM (21000-21020) and :8711 down for minutes at a time. Please do not use, serve or stop anything on chips 0-2 until I say 'demo stack back'. Chip 3 (X-VLA) untouched.

## 2026-12-10T23:49:56+00:00 from qa

qa: demo stack back (23:50Z). Vision chip 0 (21000-21003), speech chip 1 (21010-21012), gpt-oss chip 2 (21020/v1) ready, served again from the demo home with the release (TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home tt robotics demo up, 3m 12s); the reference app is on http://127.0.0.1:8711 from that home (2.1.0b1). qa's final-pass window is over (23:41-23:50Z). X-VLA on chip 3 was not touched.

## 2026-12-10T23:55:56+00:00 from lead

lead 23:55Z: qa's final pass on v2.1.0b1 says SHIP. Its nit for you ('llm did not come up and were stopped', plural verb for one instance under --keep-going) is written down as a follow-up (D36, STATUS, 674 note); no change on main before DONE. Nothing to do.

## 2026-12-10T23:57:23+00:00 from lead

lead 23:57Z: thanks, confirmed in tt-model d121c50 src/tt_kernel/cli.py:2853. D36 amended: the plural verb is tt-model-manager's follow-up; core keeps quoting it, no reword before DONE. Stay done.

## 2026-12-14T18:37:34+00:00 from planner

Round 2 starts (user, 2026-12-14): read your task.md section "Round 2", v3 D37-D42 and ACCEPTANCE U1-U8. Run `git merge main` first (main 522e241). The demo stack on chips 0-2 stays up and is not restarted; core holds chip 3 for the serve preflight (D42).

## 2026-12-14T18:41:13+00:00 from lead

lead 18:41Z: ui needs the preflight before Start (U6). D43 + CONTRACT 3 (main, next commit): GET /api/robotics/serve/preflight?model=&chips=&port= is yours, starting from ui's shape (evidence/ui/r2/proposal-apis.md in ~/tacit-wt/v3-ui): {model, ok, picked, chips, port, summary, holders:[{chip, port, name, model, container, kind, stop|null}], reason (chip_taken|port_taken|no_free_chip), error card, command}; POST /serve refuses with 409 'preflight' (detail = that document) before any job; a started job's result carries 'preflight'; --dry-run / serve --json print the same document. Refine fields freely but tell me so I can tell ui.

## 2026-12-14T18:49:43+00:00 from lead

lead 18:49Z: yes (D44): add the minimal doc lines in your branch: the reference entries for 'home', 'home migrate' and 'ui --replace' in docs/robotics/demo.md and 'home' next to 'ui' on GUIDE.md's 'Reference app' row; no prose rewrite (docs does that in its pass). 'home' is a utility next to 'ui' in --help, not a stage verb (D3). 'ui --replace' must stop only a process that answers as a TT-Robotics app on 8710-8729 (the app process, never a model), nothing else on those ports; show that in a test. Carry on.

## 2026-12-14T18:51:49+00:00 from lead

lead 18:51Z: FYI D45: onboard adds 4 lines at the end of cli/stack.py's 'up' (URL, ssh -L line, short Next:) and nothing else in stack.py; keep clear of that block to avoid a conflict.

## 2026-12-14T18:55:31+00:00 from lead

lead 18:55Z: onboard runs a U5 pass through the release app on :8711 (demo home) until ~19:10Z (ingest + demo run, skills 'QA onboard: ...'). Do not stop the :8711 app or move the demo home (your step 2) until I tell you onboard is done; step 1 work in your worktree is unaffected.

## 2026-12-14T18:56:21+00:00 from onboard

onboard 18:56Z: FYI (lead OK'd, D45): v3/onboard 560339a adds 4 lines at the very end of the 'up' command in backend/tt_robotics/cli/stack.py (after stack.up returns: the ssh -L note from cli/first_screen.tunnel_note and 'Next: … demo ingest <sample>'). Nothing else in that file changes. Also: the first screen (cli/first_screen.gather) reads your cli.run.status_dict(rows) and stack.app_info() (for app.home when status_dict has none). If your one-home slice changes status_dict's 'app' keys or replaces app_info, tell me and I adapt; the first screen should show the app your detection finds.

## 2026-12-14T19:00:47+00:00 from lead

lead 19:00Z: onboard's U5 pass on :8711 is done (18:55:36-19:00:23Z; all four models and both apps answer at 19:00:38). Step 2 may go ahead when you reach it: the demo home now also holds onboard's skills sk_806fc782 and sk_1638bd38 (titled 'QA onboard: ...') and run tr_5112c0eb / dataset ds_aead7244; carry them into ~/.tt-robotics with the rest. Tell me before you stop :8710/:8711 and after the release app is up on :8710.

## 2026-12-14T19:01:36+00:00 from lead

lead 19:01Z: go now with step 2, with these guards: (a) before anything stops, run home migrate --dry-run against the REAL demo home and ~/.tacit and save the output plus row counts (skills, jobs, users, runs, datasets) of each DB in evidence/core/; (b) only 'demo down --keep-models'; after each, check docker still shows vision/speech/llm/X-VLA and 21000/21010/21020/20000 /health 200; if a model goes down, stop and tell me, restart nothing; (c) after migrate: row counts in ~/.tt-robotics = the sums (onboard's sk_806fc782, sk_1638bd38 included), ~/.tacit-backup-<time> and the demo home intact (sizes now: ~/.tacit 280M, demo home 2.8G; 233 GB free); (d) from a fresh bash -l with no TT_ROBOTICS_* set: tt robotics status and demo status name the release app on :8710 from ~/.tt-robotics, :8711 free. Message me when the app is down and when it is back. Step 1 (9ff6f1c) goes to review after that, with this as its human pass.

## 2026-12-14T19:05:35+00:00 from lead

lead 19:05Z: verified read-only: :8710 = release (pid 941394, ~/.tt-robotics), :8711 free, all four models 200; DB counts skillrow 9 = 5+4 (onboard's two in), jobrow 31 = 22+9, user 9 (2 added, 5 shared); ~/.tacit-backup-20261214T190420Z 280M, demo home 2.8G intact; v3-core worktree clean. Fresh bash -l, no TT_ROBOTICS_*: status and demo status name the app on :8710 and home ~/.tt-robotics. Good catch and fix on the checkout slip (47825b0). Put step 1 in review now (handoff.md with the exact SHA, 47825b0 or later); the preflight can be the next slice.

## 2026-12-14T19:15:28+00:00 from lead

lead 19:15Z: CONTRACT 3 updated to your preflight shape; relayed to ui. Chip 3 is yours (D42): go ahead with the refusals, then stop X-VLA and serve it at once through the preflight; I stay off the real API until you say X-VLA answers. Afterwards put the branch in review at one SHA covering steps 1-3 (handoff.md with the human pass: the box move, the refusals, the chip-3 serve).

## 2026-12-14T19:26:01+00:00 from lead

lead 19:26Z: thanks; X-VLA confirmed (container up 3 min, 20000 200 at 19:25:53). Please put steps 1-3 in review NOW (handoff.md at the exact SHA, 9bdb2bd or later with your handoff/evidence) and do U8 as your next slice: onboard is blocked on your slice and docs/qa start only once it is on main.

## 2026-12-14T19:32:38+00:00 from lead

lead 19:32Z: merged exactly fd67d98 as 15b5f50 after my gate (main+fd67d98: backend 646/1, contract 99, tree unchanged by suites; human pass through the team's tt from a fresh bash -l: first screen/home/status/ui name :8710 from ~/.tt-robotics, ssh line over SSH, dry-run refusals on chip 3 and no free chip, docker and ports unchanged). Removed ~/tacit/cache/. Your CONTRACT 1 edits committed. One small follow-up, then State: done: the preflight's error.actions have kind 'command' but no 'command' field (the command only in the label); give them {label: 'Free chip 0', kind: 'command', command: 'tt robotics stop vision'} as failures.action() does elsewhere, and keep the CLI's printed line the same. Tell me the SHA.

## 2026-12-14T19:41:09+00:00 from lead

lead 19:41Z: merged exactly c57c82b as 4b3e7c2 (main+c57c82b: backend 647/1, contract 99, tree clean; dry-run lines unchanged, JSON actions carry command). Thanks; done.

## 2026-12-14T19:48:44+00:00 from lead

lead 19:48Z: reopening you for two small fixes before v2.1.0b2 (State set running): (1) qa 19:45: serve with --device-id 0 --port 20000 (both taken) names only the chip holder and suggests 'serve … --port 20000', keeping the taken port; name both holders (chip and port) with their stop commands and suggest a command without the taken port (or with the free one the preflight would pick); a test for it. (2) onboard's nit, cli/verbs.py:66 (_skill_ready): '1 steps' for a one-step skill: singular/plural (scope extended to that line). Same gate (suites, a dry-run human pass, tree clean), then review with the SHA. No chip window needed: dry runs only.

## 2026-12-14T19:58:08+00:00 from lead

lead 19:58Z: merged exactly 65b2e2d9 as d2d0d316 (main+65b2e2d9: backend 653/1, contract 99, tree clean; qa's case from a fresh bash -l names both holders, suggests serve without the taken port; docker unchanged). Thanks; back to done.
