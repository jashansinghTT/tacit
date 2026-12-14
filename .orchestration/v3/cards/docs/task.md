# Card: docs — the user guide, walkthroughs, contribution path, blog draft

Ticket: DEVSTACK-687 (and the docs rows of 679, 680, 684, 685, 686, 706). Worktree `~/tacit-wt/v3-docs`, branch
`v3/docs` (staged: enabled once policy and train each have a slice on `main`). Read first: `~/tacit/CLAUDE.md`,
`.orchestration/v3/{PLAN,DECISIONS,CONTRACT,ACCEPTANCE}.md`, the proposal summary in PLAN.md.

## Scope

`docs/robotics/` (new), `README.md` (the command table and the reference-app statement), `CONTRIBUTING.md` (the
contribution path), `docs/OVERVIEW.md` (links), a test that `--help` and the walkthroughs agree
(`backend/tests/test_docs_help.py`), `.orchestration/v3/tickets/` (Jira notes for the user).

## Do

1. `docs/robotics/GUIDE.md`: what `tt robotics` is for, who it is for (someone integrating a real robot, not
   evaluating a demo), the stages and the order to use the commands, what runs where, honest limits.
2. One walkthrough per shipped command, from a clean QuietBox 2, written by running every step on this box and pasting
   real output: first `list → serve → spec → check → bench`; then `status/stop/logs`, `serve --stack`, `train` (one task
   start to checkpoint), `sim` (MuJoCo smoke test; Isaac Sim runbook: hardware it needs, NOT RUN here), `dataset`,
   `finetune` (what exists and what does not), how to read `bench` output.
3. `docs/robotics/demo.md`: start, use and stop the reference app with `tt robotics demo`, stating it is an example to
   build from and not a product, and the non-commercial models.
4. Contribution guide: where the code for each command lives, how to add a robotics bundle that meets the policy-server
   contract (`docs/POLICY-SERVER.md`), where to send pull requests; linked from README (and from the tt-cli README via
   the cli card's branch).
5. `docs/robotics/blog-draft.md`: the release post for the robotics experience (what a developer can do on a QuietBox
   2 today, with real numbers from the evidence, and what comes in Q1 2027).
6. The agreement test: for every command, its `--help` options appear in its walkthrough and vice versa.
7. Ticket notes `.orchestration/v3/tickets/DEVSTACK-<n>.md`: for each ticket, what was done, where (commits, files),
   evidence, what is left and whose — ready for the user to paste into Jira.

## Merge gate

The docs test green; every walkthrough re-run by you on this box from a fresh `bash -l` (evidence
`evidence/docs/walkthroughs.md`); ECC `verification-loop`. Then State: review, message the lead.

## Rules

Write for the reader (a robotics developer new to Tenstorrent): plain, short, exact commands, real output. Commits:
small, imperative, body says why, no AI attribution, never push. `source ~/tacit/.orchestration/v3/env.sh`. Read
`inbox.md` between steps; keep `status.md` true.

## Round 2 (2026-12-14): docs from a plain shell (v3 D37; ACCEPTANCE U7)

Starts when the lead enables it (after core's and onboard's first slices). Every user doc (README, `docs/robotics/*`,
`docs/LIFECYCLE.md`): no `TT_ROBOTICS_HOME` in a user path, the short demo verbs, the first screen, serve's preflight
messages as real output, one line (in GUIDE and first-steps) on how to get `tt robotics` until tt-cli is released, and how
to open the UI from a laptop (the `ssh -L` line). Re-run every changed walkthrough from a plain `bash -l`; the docs
agreement test green. Update the ticket notes in `.orchestration/v3/tickets/` that the round changes.
