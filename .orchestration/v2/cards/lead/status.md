# Status: lead
State: done
Updated: 2026-12-01T00:54:07+00:00

## Works
- Five workers live in tmux `tacit-v2` (app, robot, ui, qa, ui2; cli's card complete, ui2 enabled 20:33Z); supervisor up.
- Merged: app slices 1-5, TACIT_FAULT, optional groups + preview; ui slices 1-2 (2: 93ffeeb); robot M1 (f7fd487, docs/API.md
  conflict resolved keeping both sections; 2f14349 updated the contract test's not-yet list after it).
  app slice 6 (4d2b4cf, gated on a clean checkout of 3ecdf72).
  app tacit run + degraded mode + robot flags (37c3ff6).
  app recipe-driven endpoints + qa fixes + quick start (b39e93c); v2/app-layout27 held.
  app content fixes + run job + ingest preview (1c483cd); v2/app-layout27 deleted (was 593434d);
  QA-prefix strip removed (b183cc6). /api/box null-total fix and cli's
  findings (c9f4985); checks backstop for inspections (6bfe983, gated on dd381ab: backend 190, contract 78+3xf).
  21:06Z: robot M2 (a0124f4 from 2be9845), app DECISIONS 35 + consent card (4a737c1 from 08114d0), ui slice 3
  (548828f from 05c4bcd). On main: contract 81, sim 139+4s (own locked project), web green + build; backend 201+2s
  and 1 failure without onnx (export checks the package before the source kind): robot fixing, app's release waits.
  21:31Z: robot 7079943 (+cc1ef15 ZeroMQ) as 3bfd8d8, app title fix b151ea2 as 16d39e1, ui2 slice 1 034afb5 as
  c27a157. Main c27a157: backend 205+3s without onnx, contract 81, sim 146+4s (own locked), web 48 + build.
  On main: contract 78, backend 188, sim 106 (+6 optional skips); web typecheck, lint, unit 34, build.
- cli slice 1 reviewed: integration branch 2149 passed (2 accepted env failures), scope and PR.md fine.
- Hardware: all four chips lent to cli (1 and 3 now, 0 and 2 from 19:00 UTC): H0, the GR00T placement test
  (DECISIONS 27), then H6 and H10-H17. cli hands every chip back in board.json when done.
- Decisions 14-41 (41: qa screenshots in git once, for the final release; 40: a skill written without the LLM says so, never auto-rewritten; 39: robot's human-source stretch, time-boxed 23:45Z; 38: Watch trial N replays the evaluated episode itself, checked against its row; 37: no more GR00T tries, evidence to the user; 36: one MuJoCo for product, sim tests and published numbers, fixtures not luck; 35: an insert never names its container as the thing put in; 33: commands wrap; 34: robot steps wait for the processed skill; 31: GR00T's bundle hangs on any chip, layout stays; 30: consent gates every export of a skill's data; 29: run-remaining-steps and tacit run are one server-side job; 26: no tt device status/tt-smi on held chips; 27: GR00T placement test, tt-model #181;
  28: every run param with a flag is rendered).
- H0 passed (speech warm boot 3 min 40 s); chip 1 back. env.sh now sets TT_MANIFEST_PATH (local supplement,
  Tacit fc51e7e) so tt tacit works for every session; checked with tt tacit status --help.

## Next
- 00:5xZ: qa's suites merged (9244dba) and its final evidence committed (b0e0da4); every suite green on b0e0da4;
  STATUS final; .orchestration/v2/DONE written. Every card done. What is left is the user's (STATUS: Needs you).
- 23:5xZ: history cleaned (fe2ea6d; bundle ~/tacit-backup-20261130T2351Z.bundle; pack 514->270 MiB; trees identical).
  Final release v2.0.0b1 = 39835f2 (main fe2ea6d), tt pinned (backup .bak-3bdf2bc), served OK from a scratch home.
  qa running its final walkthrough (v2/qa dac223f). README + SPEC v2 note done (de3e059); OVERVIEW current.
  DEMO.md merged (b10aefc); ui done. qa FINAL on 39835f2 at 00:37Z (API 65/5 GR00T, Done 3/4, H9 100/0); regression
  rerun and suites to merge next; then final STATUS, DONE. Small degraded-mode issues listed for a patch release.
- Hardware: all chips with the lead; vision/speech/llm healthy. Chip 3 free: GR00T's pre-megakernel revision
  hung like the others (20:36-20:56Z), stopped through tt, recipe revision re-pulled, my pulled image removed;
  DECISIONS 37: no more tries, robot reports the GR00T baseline as not run. Disk 87 GB.
- Take every chip back after cli's window; record H-step results in STATUS (Done means 1).
- Routed qa's real-model findings: Done 3 content (app, priority), logs/traceback (app), onnx deploy
  (app extra + robot fallback), clipped command (ui).
- robot: export refusal order fix -> merge at once (gate it with ~/tacit/.venv, which has no onnx). Then M3.
- qa H9 (UI on the real stack) passes 78 light+dark; findings routed: title in POST /api/skills (app, before the release), alert on fast failure, Runs link name, bg mp4 (ui).
- Release v2.0.0b1 = 8174a34 (main 47d84b4, only web/dist) verified; supplement-local.toml re-pinned (backup .bak-bde4172);
  tt tacit exec --version -> tacit 2.0.0b1 (8174a34). app: audit preview (02913c6), health data + box ps_command (77f3c68 from 45916a3) merged; next the interrupted-job log line (qa).
- qa 21:43: Done 3, consent, Done 4 quick, ui slice 3 design pass on 548828f; realistic Done 4 through tt on 8174a34 next.
- Disk 96 GB after removing both team-pulled GR00T revision images (planner's note); robot asked to bound datasets.
- cli done (final gate 20:48Z: all 5 branches match the handoff, only the 2 accepted env failures). Re-pin
  supplement-local.toml [tools.tacit] golden_version (now bde4172) to app's next release.
- 22:2xZ: robot M3 (b330e35) as d817ba0, robot card done; app interrupted-job log (b24dbf7) as f9416c0. Main f9416c0:
  backend 211+4s no extras, contract 83, sim 164+6s, web 48 + build. app: pyzmq in robot extra next.
- 22:3xZ: app pyzmq (1d50ada) as 26118b2, ui slice 4 (2a59cd6; preview test 5/5 at load 18) as 85174d0. Main 85174d0:
  backend 212+4s, contract 83, sim 164+6s, web 57 + build, 0 mp4.
- ui2 slice 2 (412c874; smoke 114 at load 20) merged as aaabea3; main web 57 + build, contract 83. Release asked of app.
- robot stretch (DECISIONS 39) by 23:45Z.
- ui2 slice 3 (e4dd88c; smoke 114 at load 28) merged as 1f15719; ui2 card done. Main web 57 + build, contract 83. Port clash 22:40-22:46 on :5719 was my
  ui2 gate's vite; ui makes the e2e port configurable (TACIT_E2E_PORT, no reuse): ui2 5739, lead gates 5749 after it lands.
- Release 3bdf2bc verified (app's install check + lead's tag check); tt pin moved (backup .bak-8174a34); first tt tacit
  after the bump failed once to exec (cli reopened, 30 min). qa: final walkthrough on 3bdf2bc.
- 23:1xZ: app 45fa8e7 as 13baa96, robot stretch 77d4d70 as a446617; app and robot cards done. Main a446617: backend
  219+4s, contract 83, sim 172+6s. Open cards: ui (webcam, Watch, e2e port), cli (30 min), qa (final walkthrough).
- 23:2xZ: ui slice 5 (d35021c) as e4e9ea8; ui and cli (tool-install-lock 465c918) done. All cards done but qa.
- Phase 4 now: backup bundle, history cleanup (DECISIONS 24), final release + tt pin, qa final walkthrough, docs, DONE.
  Rewrite plan (after qa says 'paused at <sha>'): bundle --all to ~/tacit-backup-*.bundle + verify; record tip trees
  of main and v2/*; uvx git-filter-repo --path .orchestration/v2/evidence/qa/regress/20261130T172526Z/ --invert-paths
  --force; re-add origin (https://github.com/jashansinghTT/tacit.git, never push); compare tip trees (must match);
  reflog expire + gc; sizes before/after; worktrees clean. Target: 1932 blobs, 76.9 MB on disk; pack 514 MB before.
- 23:4xZ: app D40 (82f0b59) as 900e5eb, robot redeploy (f4f35bd) as 8b11a3b; both done; main backend 222+4s, contract 83.
- qa paused at d4ee681 (23:34Z). Reopened 23:34Z, 30 min each: app (D40 + old interrupted log), robot (redeploy race), ui2
  (About credits/notices, version case, Settings height, SOP 70ch). Then rewrite -> final release -> pin -> qa final pass (pw/final/).
- Next state commit: qa content/runs/review, ui slice3 screenshots (at its review).

## Blockers
None.

## For the lead

## Needs the user
- Push the tt-cli firmware-test fix branch; GR00T's bundle hangs on this box (publisher); LLM bundle
  healthcheck port; no Tacit push before the Phase 4 history cleanup. In STATUS "Needs you".
