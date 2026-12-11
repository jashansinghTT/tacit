# Status: lead

State: done
Updated: 2026-12-11 00:33 UTC

## Works

- Merged core slice 1 (a35ea54, DEVSTACK-675 layout + list) and slice 2 (617c7f1, 676 serve + job runner) after gates
  in core's worktree (288/1, 91) and the lead's own passes from `bash -l` (`evidence/lead/core67{5,6}-pass.*`).
- Fixed on main what slice 1 broke in web (cc0c7b7, v3 D26): e2e expectations and five pages still wrote `tt tacit`.
- Main suites (617c7f1): backend 285/4 skipped, contract 91, sim 147/15, web typecheck/lint/vitest 57/build, smoke
  118/119 (one timing flake that passes alone); `web/dist` rebuilt (it was the pre-rename build).
- ACCEPTANCE: 675.2-675.5 and 676.3-676.5 PASS with evidence; 675.1 and 676.1 pending (forwarder, real serve).
- Decisions through D26 (slot order D25; lead fixes merge breakage D26). Chip 3: N1.6 stopped 18:29 UTC; train gave
  it back unused 18:31 (sfpi still downloading); policy serves X-VLA through `tt robotics serve` (676.1 evidence).
- Routed: policy's checkpoint-format regression (tacit-bc-chunk-mlp/1) to train; everyone told to merge main.
- 18:57 UTC: X-VLA serves on chip 3 (policy, ~1 min start); policy merged main (check/bench run as jobs). v3 D27:
  policy's X-VLA measurements and a <=2 min --load bench (read-only on chip 0) until ~19:45, then train's 30-min chip-3
  window, then X-VLA again. policy's run_command request (keep stdout JSON as job.result on failure) sent to core.
- 18:59:08 UTC: policy's bench --load started (<2 min, announced to core and the lead per D27); next on chip 3: policy
  stops X-VLA and lends it to train for 30 min, then serves X-VLA again.
- Loop 19:02 UTC: nothing in review; X-VLA up on chip 3 since ~18:57 (policy's re-serve); disk 249 GB. Told ui to run
  main's backend from main's venv on :8740 instead of waiting on its own install; told train its CPU baselines must
  not include the 18:59-19:01 --load window.
- 19:04 UTC: policy's --load run overran (18:59-19:04, killed at 300 s, no result); D27 amended (self-limiting 60 s,
  half the cores, rerun after train's window). X-VLA served through tt-robotics serve in 19.8 s: ACCEPTANCE 676.1 PASS
  with X-VLA (GR00T NOT RUN with evidence). Quiet benches p50 128.7/128.0/121.4 ms (policy's slice, not merged yet).
- 19:06 UTC: policy bounded --load in code (0dbe842: 60 s, 8 processes, children die with the parent). Approved the
  rerun now (19:09-19:13) while X-VLA serves, then chip 3 to train; train told not to measure CPU in that window.
- 19:06-19:07 UTC: messages crossed; policy had already stopped X-VLA and lent chip 3 to train until 19:36, so the
  D27 order stands (train, then X-VLA again, then the bounded --load); both told. train's setup is done (ttnn 0.81.1,
  sfpi 7.89.0, run image), checkpoint-format regression fixed (a9e500e), its endpoints use render_robotics.
- 19:09 UTC: vision co-host (chip 0) hung since 19:02:40 (all ports time out, one thread ~110% CPU), most likely from
  policy's load burst. v3 D28: core restarts only the vision group through tt; loaded runs cap concurrency (1 in
  flight per member) and stop when a member stops answering; finding for tt-cohost's owner.
- 19:14 UTC: cli's integration tt live (tt-cli c915da0 = 0a811a1 + #139, TT-Robotics main 22bdfb6); lead's forwarder pass
  from bash -l: 675.1 PASS, 675.2 now on the strict pipeline_tag filter (17 robotics rows). Legacy-home notice on every
  command sent to core as a papercut; all cards told to use `tt robotics …` for user-facing passes.
