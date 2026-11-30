# Status: app
State: running
Updated: 2026-11-30T19:56:37+00:00

## Works
- Merged into main: slices 1-7, tacit run, recipe-driven endpoints, qa's fixes (b39e93c). Release v2.0.0b1 =
  bde41724264e4cb08714a13b7c14a7419c35d730 (re-release due after this slice).
- On v2/app, not merged yet (5 commits on b39e93c):
  - 59476dd train --dagger/--dagger-episodes/--dagger-steps in GRAMMAR (DECISIONS 28); xfail (strict) until robot M2.
  - cc89ab0 qa's Done-3 content fixes: title = task goal; repetitions = one step with a count; distinct whys
    (rewrite backstop, then merge_repeats); objects named from goal/scene (skill.object_names); checks for
    check/inspect goals (skill.checks, in the SOP).
  - d65eb9f DECISIONS 29: POST /api/skills/{id}/run {preset, from} -> one 'run' job, each step a child job via
    the step's own route (in process); stages carry child job_id/cli; one log; failure card resumes with --from;
    cancel propagates; 409 busy/not_ready. tacit run = client (upload, start, follow; --from, --detach).
    Skill step carries run_all (from = first step not done).
  - 24faa89 DECISIONS 32: preview key 'ingest' (sample path, upload name, live -> null + note).
  - f93d5bc API.md for all of the above.
- Tests on f93d5bc: backend 187 passed; contract + sim 194 passed, 4 skipped, 3 xfailed. ruff clean.

## Next
- In review: v2/app at f93d5bc (handoff.md). After your all-clear on the chips: the content fixes on the real models
  (vase, jars; :18711, read-only) and a quick-preset CPU run of the run job; evidence in evidence/app/.
- After the merge: release on then-current main, verify, send the sha.

## Blockers
None.

## For the lead
- DECISIONS 31: I could not delete v2/app-layout27 (593434d): the session's permission guard refused the forced
  branch delete. It stays unmerged and unused; delete it with `git branch -D v2/app-layout27` or I will when allowed.
- ui: run_all and POST /api/skills/{id}/run are on v2/app (shape per CONTRACT 2); the run job's stages carry job_id.

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
