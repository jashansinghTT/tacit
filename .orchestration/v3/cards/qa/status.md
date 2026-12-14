# Status: qa

State: done
Updated: 2026-12-14 20:38 UTC

## Works

- **Final pass on v2.1.0b2 (89faaab): SHIP** (evidence/qa/final-r2/README.md), 20:28-20:37 UTC, the installed tt only
  (no TT_ROBOTICS_*, no TT_TOOL_BIN; U5's scratch home the one exception, so nothing lands in the user's home):
  U1, U3, U4, U5, U6, U7 PASS on the release; U2 and U8 PASS from main (unchanged by the tag). Suites on :8710:
  tests/e2e/v3 57 passed + 3 sim (CPU server :8769, stopped), 8 skipped with reasons; web/e2e/v3 30/30; web/e2e/v2 97
  passed, 25 skipped with reasons. No chip served or stopped. Host-value grep over evidence/qa: 0.
- Slice 4 merged (7aa834e9 as 9bce2929). Round 2 on main: U1-U8 PASS (lead 20:24Z).
- Round 1: done (final pass on v2.1.0b1: SHIP).

## Next

Nothing: round 2 is done (lead 20:38Z read SHIP). Helpers stopped (:8760 app, :8769 CPU server, :5179 preview);
evidence/qa checked: host name 0, the box's address 0, no Playwright traces. handoff.md has the final lines.

## Blockers

None.

## For the lead

Done. Final pass on v2.1.0b2: **SHIP** (evidence/qa/final-r2/README.md). Follow-up in STATUS: R2-F2,
`tt robotics demo run "" --preset quick` (an empty TARGET, as `"$SKILL"` unset gives) prints "Method Not Allowed ·
POST /api/skills//run → 405", exit 1, instead of a usage error naming the missing skill or video (exit 2).

## Needs the user

F8 (gpt-oss image healthcheck on port 8000 while it serves on 21020) is the bundle author's.