- 19:16-19:25 UTC: core slice 3 (677) gated (308/1, 91 at 2fed08b), lead pass without stopping anything, merged
  640f288; main 305/4 skipped, contract 91. 677.1/.2/.4/.5 PASS, 677.3 pending. v3 D29: stopping the running demo
  stack is tried once through tt with its reason; a guard refusal becomes Needs you, never a workaround.
- 19:25-19:50 UTC: merged core's slice 3 follow-ups (4b94092) and ui step 1 (a729af3) after their gates and my passes
  (real-browser look on :8740); main: backend 307/4, contract 91, web vitest 81, smoke 142/142, dist rebuilt. cli's
  branch reviewed (suite 2100 rerun, diff, PR.md): ready; cli refreshed the live tt to main 4b94092 and is done; data
  enabled (D25). policy's bounded --load: go. core: two packaging lines approved, policy-perception stack accepted.
  ACCEPTANCE: 675.UI, 677.UI PASS; 676.UI pending (a real serve from the browser).
- 19:48-19:49 UTC: policy's bounded --load ran clean (co-host healthy before/after; X-VLA p50 115.9 quiet vs 768.6 ms
  loaded, 6.6x, its image encoder runs on the host CPU; 10 Hz control: 3 -> 14 of 30 actions stale). 684.2 evidence
  for policy's slice 1 review. train told it may time again.
- 19:50-20:00 UTC: policy slice 1 (681-684) gated at aadde51 (359/1, 91, 174/6), lead pass on X-VLA (recorded N1.7
  check, spec, check, curl pasted, wrong observations named, bench), merged 39dee2d; main 358/4, 91, sim 147/15, web
  81. ACCEPTANCE 681-684 recorded (35 PASS). policy: one --print note, then done; chip 3 (X-VLA) passes to the lead.
- 20:00-20:15 UTC: train slice 1 gated at 7a6e9ad in a separate checkout (train had WIP): 427/6 with models present,
  91, 148/15; lead CPU pass (train, a real SIGINT, sim --checkpoint, chips). Merged c0d0eaa, which also took f1b34a7
  (committed between gate and merge; reviewed after: metrics/video endpoints, path checks right). Main 430/5, 91,
  148/15. 680.2/.4/.5, 685.2 PASS. policy trying GR00T N1.5 on chip 3 (20:03), then X-VLA from the browser, then done.
  ui's API proposals relayed to data, train, core.
