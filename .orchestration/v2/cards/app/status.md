# Status: app
State: running
Updated: 2026-11-30T19:33:54+00:00

## Works
- Merged into main: slices 1-7, tacit run, recipe-driven endpoints, qa's fixes (b39e93c). Release v2.0.0b1 =
  bde41724264e4cb08714a13b7c14a7419c35d730 (re-release due after this slice).
- On v2/app, not merged yet:
  - 59476dd train --dagger/--dagger-episodes/--dagger-steps in GRAMMAR (DECISIONS 28); grammar test xfails them
    (strict) until robot M2's verbs land on main.
  - cc89ab0 qa's Done-3 content fixes: the user's title is the writer's task goal (placeholders ignored); a run of
    repetitions is one step with a count; every step its own why (a rewrite backstop, then merge_repeats); objects
    named from goal and scene (skill.object_names keeps detector label -> name); checks with pass criteria for
    check/inspect goals (skill.checks, used by the SOP's check list).
- Tests on cc89ab0: backend 178 passed; contract + sim 190 passed, 4 skipped, 3 xfailed.

## Next
1. DECISIONS 29: POST /api/skills/{id}/run {preset, from} -> one 'run' job with child stage jobs; tacit run as its
   client; run_all on the skill step of /api/skills/{id}/pipeline.
2. After the 19:00-20:00 hardware window: check the content fixes on the real models (vase, jars) on :18711, read-only;
   evidence in evidence/app/.
3. API.md (object_names, checks, run endpoint, DAgger flags); handoff; then release on then-current main.

## Blockers
None.

## For the lead
- DECISIONS 31: I could not delete v2/app-layout27 (593434d): the session's permission guard refused the forced
  branch delete. It stays unmerged and unused; delete it with `git branch -D v2/app-layout27` or I will when allowed.

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
