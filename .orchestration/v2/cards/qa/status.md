# Status: qa
State: running
Updated: 2026-11-30T22:37:22+00:00

## Works
- 22:37Z running: the API suite against release 8174a34 (app served by the installed release, niced; CLI through
  tt's own pin, no override): Done 3 ingest, Done 4 at the realistic preset (5-min soak), consent, contract.
  Then H9 on the release app including Lessons.
- 22:34Z Done 4 at the realistic preset on main 548828f: test-id 100/100 [96.3, 100] vs scripted 100/100;
  test-ood 95/100 [88.8, 97.8] vs scripted 98/100 [93.0, 99.4], paired -3 pts, p 0.45; 1,000 episodes (88%
  kept); 3 seeds x 20k steps; 30-min soak 0 errors in 3,287 episodes (RESULTS.md).
- 22:00Z ui2 slice 1 (Lessons, player) reviewed on main 47d84b4: passes (reviews/ui2-47d84b4.md; lessons.qa.ts).
- flows.spec.ts (v1): F1, F6, X1 retired, F5 mapped to the skill pipeline (lead 21:21Z); typechecked and linted,
  not run (its runner scripts/e2e/ui.sh is off-limits; web/e2e/v2 covers the flow).
- 21:43Z on main 548828f (lead's 21:08 asks, all done; RESULTS.md 21:31Z, 21:39Z, 21:43Z):
  Done 3 passes on the real models; jars step 1 no longer "Insert Jar into Jar" (reviews/content-done3.md).
  Consent checks pass on robot's merged gate. Done 4 passes incl. test-ood 7/20 [18.1, 56.7] vs scripted
  20/20 (p 0.0002), MCAP read back, deploy + soak, redeploy now clean. Regression green (backend 203, sim 139,
  web unit 40, mock e2e 80). ui slice 3 design review passes (mock 88, real stack 83; only ui2 fails).
- 21:16Z H9 done: v2/ui@05c4bcd on the real stack (served by my app on the real models): 78 passed in
  light+dark; step commands == API, live log in panels, copy (secure + plain HTTP), New skill upload →
  ready skill on the chips in 46 s, failure cards. Failures left: New skill title recased (app), ui2's
  Lessons/Settings. Findings sent: title not kept, live failure not an alert, Runs link name, bg/*.mp4.
- 20:42Z real models (lead's all-clear 20:06Z), main 6930f5c, through `tt tacit` (RESULTS.md 20:35Z):
  Done 3 **passes** with app's new writer on the real candle jars (expert, consent, distinct steps/whys,
  inspection SOP with checks, narration); content re-review in reviews/content-done3.md. Done 4: 11 passed
  on the new skill incl. deploy + soak; redeploy fails (robot bug). Done 1/2: cli's H-steps folded in
  (test_hardware_plan_on_record passes); live Done 2 fails on GR00T alone (DECISIONS 22/31).
- Test titles no longer use a "QA " prefix (lead); skills tracked by id.
- 20:00Z regression on main 7ca3d76: backend 173/1s, sim 106/6s, web static green, web unit 35, mock e2e
  46 + 1 cold-Vite flake (passes 33/33 on rerun). RESULTS.md.
- 19:46Z ui@97cb67f reviewed (reviews/ui-97cb67f.md): Skills, Skill → Pipeline (with robot results:
  k/n + Wilson, robot-ready on the lower bound, paired, charts with text alternatives) and Runs pass in
  light and dark; findings 5-6 fixed; 1 small finding (running job's "Took"), 1 deviation for DECISIONS
  (commands wrap). Robot finding: unprocessed skills run the robot steps on a placeholder program.
- Consent tripwire now looks for the require_consent call (520a0cb was the contract only; the code is
  robot's 144c439, still on v2/robot).
- 19:21Z consent checks follow DECISIONS 30 (every export of a skill's data needs motion consent; video needs
  video consent; on-box work needs none; re-checked when a queued export starts). On main: "waiting on
  robot's next merge (144c439)". On an app built from v2/robot@97d656b: 5 passed. Policy/skill/video
  exports are 501 today, so those branches are notes until they exist (RESULTS.md 19:21Z).
- 19:12Z, CPU only (lead's 19:03 message: no real-model runs until the all-clear; keep TT_TOOL_BIN_TACIT until
  env.sh's pin moves to bde4172): Done 4 module on the real jars skill 10 passed, incl. the new
  `tt tacit run` check; deploy still fails (no onnx); consent landed but nothing calls require_consent and
  skill exports are 501 (superseded by the 19:21Z line).
- 19:03Z `tt tacit run <skill> --preset quick`: every stage in 178 s with intervals (RESULTS.md). ui@930419d
  re-reviewed: Box passes; earlier findings 1,2,4,7 fixed, 3 withdrawn (my mid-fade shot), 5-6 wait for Runs.
- 18:52Z real-model run through `tt tacit` (RESULTS.md): Done 3 ingest passes on shape (content weak:
  reviews/content-done3.md); Done 4 M1 quick passes task/dataset/train/eval (Wilson + paired)/LeRobot export;
  deploy fails (no onnx); OOD, MCAP, consent, --expert not landed; GR00T eval exit 7 (M3).
- v2/qa @ e7f8eb0 (main 7d3cb14 merged at 9a3038c). Results log:
  evidence/qa/RESULTS.md; rubric: evidence/qa/design-rubric.md; reviews: evidence/qa/reviews/.
- Regression on main b8bd3d4: backend 104/1s, sim 37/2s, web static green, mock e2e 39, web unit 34.
- API acceptance vs QA app (slice 3): 21 passed, 46 skipped (not landed), 4 failed = Done 2, all
  naming the same gap: GR00T on chip 3 not answering (known, DECISIONS 23).
- Failure cards end to end on the fault instance: pass. S2 Pro → Whisper round trip: 6/6 intelligible
  (similarity 0.98-1.0), 10-26 s per sentence (slow, flagged).
- UI: shell review of 513764d (7 findings, sent); step-panel primitives on /_primitives pass all §10
  checks in light and dark (10/10). Pages are still v1 islands; re-reviewed as each lands.
- Suites: tests/e2e/v2 (API/CLI, strict mode), web/e2e/v2 (*.qa.ts incl. primitives.qa.ts),
  tools/regress.sh (logs to evidence, build/traces to ~/.cache/tacit-qa), tools/review-ui.sh.
- QA app: `TACIT_HOME=~/.cache/tacit-qa/home-18714 TACIT_FAULT=process .venv/bin/tacit serve --port 18714`.

## Next
1. On each merge to main: merge into v2/qa, regress.sh, the API suite on my app (real models allowed since
   the lead's 20:06Z all-clear on chips 0-2), and a review of new ui commits with review-ui.sh.
2. Done 4 at the realistic preset (QA_PRESET=realistic: 1,000 episodes, 20k steps x 3 seeds, 100 eps/split),
   long CPU run; then the strict gate run (QA_STRICT=1).
3. After ui2 (Lessons, Settings) reaches main: browser suite on the real app again, then record the
   walkthrough on the real app (walkthrough.qa.ts ready).
4. Final: one-page summary for the user, handoff.md, State: review.
Open gaps outside QA: GR00T down (Done 1/2 need all nine; DECISIONS 22/31, the user's); interrupted-job
log has no error line (app); sidebar link names carry the dot's label first, live failure not an alert (ui);
bg/*.mp4 still in the build (ui, checklist 13); ui2's Lessons and Settings not built yet.

## Blockers
None.

## For the lead
- New findings (20:42Z): robot: redeploying the same run (`tt tacit deploy <run>` twice) stops Tacit's own
  server and then calls port 21031 "in use by something Tacit did not start" (reproduced twice). app: a job
  interrupted by an app restart gets its card but no error line in its log, so `tt tacit logs` does not say
  why it stopped; jars content still has odd verbs ("Insert Jar into Jar") and a program `pick candle jar →
  place candle jar`.
- Test infrastructure (for ui): the mock Vite server sometimes fails a lazy page import on a cold start
  ("Failed to fetch dynamically imported module"), failing one test per run at random in both the smoke
  suite and QA's. A warm-up that visits each lazy route once (globalSetup) would remove it.
- Findings from the real run (details in RESULTS.md 18:52Z and reviews/content-done3.md):
  app: (1) `skill ingest` lacks --expert/--consent (CONTRACT 4); (2) `logs` prints the log on stderr, so
  `tacit logs <job> > f` saves nothing; (3) a failed stage prints the job's Python traceback before its
  card (deploy); (4) Done 3 content: repeated identical whys, the title does not steer the writer,
  detector vocabulary (flowers = "item", jars = "cup"). robot: deploy cannot run from the installed
  distribution: no onnx in the root `robot` extra (policy server exits 1); add it or exit 7 until M2.
- Small app findings (fault run): the failure card's evidence cites a code location, not its log
  line (§10.9 "one line of evidence with its log line"); the error log entry is a whole multi-line
  traceback stored as one log "line".
- Rule for evidence: my runs keep only logs, summaries, results.json and cited screenshots in
  evidence/qa; builds and traces go to ~/.cache/tacit-qa (DECISIONS 21).

## Needs the user
