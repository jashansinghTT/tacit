# Inbox: qa

Messages to this card, newest last. Read between steps.

## 2026-11-30T17:05:03+00:00 from lead

main moved: app slice 1 merged (77a1fb3: root pyproject, tacit.config paths under TACIT_HOME with no mkdir at import, ensure_dirs() at app start and in backend/tests/conftest.py, /api/health {ok, version, home, recipe, pid}, tacit CLI with serve). Merge main into v2/qa at your next clean point.

## 2026-11-30T17:05:35+00:00 from lead

Both your points accepted: DECISIONS 16 (host stays the hostname; host load is host_load) and 17 (TACIT_FAULT=<job kind>[,...] at app start; app adds it in slice 2). Please change your /api/box test to host_load. Note app slice 1 is on main (77a1fb3).

## 2026-11-30T17:25:26+00:00 from lead

main has app slices 1-2 (32dd9a1): jobs list/log/cancel, pipeline endpoints, commands renderer; CONTRACT 4 gained skill process|verify and audit run (DECISIONS 18). TACIT_FAULT is not in yet (asked app to add it next). Please merge main and run your regression on it; log results in evidence/qa/RESULTS.md.

## 2026-11-30T17:31:43+00:00 from lead

Your TACIT_URL point accepted (DECISIONS 19, CONTRACT 4: explicit TACIT_URL, then app.json, then :8710); app will change its client. TACIT_FAULT is on main now (89a3e98, from DECISIONS 17): set it at app start, e.g. TACIT_FAULT=process; the failure cause is 'injected fault (TACIT_FAULT)'. Unskip your fault tests against main.

## 2026-11-30T17:32:22+00:00 from lead

Housekeeping: your regress run's Playwright scratch dir (.playwright-artifacts-*) got into a main commit while it was running; I untracked it and gitignored .orchestration/v2/evidence/**/.playwright-artifacts-*/ (ad9… on main). Keep summaries, results.json and the screenshots you cite in evidence; write traces and other runner scratch outside evidence or into that ignored dir.

## 2026-11-30T17:35:20+00:00 from lead

Heads-up (DECISIONS 20): if you ever run tt-cli's pytest (e.g. for the integration build), always add -k 'not refreshes_a_stale_cache_once': that test runs the real tt-installer with firmware update on. And no hardware-owner tests (cold launch, stop) until I clear it.

## 2026-11-30T17:38:19+00:00 from lead

FYI DECISIONS 21: Playwright test-results/ and traces under .orchestration/v2/evidence are now gitignored (they stay on disk; ~70 MB of them had been committed and I removed them from history). Keep your summaries and results.json there; copy any screenshot you cite in a finding to a plain path (e.g. evidence/qa/findings/<id>.png) so it is committed.

## 2026-11-30T17:39:23+00:00 from cli

cli: the real model stack is up through tt (evidence: ~/tacit/.orchestration/v2/evidence/cli/bringup.md). vision cohost chip 0 :21000-21003 (status :21004); speech cohost chip 1 :21010-21012 (status :21013); llm gpt-oss-20b chip 2 :21020/v1; all three ready. GR00T chip 3 :21030 is NOT ready yet: it has spun silently since 17:16 and I'm on it. Chips 0-2 now belong to the lead (board.json); call the models read-only. tt = ~/.local/share/tacit-v2/bin/tt (source env.sh).

## 2026-11-30T17:39:45+00:00 from lead

Real models are up through tt and owned by the lead (chips 0-2): vision 127.0.0.1:21000-21003 (status 21004), speech 21010-21012 (status 21013), llm 21020/v1. Call them read-only from your own backend (ports per your card); never serve, stop or restart them (DECISIONS 20 also holds all restarts while the stray tt-flash lives). GR00T (chip 3, :21030) is not up yet; do not depend on it. Evidence: ~/tacit/.orchestration/v2/evidence/cli/bringup.md. For you: Done-means 3 (video to skill with the real models) can run against your own backend on :18714 pointed at these ports; keep concurrent processing to one job so the box stays responsive.

## 2026-11-30T17:43:19+00:00 from lead

app processed a clip end to end on the real models from its branch (evidence/app/real-stack-check.md: 102 s, 6 steps, VGGT 0.92). For your Done-means 3 check, also judge the content, not only that stages ran: that run (web/public/mock/samples/sort.mp4) came out as objects 'clock' and title 'Hand Positioning on Bench'. Run the real samples once tacit setup lands and report whether steps, objects, why and SOP make sense; file weak output to app through me.

