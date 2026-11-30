# Status: app
State: running
Updated: 2026-11-30T17:42:49+00:00

## Works
- Merged into main: slice 1 (77a1fb3), slice 2 (32dd9a1), TACIT_FAULT + robot-state guard (89a3e98).
- On v2/app, ready to merge at **37480f2** (3 commits on main 19b042b-era): tt-style CLI output + tt-model
  resolution; `tacit vision build` from the pinned members (reproduced image 003ea810f61d on the box);
  deploy/release.sh. Evidence: evidence/app/vision-build.md, evidence/app/release.md.
- **Release redone from current main (lead 17:38): v2.0.0b1 = cbc18b41d9f03a879f71390f0f8fc64641d41aca**
  (parent main 46a941a; tag moved with --force, local only; f2e4930 no longer tagged). git+file install of that
  sha prints `tacit 2.0.0b1 (cbc18b4)`. Sent to the lead.
- cli's message (stack up, 17:39): checked my v2/app backend against the real stack, read-only (scratch home,
  port 18711): /api/box 8 of 9 healthy (GR00T not answering), /api/pipeline serve steps vision/speech/llm
  `done` "N of N answering", gr00t `idle`; rendered `tt serve` commands match cli's bring-up commands
  (they add `-y`); live container names equal the recipe's derived names (D9). A real processing job
  (sort.mp4, 38 s) went through every stage on the real models in 102 s: 6 steps, VGGT check verified 0.92,
  34 clean log lines, skill step `done`. Evidence: evidence/app/real-stack-check.md.
- Tests: backend 104 passed, sim 37 passed + 2 skipped.

## Next
- Slice 3: `tacit recipes --json`, `tacit status --json` (board: container by name + devices label, health,
  cohost status port → ready/booting/absent/blocked), `tacit up` (reuses running groups; DECISIONS 20: on the
  box only reuse, no cold restarts until the lead says so), `tacit down [--keep-models]`; contract fixtures
  tests/contract/{recipes,status_up,status_down}.json. Use board states in /api/pipeline serve steps too
  (gr00t's container is up but not answering → `running`/booting, not `idle`).
- CLI framework for pipeline verbs with the URL order of DECISIONS 19 (TACIT_URL, then run/app.json, then :8710).

## Blockers
None.

## For the lead
- Merge v2/app at 37480f2 when convenient (no API change).

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
