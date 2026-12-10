# Status: qa

State: running
Updated: 2026-12-10 20:54 UTC

## Works

- Worktree ~/tacit-wt/v3-qa on v3/qa (main c8a0965 + c5b5617), .venv and web/dist built; qa's app on :8760 (main's
  code, scratch home ~/.cache/tt-robotics-qa/home-8760, pid 2039823), read-only against the real models.
- tests/e2e/v3 (c5b5617): CLI and /api/robotics acceptance, read-only by default; 37 passed, 3 opt-in skipped on
  main's CLI + :8760 at 20:50 UTC (record: evidence/qa/runs-20261210T205017Z-v3/).
- Terminal, fresh bash -l through the team's tt: 675.1-675.4 (17 rows, 0 differences with tt model list), 676.3
  (no TTY: exit 2 card; pty answering n: "Nothing was served"), 676.4 (--dry-run), 677.1/677.2 (9 rows at 20:43,
  chips match docker), logs (model, member, unknown). Raw: evidence/qa/raw/.
- Browser (headless Chromium, :8760, light and dark): Models page (Running, Models, Stacks; no console errors),
  Model page Overview/Spec/Check/Sim; Check passes on X-VLA with timings and curl.
- Findings (evidence/qa/findings.md), sent to the lead 20:55 UTC: F1 integration tt older than main; F2 BUG Check tab
  crashes on a wrong observation (CheckTab.tsx:195/46; same pattern in Bench/Sim); F3 Sim tab names a command that
  exits 2; F4-F8 nits and an upstream healthcheck note.

## Next

1. Browser-qa per page (axe light/dark) and web/e2e/v3 (Playwright on the real API), incl. a regression test for F2.
2. v2 regression suites (tests/e2e/v2, web/e2e/v2) on main.
3. After core's cold cycle (D30) ends: 677.4 busy with a held request (QA_LOAD), bench, and re-walk 674/679 rows.
4. After F1: re-run tests/e2e/v3 through `tt robotics` itself.

## Blockers

None. Keeping off chips 0-2 during core's cold cycle (from 20:43 UTC).

## For the lead

F1 (rebuild the integration tt from main), F2 and F3 for ui; details in evidence/qa/findings.md.

## Needs the user

F8 (gpt-oss image healthcheck on port 8000 while it serves on 21020) is the bundle author's.