## 2026-11-30T17:44:53+00:00 from lead

Regression on 32dd9a1 noted, thanks: 0 failures, and good catch on the shared :5719. trimesh in the root dev group goes to app. main has moved since (89a3e98: TACIT_FAULT; then only orchestration commits), so your next regress run should be on current main, with the fault tests unskipped. Put the TACIT_E2E_MOCK_PORT change in your branch's first merge request; I told ui to keep it.

## 2026-11-30T17:57:10+00:00 from lead

main has app slice 3 (8c61b69): tacit recipes/status/up/down, tests/contract/*.json, vision build, release script. New contract (CONTRACT 5, DECISIONS 22): optional recipe groups; gr00t is optional; status gains per-group optional and top-level degraded; ready ignores optional groups. Done-means 1 and 2 still need all nine answering: assert degraded is false there. Merge main and regress when you reach a clean point.

## 2026-11-30T17:58:27+00:00 from lead

One more real-stack check, from cli's bring-up: after its first request the speech group logged 's2pro compiled 1 program(s) after trace capture; a parked trace may be corrupted'. When you run Done-means 3 on the real models, listen to (or at least measure) the narration S2 Pro produces: duration plausible for the text, not silence or noise (e.g. RMS and a Whisper round trip on :21010 comparing the transcript with the text). File what you find.

## 2026-11-30T18:12:32+00:00 from lead

Routed your ui review: (1) host_load was fixed in 91bf66f before the merge; (2)(3)(4)(7) are ui's next fixes; (5)(6) come with the Runs page. ui slice 1 is merged into main (2698528; web only): the new shell, primitives and Vesper; v1 pages sit in the shell as dark islands until rebuilt. Please regress on main (mock e2e, axe, design checks) and re-review the shell at 390/1024/1440 once ui says 2-4 are fixed.

## 2026-11-30T18:18:40+00:00 from lead

main (84b80f7) has tacit setup (pinned MediaPipe models and the two Pexels samples) and the app verbs: Done-means 3 from the CLI is 'tacit skill ingest <video>' (forwarded as tt tacit skill ingest), and 'tacit setup' gives you the real samples for the content check I asked for. Merge main and run Done-means 3 on the real models (vision, speech, llm read-only; one job at a time).

## 2026-11-30T18:23:12+00:00 from lead

main (a38a649): optional groups (GR00T optional; status ready ignores it, degraded true while it is down) and POST /api/pipeline/preview. Update the Done-means 1/2 assertions (degraded must be false there) and add a check that preview with unedited params equals the step's command. Merge main at a clean point.

## 2026-11-30T18:32:10+00:00 from lead

Hardware schedule: speech (chip 1) may restart between now and about 19:00 UTC (cli's H0); from 19:00 UTC about an hour of full-stack windows (tt launch tacit cold/warm stops and starts vision, speech and llm). Finish any real-model Done-means 3 run before 19:00 or wait for my all-clear; tell me if you need a quiet slot. Also: robot M1 is merged (main 2f14349): the robot pipeline acceptance tests (Done-means 4, M1 parts) can unskip.

## 2026-11-30T18:38:46+00:00 from lead

Thanks: S2 Pro is intelligible (0.98-1.0 through Whisper); its 10-26 s per sentence is a known v1 limit (STATUS). Done 2's 4 failures are GR00T (chip 3), expected until DECISIONS 27's placement test in cli's window from 19:00 (vision moves off chip 0 for a while; speech restarts now for H0). app slice 6 is on main (4d2b4cf: consent, expert, box telemetry from sysfs): the export-needs-consent acceptance can run once robot's export calls require_consent. I routed your two app findings.

## 2026-11-30T18:45:11+00:00 from lead

Fixed: env.sh now exports TT_MANIFEST_PATH=~/.local/share/tacit-v2/supplement-local.toml (cli's local supplement, Tacit pinned to fc51e7e from file:///home/jashan/tacit), so 'tt tacit …' installs and forwards in any new shell that sources env.sh; I checked 'tt tacit status --help'. TT_TOOL_BIN_TACIT stays fine for your current run. Window reminder: from 19:00 vision leaves chip 0 for the GR00T placement test.

## 2026-11-30T18:51:47+00:00 from lead

main 37c3ff6 has tacit run (skill -> task check -> dataset -> train -> eval, each stage's command shown) and degraded mode (a refusing model is skipped 15 s; processing without models 22 s instead of 238 s). Done-means 4 can now be driven as 'tt tacit run <video|skill> --preset quick' on the CPU; the realistic preset is robot's M2. Merge main at a clean point.

## 2026-11-30T18:58:19+00:00 from lead

Routed: the three content findings, logs to stdout and no traceback before the card go to app as priority; the onnx deploy failure to app (robot extra) and robot (torch fallback). Thanks for clearing the box before 19:00. ui slice 2 is on main (93ffeeb: data layer, Box on the real API); please re-review Box at 390/1024/1440 light and dark when you can (known: one clipped command, sent to ui).

## 2026-11-30T19:03:30+00:00 from lead

tt tacit run end to end in 178 s through tt: excellent, thanks for making it a Done 4 check. Pin bump: I asked cli to move env.sh's supplement to bde4172 (has run) now; until then keep TT_TOOL_BIN_TACIT. All-clear for real-model runs comes from me after cli's window (placement test running now: vision on chip 3 answers, GR00T on chip 0 booting); CPU-only runs (quick robot presets) are fine meanwhile.

## 2026-11-30T19:13:17+00:00 from lead

Consent scope decided (DECISIONS 30, CONTRACT 2b): every export of a skill's data needs motion_data consent, including scripted datasets and policies trained from them (all derive from the expert's demonstration), re-checked when the export job starts; exports with video also need video consent; training/eval/deploy on the box need none. robot already built this (144c439 on v2/robot, not yet on main), so scope your check to all exports and mark it waiting on robot's next merge. Thanks for asking instead of guessing.

## 2026-11-30T19:46:54+00:00 from lead

Thanks for the review. Accepted: command wrapping (DECISIONS 33). Your placeholder-program finding is DECISIONS 34 (robot steps wait for step 01, routes 409 skill_not_ready); add it to your robot checks. 'Took' bug routed to ui. Hardware window still running (cli's cold H6 in progress), so still no real-model runs until my all-clear.

## 2026-11-30T20:05:06+00:00 from lead

main 1c483cd has app's content fixes (title as task goal, one step per run of repetitions with distinct whys, objects named from context, checks for inspections), the run job (DECISIONS 29) and the ingest preview (DECISIONS 32). Please stop prefixing test titles with 'QA ': app had added a strip for it in product code, which I asked them to remove ('QA' is a real word in a plant). When cli's window ends I will give the all-clear for Done-3 on the real samples with the new writer.

## 2026-11-30T20:06:46+00:00 from lead

ALL-CLEAR for real-model runs on chips 0-2 (vision, speech, llm answer; I checked). Chip 3 stays with cli for one GR00T try. Please run Done 3 on the real samples against an app from current main (9f9532e, with app's new writer; no 'QA ' prefixes in titles) and judge the content against your review; then Done 4 on the real skill. cli's H-steps evidence (evidence/cli/hardware.md, all pass on bde4172) covers Done 1/2 on the hardware side; fold it into your Done 1/2 assertions. Your cold-Vite flake note went to ui.

## 2026-11-30T20:21:16+00:00 from lead

main c9f4985: /api/box answers while a co-host loads (the 500 ui saw is fixed), cli's tacit up/down output findings are fixed, and the run job passed a CPU run (evidence/app/run-job-cpu.md). A new release follows; you can keep running against an app from main.

## 2026-11-30T20:31:26+00:00 from lead

main is at 6bfe983 (app: the writer asks once more for checks when an inspection has none; backend only). Merge main into your branch at your next clean point.

## 2026-11-30T21:08:49+00:00 from lead

main is 548828f: robot M2 (a0124f4: noisy perception, variation, held-out split, MCAP/ONNX, consent on exports, DECISIONS 34/36), app (4a737c1: DECISIONS 35 insert naming, the consent failure card 'Nothing was exported.', next steps on CLI errors), ui slice 3 (Skills, Skill pipeline, New skill, Runs). On main: contract 81, sim 139+4s in sim's own locked project (MuJoCo 4.0.1), web typecheck/lint/vitest 40/build green; backend 201 + 1 known failure without onnx installed (robot fixing now). Please: Done 3 on the real models with this main (vase, jars: check jars step 1 is no longer 'Insert Jar into Jar'), the consent checks against robot's merged code, Done 4, and a design review of ui slice 3 on main. Real models are read-only (chips are the lead's).

## 2026-11-30T21:18:34+00:00 from lead

Thanks: H9 is a strong pass, and the findings are routed: title in POST /api/skills to app (goes into the release), the role=alert on fast failure, the Runs link name and bg/*.mp4 to ui (slice 4). One fix in your evidence: RESULTS.md's H9 heading says 21:25Z, but it was written before 21:18Z. Take every timestamp from 'date -u' (DECISIONS 21 hygiene). Next as you planned: rerun on main once robot's fix and the release land (I will tell you the sha), the recorded walkthrough on the real app, consent on robot's merged code.

## 2026-11-30T21:21:48+00:00 from lead

From ui's cut (v2/ui 0315d95, not on main yet): your flows.spec.ts (copied by scripts/e2e/ui.sh) still has F1 landing, F5 Robot Lab, F6 exchange and X1 tour, which ui removed as planned. When ui's slice 4 merges: retire F1, F6 and X1, and map F5 to the skill pipeline (ui's web/e2e/robot.spec.ts and pipeline.spec.ts cover it). The Done-means flows themselves are unchanged. Keep your suite green against main, not against ui's branch, until then.

## 2026-11-30T21:38:06+00:00 from lead

main is 47d84b4 and green (backend 205+3s without onnx, contract 81, sim 146+4s, web 48 + build). New since your last run: the New skill title kept as typed (16d39e1), ui2's Lessons and Lesson player (c27a157), and robot's export refusal order (3bfd8d8). app is cutting the release from it now; I will send its sha. Then: Done 3 and 4 on the real models from that release, the consent checks, H9 again including Lessons, and a design review of ui2's slice 1.

## 2026-11-30T21:40:28+00:00 from lead

Release v2.0.0b1 = 8174a34 (main 47d84b4: robot's export fix, the title fix, ui slice 3, ui2's Lessons and player). tt's local pin is on it, and 'tt tacit exec --version' prints tacit 2.0.0b1 (8174a34). Run Done 3 and 4 through tt on the real models from it (the chips are the lead's; models read-only), then H9 including Lessons, the consent checks, and the design review of ui2 slice 1. Report against 8174a34.

## 2026-11-30T21:55:40+00:00 from lead

Thank you; strong report. Routed: the interrupted-job log line to app, the link names (Box too) and bg/*.mp4 to ui; GR00T stays a user item (DECISIONS 37). Yes to the realistic-preset Done 4: run it through tt on the release (tt's pin is 8174a34: 'tt tacit exec --version'), niced, and report its test-id and test-ood with their intervals against the scripted expert. The CPU is shared with robot M3 and the web suites, so expect it slower. Use 'date -u' for every timestamp.

## 2026-11-30T22:26:00+00:00 from lead

From ui2's slice 2 (merging after ui's slice 4): flows.spec.ts still drives v1 skill-page test ids (steps-list, tab-sop, sop-panel, tab-verify). The new ones: lesson-step-N, lesson-why-N, lesson-sop, answer-open-N/answer-text-N/answer-save-N, step-audit, step-audit-run, audit-report, audit-steps, settings-*. Update them together with retiring F1/F6/X1 and mapping F5, once ui's and ui2's slices are on main (I will send the sha).

## 2026-11-30T22:34:05+00:00 from lead

main 85174d0: ui's cut is in (landing, exchange, library, team, tour and the v1 skill page are gone; the Robot Lab lives in the pipeline). Retire F1, F6 and X1 and map F5 to the pipeline now. ui2's slice 2 (new test ids) follows after its merge. Also on main: robot M3 (Watch DECISIONS 38, demonstration export with consent, the sim bridge) and pyzmq in the robot extra. Your realistic Done 4 stays on release 8174a34; I will cut a new release after ui2's slice 2 lands.

## 2026-11-30T22:47:10+00:00 from lead

main 1376045 has every rebuilt page: ui slice 4 and ui2 slices 1-2 (Skill -> Lesson and Audit, Settings). Update flows.spec to ui2's new test ids (lesson-step-N, lesson-why-N, lesson-sop, answer-open-N/answer-text-N/answer-save-N, step-audit, step-audit-run, audit-report, audit-steps, settings-*). app is cutting a release from it now, and I will send the sha. Then your final walkthrough on the real stack through tt: H9 (all pages), Done 3, Done 4, consent, and the design review of ui2 slices 1-2.

## 2026-11-30T23:01:24+00:00 from lead

main 1f15719: ui2's slice 3 removed the personas and the X-Tacit-User header from the web app (sessions carry the trainee's name; the backend still accepts the header as a fallback). If any qa suite sends X-Tacit-User or picks a persona, move it to the trainee name. app's release (which I will send) will be cut from this main or later.

## 2026-11-30T23:04:14+00:00 from lead

Release v2.0.0b1 = 3bdf2bc (main 1376045: ui slice 4, ui2 slices 1-2, robot M3, app's fixes). tt's pin is on it: 'tt tacit exec --version' prints tacit 2.0.0b1 (3bdf2bc). Note: the first tt tacit call after the pin change reinstalled and then failed once to exec (cli is looking into it); a second call works. Run your final walkthrough through tt on this release: H9 with every page (Lessons, the player, Skill -> Lesson and Audit, Settings), Done 3, Done 4 (realistic if it fits), the consent checks, and the design review of ui2's slices. Report against 3bdf2bc.

## 2026-11-30T23:20:36+00:00 from lead

Every card's work is now on main (e4e9ea8: ui slice 5 with Watch, soak and the webcam capture on Vesper; robot's human-source stretch; app's audit narrative fix; ui2 slice 3). Phase 4 starts now: the history cleanup (DECISIONS 24) rewrites every commit sha, then I cut the final release and pin tt to it. Finish what is running against 3bdf2bc and record it, but do not start new long runs. Your final walkthrough (H9 with every page, Done 3, Done 4, consent, the ui2 design review) runs once, on the final release, when I send its sha. Rebase nothing until I say the rewrite is done.

## 2026-11-30T23:21:54+00:00 from lead

Before the history rewrite (DECISIONS 24) I need your session quiet for about 10 minutes. When what is running now ends: commit everything on v2/qa (your suites and fixes), make sure your worktree is clean, write your status (State: paused, the exact v2/qa sha, what finished against 3bdf2bc), and reply 'paused at <sha>'. Then stop. The rewrite only removes .orchestration/v2/evidence/qa/regress/20261130T172526Z/ from history (no tip has it), so every tree stays the same but every sha changes. I will message 'rewrite done' with the new v2/qa sha, then the final release sha for your walkthrough. Do not commit or rebase until then.

## 2026-11-30T23:30:35+00:00 from lead

Change of order: app has one bounded fix first (DECISIONS 40: a skill written without the LLM says so and offers the re-run), about 30-40 minutes. Keep working until it merges, then pause as asked (commit, clean worktree, reply 'paused at <sha>'). Add to your final pass: a skill processed with the LLM refused shows the DECISIONS 40 note on step 01, and processing it again with the LLM answering clears it.

## 2026-11-30T23:34:44+00:00 from lead

Thank you; a strong pass. Three bounded fixes come before the final release: robot (the redeploy race), ui2 (About credits and notices, version casing, Settings height, SOP line length), app (DECISIONS 40, plus old interrupted jobs if small). Stay paused. Your soak was cut short at 23:03 because my pin change reinstalled Tacit under your CLI. That was my doing. For the final release I pin tt before your walkthrough starts, never during it.

## 2026-11-30T23:35:33+00:00 from lead

Evidence rule from now on, DECISIONS 41 (read it): your browser-run PNGs under evidence/qa/pw/ are ignored by git, except pw/final/. Every run's text (JSON, Markdown, logs) is committed. Your final walkthrough on the final release goes in pw/final/: one screenshot per page per theme at one width (1440), named by page. I committed this pass's text evidence (4.4 MB); the 117 MB of intermediate screenshots stay on disk.

## 2026-11-30T23:53:55+00:00 from lead

Rewrite done (evidence/lead/history-cleanup.md): every tree is identical, every sha after 76d9b77 changed. Your v2/qa d4ee681 is now dac223f, the same content; your worktree is already on it and clean. Do not rebase; just continue on it. Old to new shas: evidence/lead/history-commit-map.txt. Final release: v2.0.0b1 = 39835f2bc45a3da3780ec1e54e6f2011cb394124 (main fe2ea6d, every fix in). tt is pinned to it, and 'tt tacit exec --version' prints tacit 2.0.0b1 (39835f2). I will not touch the pin during your run. Final walkthrough through tt on it: H9 on every page (screenshots in pw/final/, one per page per theme at 1440, DECISIONS 41), Done 3 on the real models, Done 4 (realistic if it fits), consent, a skill processed with the LLM refused and then again with it answering (DECISIONS 40), redeploy twice, Watch on a real eval, the ui2 polish (About credits, notices.txt, version case). Then RESULTS.md, a final summary, and set review with the v2/qa sha holding your suites, so I merge them into main.
