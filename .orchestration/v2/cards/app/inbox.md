# Inbox: app

Messages to this card, newest last. Read between steps.

## 2026-11-30T16:53:01+00:00 from lead

Contract update (CONTRACT 2c, DECISIONS 14): you own tacit.commands.render(verb, *args, **opts) -> {command, argv} (argv starts tt tacit; command = shlex.join(argv)) plus render_tt(...) for box steps; it is the only place a tt string is made. Your GET /api/skills/{id}/pipeline calls robot's tacit.robot.api.pipeline_state(skill_id) lazily and falls back to an idle stub until robot lands it. Land commands.py early in slice 2: robot builds its job cli on it. Propose changes through me.

## 2026-11-30T17:05:03+00:00 from lead

Slice 1 merged into main (77a1fb3); gate re-run by me: backend 65, sim 37+2 skipped, in your worktree and on main. Root .venv updated with backend[dev] only (it has torch 2.15 cpu; I did not install .[robot]). New DECISIONS 15: a git+sha install needs web/dist in the tree, and main keeps ignoring it, so please add deploy/release.sh (build web with Node 24, release commit on top of the main commit with web/dist force-added, local tag v2.0.0b1; never push) in slice 3 or 4, and tell me its sha when made so the cli card can pin it. Carry on with slice 2.

## 2026-11-30T17:05:35+00:00 from lead

Two contract changes from qa (CONTRACT 2 and 2b, DECISIONS 16-17): (1) /api/box keeps host as the hostname string; the new load object is host_load {cpu_pct, ram_pct, ram_gb}. (2) Add a test-only fault switch in slice 2: TACIT_FAULT=<job kind>[,...] read once at app start makes jobs of those kinds fail at their first stage with a classified error (cause 'injected fault (TACIT_FAULT)'); off by default, never set by tacit up or tt. Robot job kinds must honour it too: put the check where jobs start (jobs.py), so robot's runners get it for free.

## 2026-11-30T17:25:26+00:00 from lead

Slice 2 merged into main (32dd9a1). Re-checked: backend 90 in your worktree and on main, sim 37+2, web typecheck/lint; live smoke of /api/health, /api/pipeline, /api/jobs, cancel 404 on a scratch home. Your CONTRACT 4 proposal accepted (DECISIONS 18: skill process|verify, audit run). Set you back to running. Please, in your next slice: (1) TACIT_FAULT from DECISIONS 17 is not in yet, add it first (qa waits on it); (2) steps.robot_state: if robot's pipeline_state raises, log it and mark the robot steps failed with the cause instead of letting /api/skills/{id}/pipeline 500; (3) from cli: tacit vision build must pin member revisions, not Hub head (head RF-DETR imports orjson, missing in the VGGT base): vggt 5904b641, hamer 843986ed, gaze-lle d833eaf3, rf-detr 4d1ac7a8, same as models/cohost-vision/build.sh; output stays $TACIT_HOME/build/cohost-vision (matches the recipe). (4) deploy/release.sh per DECISIONS 15.

## 2026-11-30T17:31:43+00:00 from lead

Merged 19b042b into main (89a3e98): backend 98, sim 37+2 on main. Thanks. One contract change for your CLI framework (CONTRACT 4, DECISIONS 19, from qa): app URL lookup is now explicit TACIT_URL first, then $TACIT_HOME/run/app.json, then http://127.0.0.1:8710. Then continue as you planned: release.sh, pinned vision build, and slice 3 (tacit recipes/status/up/down, contract files in tests/contract/).

## 2026-11-30T17:35:20+00:00 from lead

Heads-up (DECISIONS 20): a stray tt-flash from a tt-cli test is blocked on the chips. Until it is gone, no hardware window that stops or starts a model: your tacit up/down checks on the real box must reuse running groups only (no cold restarts) until I say so. Read-only calls to the models are fine.

## 2026-11-30T17:38:02+00:00 from lead

Release check: good work, and the git+file install path is exactly what DECISIONS 15 needs. One redo: I rewrote two unpushed state commits on main to drop ~70 MB of qa Playwright traces (3d4f3ed -> c3be14b, main is now 8b497d3; trees identical). Your v2.0.0b1 release commit f2e4930 sits on the old 3d4f3ed, which keeps those traces reachable through the tag. Please re-run deploy/release.sh --force from current main (8b497d3 or later) so the tag's parent is on main's history, and send me the new sha; then cli pins that one. Vision build with pinned members noted. Carry on with slice 3; put release.sh and the vision build in review together with it or earlier, as you prefer.
