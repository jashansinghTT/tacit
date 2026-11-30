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
