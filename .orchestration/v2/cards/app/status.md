# Status: app
State: review
Updated: 2026-11-30T23:34:49+00:00

## Works
- The card was done (23:11Z); reopened for DECISIONS 40 (23:30Z, 30-minute box).
- Ready to merge: v2/app at 82f0b59 (one commit on main 265ac8c; the worktree equals it): when the writer falls back to
  the drafts, the skill records written_without: ["llm"] (GET /api/skills/{id} always has the field, [] otherwise),
  and the skill step's summary is "Written without the language model (it did not answer): the steps are the
  timeline's drafts and the title is a placeholder. Run step 01 again when the model answers."; a later good run
  clears it; nothing rewrites at startup. Test: LLM refused -> flag + summary; answering again -> cleared, summary
  normal. API.md. backend 223 passed + 1 skipped; contract + sim 247 passed, 9 skipped; ruff clean.
- Not flagged on purpose: a run whose steps were written but whose SOP/quiz call failed (the steps are real; the quiz is
  refilled later). The live sk_6c666232 predates the flag and was not touched.

## Next
- Waiting for the lead: merge 82f0b59.

## For the lead
- ui's mock web/src/lib/mock/pipeline2.ts:102 still says "LeRobot, GR00T, MCAP or ONNX" (ui's file; the live page
  reads the API's text).

## Known weak spots
- Checks may go beyond the clip ("lid fits snugly"); jars step 3 title says bottle where the instruction says jar; a
  why may say more than the clip shows. An insert whose held item is in view usually becomes a "handle" of that item
  (the contact goes to the nearer object): perception tuning, not done.

## Blockers
None.

## For the lead
- An untracked uv.lock appeared in my worktree at 20:26 (not committed; main does not track it).

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
