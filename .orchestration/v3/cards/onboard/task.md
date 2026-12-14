# Card: onboard — a first screen and short verbs (round 2)

v3 D37, D40, D41; ACCEPTANCE U4, U5. Worktree `~/tacit-wt/v3-onboard`, branch `v3/onboard` (from main = v2.1.0b1 + the
round-2 plan). Read first: `~/tacit/CLAUDE.md`, `.orchestration/v3/{PLAN,DECISIONS,CONTRACT,ACCEPTANCE}.md` (Round 2
sections), `docs/robotics/first-steps.md` and `demo.md` (what a newcomer reads today).

## Scope

`backend/tt_robotics/cli/__init__.py` (this round you own it: the no-argument screen), `backend/tt_robotics/cli/demo.py`
and `cli/verbs.py` (only the short verbs and the "Next:" lines), `backend/tt_robotics/commands.py` (if the renderer must
know the short forms; keep `tests/contract/test_grammar.py` and `web/src/lib/mock/commands.ts` equal), `backend/tests/`, and `backend/tt_robotics/robotics/first_api.py` (GET `/api/robotics/first`, v3 D43, CONTRACT 3).
core owns the home, the app detection and serve; read core's `running()` and app detection, do not reimplement them.

## Do

1. **First screen (U4, D40).** `tt robotics` with no arguments: what runs on this box now (one line per running model
   group, from `running()`; or "nothing runs yet"), the app's URL (and that it is not running, with the command to start it),
   when `SSH_CONNECTION` is set an `ssh -L <port>:127.0.0.1:<port> <user>@<host>` line (host from the connection, user from
   the environment), then three commands to try in stage order, chosen from what runs (a policy serves → `spec`, `check`,
   `bench`; none → `list`, `serve …`, `demo up`). Fast (no chip opened, no network, under a second), plain text with
   `--json` too. `--help` unchanged. `demo up` and `ui` end with the same URL and `ssh -L` lines.
2. **Short verbs (U5, D41).** `tt robotics demo ingest VIDEO [--title --expert --consent]` (= `demo skill ingest`) and
   `tt robotics demo run SKILL` (the whole robot pipeline: what `demo run` does today, check its current argument and keep
   it compatible). Every "Next:" line on the reference app's path names the short form. The long forms keep working.
3. Tests for both; the docs agreement test (`backend/tests/test_docs_help.py`) must stay green: tell the lead which docs need
   the short verbs (the docs card updates them).

## Merge gate

`backend/tests` and `tests/contract` green with the worktree's interpreter; the human pass from a plain `bash -l` (no
`TT_ROBOTICS_*` variable; once over SSH-like env with `SSH_CONNECTION` set, once without), real output in
`evidence/onboard/`; ECC `verification-loop` report. Then State: review, message the lead.

## Rules

Commits: small, imperative subject, a body that says why, no AI attribution, never push. Only the files the change needs.
`source ~/tacit/.orchestration/v3/env.sh` in every shell. Do not start, stop or serve models; read `status` only. Read
`inbox.md` between steps; keep `status.md` true.
