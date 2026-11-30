# Status: qa
State: running
Updated: 2026-11-30T23:36:00+00:00

## Works
- 23:35Z still paused (lead 23:34Z: stay paused; robot's redeploy race, ui2's four deviations and app's DECISIONS 40
  land before the final release; tt is pinned before the walkthrough, never during it). Worktree clean at
  v2/qa d4ee681, unchanged.
- 23:36Z read DECISIONS 41 (lead 23:35Z): PNGs under evidence/qa/pw/ are ignored except pw/final/; every run's
  text is committed. My intermediate runs keep their PNGs on disk only.
- 23:34Z paused for the history rewrite (lead 23:21Z) at **v2/qa d4ee6814de7127ba92096fc9e43bbeab2bd739e3**
  (d4ee681); worktree clean (a stray untracked root uv.lock from a 21:19Z uv run moved to
  ~/.cache/tacit-qa/worktree-root-uv.lock). Nothing of mine is running; QA's app on :18714 is idle.
- Finished against release 3bdf2bc (RESULTS.md, last two entries; runs/20261130T231035Z-api):
  - API suite through tt: 64 passed, 7 failed, 2 skipped. Done 3 all pass on the real models. Done 4 realistic:
    846/1,000 kept; 3 seeds x 20k; test-id 99/100 [94.6, 99.8] vs scripted 100/100 (robot-ready); test-ood
    52/100 [42.3, 61.5] vs scripted 99/100, paired -47 pts, p<0.001 (two-move task f5a9be3ddaec; identical
    to 8174a34, so reproducible); consent checks pass; LeRobot v3 and MCAP exports verified; deploy parity
    4.8e-07; 5-min soak 610/616 [97.9, 99.6], 0 errors, p99 0.60 ms.
  - Failures: Done 2 x5 = GR00T absent (the user's item); the failure-card check on one job cut short at 21:31Z
    under an older build (app's open finding); **redeploy fails again** (robot): the second
    `tt tacit deploy <run>` stops the first and then calls port 21031 "in use by something Tacit did not
    start" (passed on 548828f).
  - H9 (pw/release-3bdf2bc-real, 23:05-23:08Z): 90 passed + 3 QA test fixes passing on rerun; Lessons, player,
    Settings. skilltabs.qa.ts (Skill -> Lesson, Audit, Settings) 6/6 on the release and the mock. Design review
    of ui2 slices 1-2: passes with 4 small deviations (reviews/ui2-3bdf2bc.md; rubric updated). F2 passes.
  - Release 8174a34 run recorded too (superseded; soak cut by tt's reinstall for the new pin).
- Earlier: Done 4 realistic on 548828f (one-move task: test-ood 95/100), regression green on 548828f, ui slice 3
  and ui2 slice 1 reviews, consent (DECISIONS 30). Details: evidence/qa/RESULTS.md, reviews/, design-rubric.md.

## Next
1. Wait for the lead's 'rewrite done' with the new v2/qa sha and the final release sha. No commits or rebases
   until then.
1a. Add to the final pass (lead 23:30Z, DECISIONS 40): on my own app only, start it with
   `TACIT_LLM_URL=http://127.0.0.1:<closed port>` (the LLM refuses; no model touched), process a skill, check it
   records `written_without: ["llm"]` and step 01's summary says it was written without the language model with
   the re-run; restart the app normally, `tt tacit skill process <skill>`, check the note is gone. Also recheck
   ui2's fixes (About credits + notices link, version casing, Settings height, SOP width: skilltabs.qa.ts turns
   them from annotations into assertions) and robot's redeploy.
1b. DECISIONS 41 for the final pass: run H9 into pw/final-<sha>-real (its PNGs stay ignored, its JSON is
   committed), then copy one 1440px shot per page per theme into pw/final/{light,dark}/<page>.png (Skills, New
   skill, Skill pipeline, Lesson, Audit, Lessons, Progress, player, Runs, Box, Settings' four tabs, Not found)
   with a small test-only script in v2/qa, and list them in pw/final/README.md. The walkthrough video
   (about 8 MB as recorded) goes in pw/final/ only if a re-encode brings it to 5 MB or less; otherwise it stays
   on disk (recorded with QA_EVIDENCE in ~/.cache, since a .webm under pw/ is not ignored) and the summary
   gives its path.
2. Then on the final release: H9 with skilltabs into evidence (pw/final-<sha>-real), the walkthrough video on
   the real app (walkthrough.qa.ts covers Lesson, Audit, player, Lessons, Settings; rehearsed on the mock),
   recheck an interrupted job's log line on my own app, regress if main moved.
3. SUMMARY.md final, report to the lead, handoff.md, State: review.

## Blockers
None (paused on the lead's request).

## For the lead
- New on 3bdf2bc (robot): redeploying the same run fails again ("Stopping the deployment ... first", then port
  21031 "in use by something Tacit did not start"); deploy_1/deploy_2 in
  runs/20261130T231035Z-api/test_redeploying_the_same_run_restarts_cleanly/.
- test-ood is lower than on 548828f because the ingest now writes a two-move task, not a code regression; the
  policy holds in distribution (99/100) but not on held-out placements (52/100 vs scripted 99/100).
- Deviations to accept (reviews/ui2-3bdf2bc.md): About lists no sample credits and does not link the
  third-party notices (the file exists, not shipped in dist); Box shows no tt-cli version (footer also
  uppercases "b1" to "B1"); Settings grows 31px on Box; SOP runs the 60rem column, not 70ch.
- Open findings with cards: app: an interrupted job's log has no error line (recheck on the release pending);
  ui: sidebar link names read the status dot first; a failure right after Retry is polite, not an alert.
  Fixed on 3bdf2bc: bg/*.mp4 no longer in dist.

## Needs the user
- GR00T N1.7 on chip 3 (Done 1-2): its bundle does not come up on this box; outside the team (DECISIONS 31).
