# Status: qa
State: running
Updated: 2026-11-30T17:02:48+00:00

## Works
- `tests/e2e/v2/` (commit fdaf343 on v2/qa): API/CLI acceptance suite for Done 1-5 and CONTRACT 1-4.
  Features not landed skip with "not landed: <what>"; `QA_STRICT=1` (merge-gate run) fails on them.
  Hardware tests (cold launch, stop) run only with `QA_HARDWARE_OWNER=1` (chip owner). Self-tests:
  `uv run --project tests/e2e/v2 pytest tests/e2e/v2 -m offline` = 9 passed. Against a v1 backend on
  :18714: 9 passed, 51 skipped (all "not landed"/needs-earlier-stage), 0 failed.
- `tests/e2e/v2/tools/regress.sh`: all suites with counts → evidence/qa/RESULTS.md (Done 6).
- My own v1 backend on 127.0.0.1:18714 (data in ~/.cache/tacit-qa/data-18714), pid in ~/.cache/tacit-qa/backend-18714.pid.

## Next
1. Browser suite `web/e2e/v2/` (Playwright, `*.qa.ts` so the smoke project never picks it up).
2. Design rubric → evidence/qa/design-rubric.md.
3. Review v2/ui as soon as it has a shell (uncommitted deps/styles work seen; no commits yet).

## Blockers
None.

## For the lead
- CONTRACT 2b vs v1: `/api/box` already has `host` = hostname string (web Box.tsx shows it); 2b adds
  `host` = {cpu_pct, ram_pct, ram_gb}. Suggest naming the object `host_load` or moving the hostname to
  `hostname`, and telling app + ui. My tests accept `host` as the object (contract as written).
- Request for app (via you): a deterministic, test-only way to make a job fail on a QA instance (e.g.
  `TACIT_FAULT=<job kind>` honoured only when set at startup), so the failure card can be checked end to
  end in the API and the browser without breaking anything real.

## Needs the user
