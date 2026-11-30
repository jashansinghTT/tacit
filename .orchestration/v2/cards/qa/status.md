# Status: qa
State: running
Updated: 2026-11-30T19:12:41+00:00

## Works
- 19:12Z, CPU only (lead's 19:03 message: no real-model runs until the all-clear; keep TT_TOOL_BIN_TACIT until
  env.sh's pin moves to bde4172): Done 4 module on the real jars skill 10 passed, incl. the new
  `tt tacit run` check; deploy still fails (no onnx); consent landed but nothing calls require_consent and
  skill exports are 501 (check rescoped, see For the lead).
- 19:03Z `tt tacit run <skill> --preset quick`: every stage in 178 s with intervals (RESULTS.md). ui@930419d
  re-reviewed: Box passes; earlier findings 1,2,4,7 fixed, 3 withdrawn (my mid-fade shot), 5-6 wait for Runs.
- 18:52Z real-model run through `tt tacit` (RESULTS.md): Done 3 ingest passes on shape (content weak:
  reviews/content-done3.md); Done 4 M1 quick passes task/dataset/train/eval (Wilson + paired)/LeRobot export;
  deploy fails (no onnx); OOD, MCAP, consent, --expert not landed; GR00T eval exit 7 (M3).
- v2/qa @ 647fa34 (main 37c3ff6 merged: app slices, robot M1, ui slice 2, tacit run). Results log:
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
1. Re-review each ui page as it lands (Skills, Skill → Pipeline, Runs, New skill) with review-ui.sh.
2. Regression + API suite on every merge (QA_TACIT_HOME/TT_TOOL_BIN_TACIT as in RESULTS.md).
3. Waiting for the lead's all-clear (cli's placement test is on the chips), then real stack: Done 1 with cli's integration build, Done 2 once GR00T answers,
   Done 4 realistic preset when robot M2 lands, Done 3 content once app fixes the writer.
4. Final evidence: walkthrough video and one-page summary when the UI pages are in.

## Blockers
None.

## For the lead
- Please confirm in DECISIONS (my working reading, used by the check): the consent gate covers exports of a
  person's motion (skill, `--source human`/`mix` datasets); a `scripted` sim dataset holds no one's motion
  and exports without it. Today nothing calls `people.require_consent`, and skill exports are 501 (M2/M3),
  so the gate guards nothing yet; when robot lands skill/human exports they must call it. If you want
  every export gated instead, say so and I flip the check to the dataset export.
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
