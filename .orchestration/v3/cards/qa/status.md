# Status: qa

State: done
Updated: 2026-12-10 23:56 UTC

## Works

- **Slice 2 merged** into main as 7c763fa (exactly v3/qa 585f1ae; lead's gate 23:55Z). Slice 1 was 2edb86c. Both are
  tests only: tests/e2e/v3 (CLI and /api/robotics, read-only by default; QA_LOAD, QA_HARDWARE_OWNER, QA_STRICT,
  QA_SIM_POLICY_URL opt-ins) and web/e2e/v3 (Robotics pages, light and dark, axe), plus one v2 browser check updated.
- **Final pass on the release v2.1.0b1 (1e4a07f): SHIP** (evidence/qa/final/README.md). Through tt: tests/e2e/v3 48
  passed + 3 opt-in; web/e2e/v3 24/24; web/e2e/v2 read-only on :8711 84 passed / 10 skipped. In the chips 0-2 window
  (23:41-23:50Z): F9 closed; stacks.md as written: 674.2, 674.3, 674.5, 676.2, 677.3 confirmed on what ships; the
  stack restored from the demo home, :8711 serves 2.1.0b1.
- Acceptance walked as a new user, terminal and browser: 675, 676, 677 (675-676-677.md), 686 (686.md), 685 (685.md),
  677.4 and 680.2 under load (after-windows.md), ui step 2 pages (ui-step2.md), 687.1 and 679.4 from the docs alone
  (687-679.md), v2 regressions (mock 106/16/0; real app 84/10/0).
- Findings F1-F16 (evidence/qa/findings.md): all fixed or closed except F8 (the bundle author's) and two release nits
  that are follow-ups (D36): "llm did not come up and were stopped" (core), stacks.md does not show fault.yaml (docs).
- qa's helpers stopped at 23:56 UTC (:8760 app, :8769 CPU reference policy server); nothing of qa's runs on the box.
  The demo stack (chips 0-2), X-VLA (chip 3) and the :8711 app were left as they were.

## Next

Nothing. The suites stay runnable by the lead in one command each (tests/e2e/v3/README.md).

## Blockers

None.

## For the lead

Done. Follow-up nits for after the release are in evidence/qa/final/README.md ("Noticed").

## Needs the user

F8: the gpt-oss bundle's docker healthcheck probes port 8000 while tt-model serves it on 21020, so docker shows it
unhealthy while it answers (the bundle author's).
