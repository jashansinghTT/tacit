# Card `qa`: acceptance, design review, accessibility, evidence

Owner: `tacit-v2-qa`. Worktree `~/tacit-wt/v2-qa`, branch `v2/qa`. Lead: `LEAD.md`.

## Read first

- `~/tacit/.orchestration/v2/{PLAN,DECISIONS,CONTRACT}.md`. PLAN "Done means" is your acceptance list.
- `research/design.md` (the design you review against), `research/robot.md` sections e and g,
  `research/ttcli.md` 3 and 7.4, `research/tacit-map.md` sections 6 and 11 (test suites, gotchas).
- ECC reference skills: `e2e-testing`, `browser-qa`, `verification-loop`, `production-audit`,
  `frontend-a11y`, `ui-demo`.

## Goal

Make "done" checkable and keep everyone honest: executable acceptance tests for every "Done means"
item, an independent design review against the brief, accessibility, regressions on every merge, and
the final evidence the user will look at.

## Order of work

1. **Acceptance tests first** (they fail until the features land; mark them `xfail`/`skip` with the
   reason until then): an API-level suite in `tests/e2e/v2/` (pytest, against a running app, using
   CONTRACT 1-3 and the CLI through `subprocess`), and browser flows in `web/e2e/v2/` (Playwright; the
   real-stack project, not the mock smoke project). Include: CLI and UI show the same command for a
   step; a job's live log reaches both; the robot pipeline numbers carry intervals; export refuses
   without consent; `tt launch tacit` second run says "already running" (driven by the `cli` card's
   integration build when it exists).
2. **Design review rubric** from design.md (tokens, shell, IA, typography, spacing, status vocabulary,
   step panel anatomy, accessibility, licensing) as a checklist in
   `~/tacit/.orchestration/v2/evidence/qa/design-rubric.md`. Review the `ui` branch as it progresses
   (screenshots light and dark at 1440 and 1024 widths, plus 390 for the drawer) and send findings to
   the `ui` card through the lead: concrete, with the screenshot and the brief's section.
3. **Regression on every merge to main**: backend, sim, web static, mock e2e, axe; file failures to the
   owning card (lead routes them). Keep a running log in `evidence/qa/RESULTS.md`.
4. **Real stack** (once the lead says the stack is up): run the acceptance suites against the main
   app; a keyboard-only walk; console errors; CLS and overflow checks with the existing `web/tools`
   scripts.
5. **Final evidence**: every flow with timings and screenshots, a short walkthrough video of the UI
   (ECC `ui-demo` skill; Playwright recording), and a one-page summary for the user.

## Scope

`tests/e2e/v2/`, `web/e2e/v2/`, a Playwright config for the v2 real-stack project, small test-only
helpers, and evidence. Product code belongs to the other cards: report, do not fix (unless the lead
asks).

## Merge gate

Every "Done means" flow has a test that passes on the real stack with evidence; the design rubric is
signed off (or remaining deviations are accepted by the lead in DECISIONS); suites green.

## Notes

- Playwright mock dev server port for you: 5729 (add an env override to the config if it lacks one).
- Your own backend for runs: port 18714. Never run suites that write tracked evidence into `main`'s
  worktree unless that is the point; write evidence under `~/tacit/.orchestration/v2/evidence/qa/`.
- The old `scripts/e2e/ui.sh` creates worktrees and merges `work/*` branches: do not run it.
