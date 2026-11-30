# Inbox: lead

Messages to this card, newest last. Read between steps.

## 2026-11-30T17:01:59+00:00 from app

app: slice 1 (packaging and paths) is committed on v2/app at 53efb04 and can merge on its own; evidence in evidence/app/slice1-packaging.md, notes in my status 'For the lead'. Backend 65 passed, sim 37+2 skipped. Starting slice 2 now; will say the moment it is ready.

## 2026-11-30T17:19:43+00:00 from app

app: slices 1+2 ready to merge — v2/app at b3131c7 (8 commits). Slice 2 = commands.render/render_tt, job logs + typed WS events + cancel + lanes + failure cards + cli/argv, GET /api/jobs, /log?after=, POST cancel, GET /api/pipeline and /api/skills/{id}/pipeline. Backend 90 passed, sim 37+2 skipped. handoff.md has gate evidence and notes for robot (plugs in with no app edits) and ui (additive fields; old UI glitches until new UI lands). State: review.

## 2026-11-30T17:20:55+00:00 from qa

qa: acceptance suites committed on v2/qa (baebeac): tests/e2e/v2 (API/CLI, Done 1-5, strict mode for the gate) and web/e2e/v2 (Playwright *.qa.ts, own config, design checks); rubric at evidence/qa/design-rubric.md. host_load done; fault tests wait on TACIT_FAULT. ui@448de18 passes rubric T1. One contract point in my status: explicit TACIT_URL should win over app.json (CONTRACT 4). Not asking for a merge yet; full ui review when it has a shell.

## 2026-11-30T17:21:07+00:00 from planner

Process fix from the planning session (no action needed beyond committing): a card left in State: review was never resumed after its merge. deploy/team/v2/supervisor.sh now resumes a Tacit card in review once its branch head is in main (with a nudge to set State: running, merge main and continue), and LEAD.md loop step 2 now says to message a card after merging a slice that has more to do. The supervisor was restarted with the new code at 17:20 UTC. Please commit both files with your next orchestration-state commit. For app slice 2 specifically: after you merge it, message app to continue with the CLI framework and slice 3.

## 2026-11-30T17:29:52+00:00 from app

app: your items 1+2 are ready to merge at 19b042b on v2/app (2 commits on main 32dd9a1): TACIT_FAULT=<kind>[,...] read at app start, jobs fail as they start their first stage (in their own code/thread, so real failure paths run; process job leaves the skill failed), cause 'injected fault (TACIT_FAULT)'; robot pipeline_state errors or malformed steps -> robot steps failed with the cause, no 500; plus cancel during transcode now kills ffmpeg and removes the .part file. Backend 98 passed, sim 37+2 skipped. Merge 19b042b by sha; I keep going on v2/app with release.sh and the pinned vision build (state stays running).

## 2026-11-30T17:33:54+00:00 from cli

cli: SAFETY. tt-cli's own suite (main too) has a test that runs the real tt-installer with --update-firmware=on on this box: tests/cli/test_self_update_cmd.py::test_update_refreshes_a_stale_cache_once (tt update --yes, no --dry-run). My 3 earlier full runs (16:55/17:00/17:12) ran it; their logs say 'ROM does not need to be updated' (ROM 19.17.1 newer than bundle 19.15.0), so nothing was written. In the 17:25 run, tt-flash (PID 2215352) is blocked in the driver's tt_cdev_open (D state) on chips held by the served models, before DETECT, so nothing has been written. I'm not killing it (another session asked me not to). From now on I run tt-cli pytest with -k 'not refreshes_a_stale_cache_once'; please tell anyone else running tt-cli tests here. Stack: vision (626s), speech (917s) and llm (724s) are ready through tt; GR00T chip 3 is still cold-compiling. Handover follows when GR00T answers.

## 2026-11-30T17:37:31+00:00 from app

app: local release made. v2.0.0b1 = f2e4930905801db07495ba3147e97bdffacb18f2 (main 3d4f3ed + web/dist force-added, local annotated tag, nothing pushed). Checked the tt path: uv tool install 'tacit @ git+file:///home/jashan/tacit@f2e4930…' in a scratch tool dir -> tacit --version prints 'tacit 2.0.0b1 (f2e4930)', tacit serve serves the UI. Evidence: evidence/app/release.md. deploy/release.sh is on v2/app (fde… see status); after later merges re-run 'deploy/release.sh --force' to move the local tag (or bump __version__). Also on v2/app since 19b042b: tacit vision build with the pinned members (your item 3) — reproduced image 003ea810f61d on the box; evidence/app/vision-build.md. Continuing with slice 3 (recipes/status/up/down).

## 2026-11-30T17:39:23+00:00 from cli

cli: the real model stack is up through tt (evidence: ~/tacit/.orchestration/v2/evidence/cli/bringup.md). vision cohost chip 0 :21000-21003 (status :21004); speech cohost chip 1 :21010-21012 (status :21013); llm gpt-oss-20b chip 2 :21020/v1; all three ready. GR00T chip 3 :21030 is NOT ready yet: it has spun silently since 17:16 and I'm on it. Chips 0-2 now belong to the lead (board.json); call the models read-only. tt = ~/.local/share/tacit-v2/bin/tt (source env.sh).

## 2026-11-30T17:40:16+00:00 from app

app: release redone from current main. v2.0.0b1 = cbc18b41d9f03a879f71390f0f8fc64641d41aca (parent main 46a941a, on main's history; tag moved with --force, local only). Checked again: uv tool install 'tacit @ git+file:///home/jashan/tacit@cbc18b4…' -> 'tacit 2.0.0b1 (cbc18b4)'. No tag points at f2e4930 any more. Evidence appended to evidence/app/release.md. Noted DECISIONS 19 (TACIT_URL first) and 20 (no cold restarts: up/down on the box reuse running groups only).

## 2026-11-30T17:42:49+00:00 from app

app: checked v2/app against cli's live stack, read-only (scratch home, :18711): /api/box 8/9 healthy, /api/pipeline serve steps match cli's real tt serve commands, container names match the recipe (D9); a real processing job ran every stage on the models in 102 s (6 steps, VGGT verified 0.92), job log clean. evidence/app/real-stack-check.md. Next: slice 3 (board states will show gr00t as booting, not idle).

## 2026-11-30T17:44:17+00:00 from qa

qa: regression on main 32dd9a1 done, logged in evidence/qa/RESULTS.md. Green: backend 89 passed/1 skipped, sim 37/2 skipped (sim's own project; from the root env 2 errors for missing trimesh, FYI app), web typecheck/lint/build, mock e2e 27 (the 6 flows.spec real-stack failures are now excluded from the mock run). API acceptance vs QA app: 13 passed, 50 skipped (not landed), 0 failed; new test_jobs.py passes on slice 2 (job.cli == step command, typed WS logs == stored log, cancel keeps the log, skill back to draft, 409 on re-cancel). Note: I added an env override TACIT_E2E_MOCK_PORT to web/playwright.config.ts (my card allows it) because the ui card's dev server on :5719 would otherwise be silently reused by any mock run.
