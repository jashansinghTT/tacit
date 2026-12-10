# Status: ui

State: running
Updated: 2026-12-10 17:51 UTC

## Works

- Baseline (evidence/ui/baseline.md): typecheck, lint, build clean; vitest 57/57; Playwright smoke 119/119.
- Step 1 in progress, on the mock (not committed yet): Models at `/` (Running from `status`, the catalog from
  `list` with an obvious Verified/Unverified tag, the shipped stacks), Serve dialog (command, unverified
  confirmation, live job: command, checklist, log, ready or failure card), Stop dialog (co-host warning), Logs
  dialog. Sidebar: Robotics (Models) / Reference app (Skills, New skill, Lessons) / Runs, Box. Skills moved to
  `/skills`. Mock backend for `/api/robotics/{models,status,stacks,serve,stop,logs}`.
- New tests: vitest 13 (robotics helpers, mock serve/stop rules); e2e/models.spec.ts 8/8 incl. axe light/dark on
  the page and its three dialogs.

## Next

Full smoke run, commits, screenshots light/dark into evidence/ui/, IA note for the lead, then State: review for
the IA review.

## Blockers

None.

## For the lead

Coming with the review: one API addition the page needs from core (`GET /api/robotics/stacks`), and the job
kinds and result fields the UI reads.

## Needs the user

Nothing.