- 20:17-20:40 UTC loop: core slice 4 gated at 48cc94c (453/2 after one flaky run, 92), lead non-cold pass (status
  --stack, serve --stack reuse, demo status), merged 1af337a; main then failed 2 policy tests (required bundle field)
  until core's 53a21ab was merged (14fcf0b): backend 450/5, 92, 148/15. ACCEPTANCE 674.1/.4/.6, 679.3/.5 PASS; the
  rest of 674/677.3/679 wait for the cold cycle (v3 D30, core from ~20:45, then train's --take-chips).
- 20:40-21:00 UTC: policy done (GR00T N1.5 stalls too; X-VLA re-served from the browser, :20000); qa enabled in its slot
  (D25), chip 3 held by the lead. ui step 2 gate deferred: my run overlapped ui's WIP, and a detached checkout with a
  symlinked node_modules hits vite's fs.allow (403); ui to name a clean SHA. core's cold cycle under way (groups
  re-served by tt-model deploy at ~20:53, new container names .vision/.speech/.llm).
- 20:57-21:25 UTC loop: merged policy's follow-up (7906456), data slice 1 (ca88326, after its gate and my pass), core
  slice 5 (f02612b: cold-cycle fixes, paths). Main's venv got the robot extra (17 dataset tests needed mcap): main
  505/1, 92, 178/6. Team tt refreshed to TT-Robotics ca88326 (qa F1). Cold cycle done by core 20:43-21:01 with no guard
  refusal: 8 rows PASS. ui step 2 blocked on qa's F2 crash (ui fixed it in 6fd0f2f, re-gating). train's --take-chips
  window running (2-chip training fails: tt-metal 0.81.1 does not know this board). qa slice 1 after the window.

- 21:23-21:26 UTC: train's 4-chip window restore was blocked: regencx's `tt-lab check --device` held chips 0-3 at
  21:14 (restore refused, X-VLA TLB alloc -12 on chip 3), and the planning session's `serve --stack policy-perception
  --dry-run` ran a real deploy at 21:19 that replaced the restored vision co-host (Exited 1). At 21:24 only the LLM is
  up (chip 2). Told train exactly what to bring back (vision chip 0, speech chip 1, X-VLA chip 3 :20000) once its
  deploy returns, then say window over; no more 4-chip cycles tonight. Told core: --dry-run must start nothing (test),
  a stack must refuse rather than replace another stack's instance, then its earlier list plus qa F10. v3 D31.
  679.6 reopened (PENDING) on qa F10; ACCEPTANCE 53 PASS. qa slice 1 (64b6c6c or 7099f75) is gated live after the
  window; ui names its step-2 SHA after moving Datasets to data's shapes; data's finetune proposal agreed (686.2 NOT
  RUN stands).

- 21:27-21:28 UTC: train's restore: X-VLA back on chip 3 :20000 at 21:26 (/health ok); LLM on chip 2 silent since
  21:16:08 (boot hang suspected); vision failed 'Device 0 init: failed to initialize FW' after regen-cx's tt-lab
  used chip 0; speech next. v3 D32 sent to train: one `tt device reset 0 --yes` (index only) if vision fails again
  while chip 0 holds only the telemetry watcher, else Needs you; LLM stopped and served again once if still silent
  at 21:36. regen-cx's chip use is in STATUS Needs you. core's dry-run fix ef9b6d6 (on 1b02564) is gated and merged
  after the window, with its suites and a dry-run pass.

- 21:30 UTC: train BLOCKED message (21:29:55): speech back on chip 1 (21010 200), X-VLA on chip 3 (20000 200);
  vision down (FW init), LLM silent since 21:16:08 (21020 000). Approved train's plan with D32: LLM stopped and
  served again once at 21:33 if still silent; vision one retry, then the one `tt device reset 0 --yes`; anything
  after that is Needs you.

- 21:31 UTC: planner (read-only): the root tt_telemetry_server watcher holds all four chips and restarted at 21:21:56
  after chip 0's failure; it is telling the user about the fabric failure, regen-cx's tt-lab, its dry run and the
  possible board reset. D32 amended (the watcher is the only holder a reset may interrupt; speech/X-VLA checked after;
  a failed reset is the user's). core's D31 work is on v3/core 6c93eff (dry run CLI+API, bring-up lock, name
  conflicts); asked core to prove chips.holders() ignores the telemetry watcher. Gate after the window.

- 21:32-21:36 UTC: data slice 2 (0f0b6df) gated in data's worktree (backend 514/2, contract 92, sim 179/6; suites
  under nice during train's restore) and my pass from bash -l on real datasets (`evidence/lead/data2-pass.*`:
  droid_sample vs N1.7 exit 1 then 0 with the suggested --map; svla_so101 vs X-VLA misfit by field; pusht 25,650 AV1
  frames to MCAP in ~6 s); merged exactly 0f0b6df as f4f3f6f; main's venv runs the dataset tests (68/2). 686.1 notes
  the real data. data told done; docs enabled in its slot (worktree v3/docs at f4f3f6f, board enabled, status
  running, brief sent 21:36). core: 9f1e472 (holders ignore the telemetry watcher) and 23e769f (failed stdout JSON kept
  as job.result) on v3/core, full suites after the window. Box 21:36: speech and X-VLA up; train stopped the silent
  LLM (container gone) for its one retry; vision still down; telemetry watcher restarted again (pid 2656732).

- Loop 21:37-21:45 UTC: ui step 2 (2e34ed9, web only) gated in ui's worktree: typecheck, lint, vitest 97/97, mock
  smoke 163/163 (port 5799, private output); my browser pass on main's API (f4f3f6f) with a private build of 2e34ed9 on
  :8795 (stopped after): Models, Train, Datasets, the X-VLA page, light and dark, 0 console errors, 0 API >= 400; a
  dataset that does not fit shows as a failed job until core's 23e769f. Merged exactly 2e34ed9 as 89bec1f; main
  web/dist rebuilt. ACCEPTANCE 680.UI (CPU), 682.UI, 683.UI, 686.UI PASS (57). Box 21:44: vision, speech, LLM and
  X-VLA all answer /health (train's tt teardown reset chips 0 and 2; no reset by hand). core's tip 22eab70 waits for
  the window; qa slice 1 too; F11 routed to core.

- 21:47-21:50 UTC: docs asked for the team's tt on main (it ran ca88326, before data slice 2). Built the integration
  tt at main 60ae15d, staging then live (release c40d39c, tt-cli integration 37b201b); from bash -l: version
  c40d39c, droid_sample fits N1.7 with the --map (exit 0), pusht vs N1.6 exit 1 by field
  (`evidence/lead/integ-live-check.txt`). docs and qa told. Note on myself: my 21:39-21:41 browser pass of ui step 2
  ran against a real app, whose pages poll /status and so probed every model's port during train's restore (read
  only, no serve/stop); during a window I stay on the mock from now on.

- 21:49-21:57 UTC: train's window was over at 21:40 (its message reached every inbox; mine without a header, so I
  read it late). core slice 6 (a7a05f1) gated in core's worktree: backend 536/2, contract 94; my live pass from bash -l
  (core's refusals-live.sh, `evidence/lead/core-slice6-live.txt`): dry runs plan only with docker unchanged, --port
  with --stack exit 2, a held chip refused by name, the bring-up lock refuses by pid, telemetry a watcher. Merged
  exactly a7a05f1 as ea23c0b. qa slice 1 (7099f75; its worktree's later commit only touched a README) run against
  main's CLI and an app on main (:8797 scratch home, stopped after): pytest 45 passed / 3 opt-in skipped, the same
  through the team's tt, Playwright 16/16; merged exactly 7099f75 as 2edb86c. main suites: backend 537/1, contract 94,
  sim 179/6. Team's tt rebuilt at 2edb86c (release 97113de; dry run through tt plans only, docker unchanged); every
  card told. 679.6 PASS (58). My messages to core/qa/docs said 21:55Z when date -u said 21:52.

- Loop 21:57-22:04 UTC: train slice 2 (63fe85b) merged into a scratch checkout of main d7d5a30 (main has core slice 6,
  train's branch does not): backend 552 passed / 1 failed / 2 skipped, contract 94, sim 186/6. The failure: the
  vision-restore pre-check test now passes because core's 927a549 finds ~/.tacit's (older) vision build; sent back to
  train (hermetic test; keep refusing unless the found build matches the running image), core told. My pass of the
  rest from bash -l (`evidence/lead/train2-pass.*`): sim on the reference server 2/2 task check done, 0 holds; smoke
  label; sim xvla-base-p150 exit 7 naming widths; train --restore nothing to restore. Approved core's chip-3 slot
  22:10-22:30 for 676.UI after F12 (the :8711 app serves no UI); ui told 23e769f is on main; qa's 677.4 and 680.2
  confirmations recorded.

- Loop 22:07-22:15 UTC: ui 8d949ec (web only) gated in ui's worktree: typecheck, lint, vitest 102/102, mock smoke
  165/165; browser pass on the mock (core's chip-3 window, so no real app): 'Does not fit reference-policy' with its
  report, no Failed card, light and dark, 0 console errors. Merged exactly 8d949ec as f697b1b; main web/dist rebuilt.
  (On the way I started a non-mock dev server by mistake and killed my own shell with a broad pgrep; nothing else
  touched.) Chip 3 schedule: core 22:10-22:30 (676.UI), docs 22:32-22:42 (walkthrough stop/serve), then ui. core's
  F12 fix confirmed (app on :8711 serves the UI). Found: docker calls the LLM 'unhealthy' because the image's
  HEALTHCHECK probes :8000 while it serves on :21020 (it answers): routed to core as a finding. qa's UI confirmations
  added to 680.UI, 686.UI, 684.UI.

- 22:15-22:22 UTC (qa's message, then the rest of the inbox): core finished 676.UI on chip 3 at 22:11 (live log, ready
  card, no /v1, 33 s; 676.UI PASS); offered docs chip 3 at once (until 22:32) for a real stop/serve in its
  walkthrough; qa's real-app regression from 22:35, then ui's chip window. core slice 7 (f9d296b) gated in its
  worktree: backend 539/1, contract 95; my pass from bash -l (`evidence/lead/core-slice7-pass.txt`): lock refusal
  before any plan line, an app without a web build says so (my scratch app on :8799 stopped after). Merged exactly
  f9d296b as ccf9e4a. train slice 2 (91724c4) gated merged onto main + core 7 in a scratch checkout: backend 556/1,
  contract 95, sim 186/6; merged exactly 91724c4 as 1e6f6e3. ACCEPTANCE: 676.UI, 680.3, 685.1 (reference server;
  GR00T NOT RUN), 685.3 PASS, 680.1 one chip PASS / 2-4 NOT RUN (63 PASS).

- Loop 22:22-22:23 UTC: docs did its chip-3 stop/serve (22:16, clean, ready in 19.7 s; X-VLA back 22:16:55) and named
  6e0b06f. Merged onto main HEAD in a scratch checkout, its own test_docs_help fails 2/26 (train: --take-chips,
  --restore; sim: the served-policy options), from train slice 2 landing after docs' base: sent back with what to
  add (train.md from train's window evidence, sim MODEL run on the CPU, GUIDE's Simulate row). The GUIDE reads well.
  qa told 'qa go' (chip 3 free); ui's chip window after qa. core confirmed status never reads docker health and wrote
  the gpt-oss HEALTHCHECK finding (evidence/core/finding-gptoss-healthcheck.md). The team's tt is rebuilt on main
  after qa's run (it runs through tt now).

- 22:28-22:29 UTC: qa's real-app run ended 22:28 (v3 through tt 45/3, web v3 24/24, v2 regression on :8711 82 passed /
  10 skipped / 2 stale checks fixed). Team's tt rebuilt on main add8a90 (release d2c3517), staging then live, checked
  from bash -l (version, train --take-chips/--restore, sim [model]). ui has chip 3 until 23:05 (stop X-VLA, a training
  run from the Train page on chip 3, serve X-VLA again, Bench alone and loaded); every card told.

- 22:30-22:34 UTC: core slice 8 (f867498, qa F6) and docs (b9433c8) gated together on main in a scratch checkout:
  backend 584/1, contract 96, test_docs_help 26; my pass at 80 columns (`evidence/lead/core8-docs-pass.txt`). Merged
  exactly f867498 as 3fc2592, then b9433c8 as 8136eed. ACCEPTANCE: 680.6, 684.5, 686.4, 687.2, 687.4, 706.3 PASS;
  685.4 PASS for MuJoCo (Isaac NOT RUN); 687.3 pending the tt-cli README link (cli). core told done; docs one nit
  (say outputs show the default home); qa on 679.4/687.1. Found: the 22:28 rebuild of the team's tt replaced the
  tt-robotics tool under the running :8711 app (still serving fine) -> D33: rebuild between windows, then restart only
  the app. (My demo status check in the pass probed chip 3's port during ui's window; read-only.)

- 22:35-22:38 UTC: core d499c51 (c0d91c4 + d499c51: the co-host restored only from a build of the image that ran,
  builds noted by image) and docs dc71f9d (the paths note) gated together on main: backend 585/1, contract 96,
  test_docs_help 26; my check from a scratch home (running image -> demo home's build; older image -> ~/.tacit's).
  Merged exactly d499c51 as 1c1ccfa and dc71f9d as 1839b25. qa's two slots approved: after ui (23:05) and my tt
  rebuild + app restart, chip 3 for first-steps (687.1) for 20 min, then chips 0-2 for the docs' cold pass (679.4) up
  to 30 min, the stack back in the demo home after. train asked to finish its exact-image take-chips check.

- 22:39-22:44 UTC: train 1cae8e4 (take-chips refuses when the build a restore would serve is not the running image;
  a served loop's metrics numbers only, episodes in runs) gated merged onto main 64e5e83: backend 586/1, contract 96,
  sim 186/6; my pass from bash -l (`evidence/lead/train3-pass.txt`): sim --json numeric metrics, 2 runs. Merged exactly
  1cae8e4. qa F13 (datasets.md/sim.md examples assume a checkout) routed to docs. No live take-chips check: from any
  home the image note now finds the running build, so a refusal test on the box would stop vision.

- 22:44-22:44 UTC: ui's chip-3 window started 22:44 (stop X-VLA, Train-page run on chip 3, serve X-VLA, Bench alone and
  loaded). docs' F13 fix (3037f9b, docs only; test_docs_help 26 on main) merged exactly as adba841; docs confirms the
  spec --json line live after ui's window. qa's slots follow ui, after my tt rebuild and app restart (D33).

- 22:47-22:48 UTC: ui's window ended 22:47 (X-VLA back on :20000; chip run from Train, Bench alone and loaded;
  `evidence/ui/slot-2244/`): 680.UI (now on a chip) and 684.UI PASS (71). Team's tt rebuilt on main 89cbf36 (release 0354739; the
  staging check once hit a ModuleNotFoundError mid-install, both builds then report 0354739; note: staging and live
  share the one tt-robotics tool directory). Reference app restarted alone from it (D33, demo down --keep-models then ui
  --port 8711; models untouched; `evidence/lead/app-restart-d33.txt`). qa's slots started (chip 3, then chips 0-2).

- 22:49-22:49 UTC: qa's chip-3 slot started 22:49 (first-steps as written, until 23:08). docs 9dced7f (the saved-spec
  note from its live check, docs only; test_docs_help 26) merged exactly. ui's loaded-bench numbers added to 684.UI;
  ui on to the Sim tab with train (CPU reference server).

- Loop 22:52-22:53 UTC: no new messages; qa's chip-3 slot running (X-VLA re-served, up 3 min at 22:52). core done, so cli
  woken (4 active + cli) for 687.3's README link to CONTRIBUTING, then the pin bump at the final tag. Ticket notes
  (16, docs') are in tickets/, untracked until the final state commit.

- 22:54-22:54 UTC: qa's chip-3 slot ended 22:54 (X-VLA served again 22:49:32 through tt robotics serve as first-steps
  says); its chips 0-2 window 22:56-23:26 acknowledged (D29, D31; a by-image vision refusal is a finding).

- 22:56-23:01 UTC: cli a0ab6f1 (tt-cli README links TT-Robotics' CONTRIBUTING; suite 2100/11) accepted: 687.3 PASS in the
  repo and branch, publishing Needs you (72). train 5507c9f (take-chips through core's render(images=...), replacing
  its own comparison) gated merged onto main: backend 586/1, contract 96, sim 186/6; merged exactly as c0936e5.
  qa's chips 0-2 window running (22:56-23:26).

- 23:04-23:04 UTC: qa's chips 0-2 window over at 23:04 (demo up from the demo home 4m 12s); checked read-only: all four
  models /health 200, :8711 serves the UI. Asked qa for 687.1, 679.4 and the cold rows with evidence.

- 23:05-23:06 UTC: qa's results (`evidence/qa/687-679.md`): 687.1 PASS (first-steps as written), 679.4 PASS (demo.md from
  a fresh home: up 4m21s, up again starts nothing, down 8.5 s with chips free, back in the demo home 4m12s), 679.1-3
  confirmed independently (74 PASS). Findings routed: F14 cli (concurrent tt robotics during a reinstall; my 22:47
  rebuild while qa ran is how it showed), F15 policy (re-opened; docs done freed the slot), F16 core (after train
  closes). docs told done; train asked to close (ui runs the reference server itself for 685.UI).

- 23:06-23:06 UTC: docs set done; but qa had also sent docs two gaps from its walk (first-steps assumes a free chip and
  does not say how to free one; --observation has no example body) at the same time as my 'nothing in the docs'. My
  mistake: docs re-opens for them when train closes (5 active: train, ui, qa, cli, policy). qa's offer of a stacks.md
  walk (serve --stack fault, --keep-going, serve/stop --stack) goes into its final pass on the released build.

- 23:10-23:14 UTC: policy fc8415b (F15) gated merged onto main: backend 589/1, contract 96; my pass from bash -l: the
  printed 'check --recorded DIR' exits 0 (`evidence/lead/policy-f15-pass.txt`); merged exactly as be98b71. cli's F14
  fix 17a08de on jashan/tt-robotics read and accepted (robotics tests 18/18 here; cli's suite evidence). Re-opened
  docs (qa's two first-steps gaps) and core (F16); 5 active: train, ui, qa, docs, core.

- 23:15-23:15 UTC: docs e8af852 (first-steps: free a chip; an example observation and a script writing good/wrong ones,
  checked against the recording) merged exactly as 944a638 (test_docs_help 26). cli explained F14 (the staging tt
  installed into the live data dir while live calls ran); D33 amended: staging proven with a scratch TT_DATA_DIR.
  Left before the tag: ui's 685.UI, core's F16.

- 23:16-23:16 UTC: qa re-checked F15 (fixed on main), F14 (cause addressed, not reproducible live) and docs' snippet
  against the live X-VLA (fine). F9 sent back to qa as answered by core 927a549 + c0d91c4, to close in the final pass
  with a read-only serve --stack reference --dry-run from its default home.

- 23:17-23:17 UTC: qa previewed F9 read-only on 0354739 (dry run from its default home and a brand-new home: reused,
  nothing started); its final-pass runbook (`evidence/qa/final-pass-plan.md`: A read-only, B one ~20-min chips 0-2
  window for F9 with vision absent and stacks.md as written, C report) approved; qa waits for my signal.

- 23:18-23:21 UTC: core 5ec6f45 (F16: demo up names 'tt robotics demo setup' and the full path; the lock keeps only the
  reason) gated merged onto main: backend 591/1, contract 96; core's scratch-home check under both names read. Merged
  exactly as 2624f38. ui told to start the reference server itself for 685.UI, the last piece before the tag.

- 23:25-23:37 UTC: ui 4955300 (685.UI, the Sim tab's served loop; web only) gated in ui's worktree: typecheck, lint,
  vitest 104/104, mock smoke 166/166; my browser pass on main's API with a CPU reference server (:21095) and a private
  build (:8795), both stopped after: smoke test 540/540 no task claim, task check 1 of 1, light and dark, 0 console
  errors. Merged exactly as cdbb34e; web/dist rebuilt (685.UI PASS, 75). Version 2.1.0b1 (D34, 2e3d9d5); main suites
  at 2e3d9d5: backend 591/1, contract 96, sim 186/6, vitest 104. deploy/release.sh: tag v2.1.0b1 -> 1e4a07f (wheel
  with the UI). Team's tt on exactly 1e4a07f (integration tag pointed at the release; staging proven in a scratch
  TT_DATA_DIR, then live); reference app restarted alone from it (`evidence/lead/app-restart-release.txt`). qa told
  FINAL PASS GO; cli asked for the pin bump; ui and train asked to close.

- 23:40-23:40 UTC: cli 3deb3b0 (tt-cli pin = 1e4a07f, README links GUIDE.md; suite 2102/11) accepted. ui proposed a
  Train-page take-chips option (needs a take_chips API field): deferred as a follow-up (D35: no new features after the
  tag; no row asks for it; a page that stops served models needs its own review); ui writes its design into handoff.

- 23:41-23:41 UTC: qa's final-pass window on chips 0-2 started 23:41 (demo down, F9 with vision absent, stacks.md as
  written, demo up again from the demo home). 706.2 PASS locally (tag v2.1.0b1, pin, team's tt), fetch from GitHub
  Needs you: 76 of 82 rows PASS. docs re-opened to refresh the 16 ticket notes (stale from 22:08) from ACCEPTANCE.

- 23:45-23:45 UTC: ui done; its follow-ups are in its handoff: the take-chips page built and gated on v3/ui 93d3e6b
  (not merged, D35) and a 'Cannot run in this scene' label once jobs keep an exit code. Its :8740 backend is stopped.

- 23:50-23:50 UTC: qa's chips 0-2 window over (23:41-23:50; stack back in the demo home on the release, demo up 3m 12s).
  Checked read-only at 23:50:03: all four models /health 200, :8711 serves the UI from the release install
  (2.1.0b1, 1e4a07f). qa's evidence/qa/final/ is filling in; waiting for its report (part C).

- 23:51-23:56 UTC: qa's final pass report read (evidence/qa/final/README.md): SHIP on v2.1.0b1; F9 closed; 674.2/.3/.5,
  676.2, 677.3 re-checked from a fresh home as stacks.md writes them; two nits. Gated qa slice 2 (585f1ae, tests only)
  on a scratch main+585f1ae: test_685_sim 3/3 against qa's CPU server :8769 (read the run transcripts: X-VLA refused
  exit 7 "Nothing ran", a 2-episode task check on the reference server), web/e2e/v3 pages+robotics 24/24 on :8760
  light+dark, v2 keyboard 4/4 on :8711; ruff unchanged vs main. Merged exact 585f1ae as 7c763fa. D36: both nits are
  follow-ups, the tag stays. ACCEPTANCE: qa's release confirmations, a release summary line, the three stale rows docs
  named (677.UI, 678.5, 686.UI). docs' refreshed notes (23:52) read; synced those rows and the follow-ups into 673,
  674, 676, 677, 678, 686 myself. Told qa, core, docs.

- 23:56-23:57 UTC: qa done (its :8760/:8769 helpers stopped; :8711 untouched). core 23:56: the plural verb
  "did not come up and were stopped" is tt-model's own error (pinned d121c50, src/tt_kernel/cli.py:2853, checked in
  ~/tt-model-manager); D36 amended, STATUS and the 673/674 notes now name it as tt-model-manager's follow-up; core
  stays done, no reword (the tag stays).

- 00:02-00:03 UTC (12-11): lead loop. No STOP/DONE; no new messages; nothing in review; no chip window open. Seven cards
  done; train's session (launched 23:04:30) answered at 23:04:50 and stays open only for its background CPU server on
  :21053 (pid 3958323, no chip), whose 60-minute task limit ends it ~00:04Z; then my 23:56 close-out reaches it.
  Read-only at 00:03:10: 21000/21010/21020/20000 /health 200, :8711 200.

- 00:32-00:33 UTC (12-11): lead loop. train done at 00:05 (its :21053 CPU server stopped, port free); all eight cards
  done; every v3 branch is in main except ui's 93d3e6b (take-chips, deferred by D35); ACCEPTANCE has no PENDING or
  FAIL (76 PASS, 6 NOT RUN with reasons not the team's); tag v2.1.0b1 = 1e4a07f; tt-cli jashan/tt-robotics 3deb3b0.
  Read-only 00:32:53: 21000/21010/21020/20000 /health 200, :8711 200, `tt robotics --version` 2.1.0b1 (1e4a07f);
  docker: the stack's three groups and X-VLA up (the LLM "unhealthy" is the bundle's health-check port, known).
  STATUS v3 section rewritten as the final summary (Needs you in order, follow-ups). Committed the team's state
  (cards, evidence). Left as found, not the team's change to make: tests/contract/status_{up,down,degraded}.json
  regenerated with version 2.1.0b1 by a contract run in the main checkout (the release has 2.0.0b2; the suite passes
  either way) and an untracked cache/ with a `tt model list` cache. Created .orchestration/v3/DONE; the demo stack is
  left running.

## Next

Nothing. v3 is done; the user's steps are in STATUS.md (Needs you).

## Blockers

None for the lead.
