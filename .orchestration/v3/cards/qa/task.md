# Card: qa — acceptance on the real stack, as a person would use it

All tickets. Worktree `~/tacit-wt/v3-qa`, branch `v3/qa` (staged: the lead enables it after core's first merge).
Read first: `~/tacit/CLAUDE.md`, `.orchestration/v3/{PLAN,DECISIONS,CONTRACT,ACCEPTANCE}.md`.

## Scope

`tests/e2e/v3/` (acceptance tests against the real stack, pytest), `web/e2e/v3/` (real-browser acceptance,
Playwright), `.orchestration/v3/evidence/qa/`. You do not fix product code: you file each failure to the owning card
through the lead (`msg.sh lead`) with the exact command, output and expected result.

## Do

1. For each ticket as it lands on `main`, walk its ACCEPTANCE rows **as a new user**: a fresh `bash -l`, only what the
   docs and `--help` say, the integration tt (`tt robotics …`), then the same task in a real browser on the real app.
   Write `evidence/qa/<ticket>.md` (commands, real output, screenshots light and dark, PASS/FAIL per row, `date -u`).
2. Automate what can be automated without the user: `tests/e2e/v3` (CLI JSON shapes, exit codes, stop/restore
   behaviour, busy-vs-down with a held request) and `web/e2e/v3` (each page's main task on the real API, axe in light
   and dark, no console errors). Keep them runnable by the lead in one command each.
3. Regressions: the v2 suites still pass (`tests/e2e/v2`, the reference app's pages and flows) after the layout
   change (v3 D3).
4. ECC `browser-qa` per page (smoke, interaction, visual, accessibility; verdict) and `verification-loop` per merge you
   review. Report verdicts to the lead; the lead updates ACCEPTANCE.
5. At the end: one full walkthrough of `docs/robotics/` from a clean state (687.1, 679.4).

## Hardware

You own no chip. You use what the owners leave running; for a step that stops or starts models, ask the lead for a
window (it moves ownership to you for that window and back).

## Merge gate

Your tests green on the real stack (or failing only on reported product bugs, listed), evidence written, verdicts
sent. Then State: review, message the lead.

## Rules

Commits: small, imperative, body says why, no AI attribution, never push. Runner scratch (test-results, traces,
videos) is not evidence: keep a few screenshots and the text results. `source ~/tacit/.orchestration/v3/env.sh`.
Read `inbox.md` between steps; keep `status.md` true.

## Round 2 (2026-12-14): the U rows as a new user (v3 D37; ACCEPTANCE U1-U8)

Starts when the lead enables it. Walk U1-U8 from a plain `bash -l` (only the team's tt on PATH, no `TT_ROBOTICS_*`), then
in a real browser on the app's default URL; add the automatable ones to `tests/e2e/v3` and `web/e2e/v3`; re-run the
regression suites; the final pass on the `v2.1.0b2` release the lead cuts. Report verdicts and findings to the lead.
