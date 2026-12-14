# Status: qa

State: review
Updated: 2026-12-14 20:21 UTC

## Works

- **Slice 4 in review at v3/qa 7aa834e9** (handoff.md): re-created from the rewritten main ad4eb588 (D48, the lead's
  20:17Z steps; old head 45dcd708 never merged); `git log main..v3/qa` = 4cf4b9fd (uv.lock) + 7aa834e9 (U6 tests).
- **U6 PASS on main**: web/e2e/v3 30/30, light and dark, axe clean, no console error, on qa's scratch app of main
  installed non-editably (:8760). Serve on GR00T N1.5 names the four holders with stop commands and Stop buttons,
  Serve disabled; Models names each chip's holder; New here hidden on this box (not a newcomer), seen on ui's mock
  newcomer box (evidence/qa/r2/README.md, pw/20261214T201826Z-v3, u6-mock-new-here-*.png).
- D48 clean-up: Playwright runner scratch (test-results, traces) deleted from evidence/qa/r2/pw; no host name or box
  address in qa's evidence (text and binary grep: 0).
- R2-F1 re-checked fixed (d2d0d316). Round 2 on main: U1, U3 (read-only), U4, U5, U6, U8 PASS.
- Round 1: done (final pass on v2.1.0b1: SHIP).

## Next

1. U7: docs/robotics/ from a plain shell (docs' round 2 on main), through main's install.
2. The final pass on v2.1.0b2 (evidence/qa/final-pass-plan-r2.md) on the lead's signal.

## Blockers

None. No serve/stop without a window from the lead (chips 0-2 demo stack, chip 3 X-VLA).

## For the lead

Slice 4 to gate: v3/qa 7aa834e9 (from main ad4eb588, two commits). U6 PASS on main. Walking U7 now.

## Needs the user

F8 (gpt-oss image healthcheck on port 8000 while it serves on 21020) is the bundle author's.
