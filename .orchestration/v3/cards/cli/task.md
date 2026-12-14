# Card: cli — `tt robotics` in tt-cli, as a thin forwarder

Tickets: DEVSTACK-675 (the tt side: the group in tt's Workloads panel), and the tt end of 676-687 (they all reach
TT-Robotics through it). Repository tenstorrent/tt-cli, worktree `~/tt-cli-wt/robotics`, branch `jashan/tt-robotics`
from tt-cli `origin/main` (check CONTRIBUTING.md and the release model first: if betas go through a beta or rc branch,
say which base you chose and why). Read first: `~/tacit/CLAUDE.md`, `.orchestration/v3/{PLAN,DECISIONS}.md` (v3 D1
is your card), tt-cli's `CONTRIBUTING.md` and `.claude/skills/feature-branch-pr`.

## The change (small on purpose, v3 D1)

- `tt robotics [ARGS…]`: install TT-Robotics as a tt tool at its pinned version on first use (tt's tool registry and
  supplement, as `tt bio` and the old `[tools.tacit]` do; keep the install lock), then hand the terminal to
  `tt-robotics ARGS…` untouched (`exec_tty`), with the environment that makes it use tt's own pieces:
  `TT_ROBOTICS_TT_MODEL` = tt's pinned tt-model, and the `tt` binary that called it. Exit code passes through.
- One group in the Workloads panel; `tt robotics --help` (and `tt robotics <verb> --help`) is TT-Robotics' own help,
  so the text has one source. `tt --help` lists `robotics`.
- Replaces the logic of #140 (`tt tacit`, 291 lines of per-verb forwarding), #141 (`tt launch tacit`; `tt robotics demo
  up` is the new way) and #149 (native `tt robotics list`). Keep #139 (co-host support) out of this branch; your local
  integration build may include it.
- Only if TT-Robotics needs it (core will tell the lead): `pipeline_tag` in `tt model list --json` (the 13 lines of
  #149's `bundles.py`), and `tt model check` on a robotics bundle handing over to `tt robotics check` (683.4). Nothing
  else robotics-specific in tt-cli.
- README: a `tt robotics` row in the command tables pointing at TT-Robotics' guide (687.3).
- Tests in tt-cli's style with a fake `tt-robotics` tool binary: install on first use, args and exit code pass through,
  help forwarded, environment set, no network in tests (tt-cli's fakes keep the real installer away).
- `PR.md` in the worktree (untracked, like the v2 branches): title, body, how to test, what it replaces, "not pushed".

## The team's tt

The team uses `~/.local/share/tacit-v2/bin/tt` (tt 1.3.0b1, the v2 integration build with #139). Build a local
integration tt from your branch plus #139 (`jashan/cohost-bundles`) and install it to
`~/.local/share/tt-robotics-v3/bin/tt` (uv tool install from the local branch into that prefix), with a local
supplement that installs TT-Robotics from `~/tacit` `main` (or a local tag) until it is pushed. That `bin` directory
is already first on every session's PATH (`env.sh`), so build and prove it in a staging prefix first
(`~/.local/share/tt-robotics-v3/staging`) and put it into `bin` only when `tt --version`, `tt robotics --version`,
`tt robotics --help`, a forwarded verb and `tt serve --help` all work; then tell the lead (who tells every card).

## Merge gate

tt-cli's test suite green on the branch (as CONTRIBUTING says; on this box exclude only tests that reach the network
and say which), the diff small and in scope, the human pass (`evidence/cli/human.md`: fresh `bash -l` with the
integration tt: `tt --help`, `tt robotics --help`, a first-use install, a forwarded verb, exit codes), `PR.md`, and an
ECC `verification-loop` report. Then State: review, message the lead. When the lead says the branch is ready, set
State: done (the lead then enables `data`).

## Rules

tt-cli commits follow tt-cli's CONTRIBUTING (and still no AI attribution); never push, never open or edit a PR, never
touch #139-#149 on GitHub. Only the files the change needs. `source ~/tacit/.orchestration/v3/env.sh` in every shell.
Read `inbox.md` between steps; keep `status.md` true.

## Round 2 (2026-12-14): rebase onto tt-cli main with #139, then the v2.1.0b2 pin (v3 D46)

#139 (co-host bundles) was squash-merged into tt-cli `origin/main` at 19:08Z (c48cbf4). `jashan/tt-robotics` (3deb3b0,
not pushed) now conflicts with it in `README.md`, `src/tenstorrent/cli.py` and `src/tenstorrent/tools/supplement.toml`.

1. Keep a local ref to the old head (`jashan/tt-robotics-r1` = 3deb3b0), then rebase `jashan/tt-robotics` onto
   `origin/main` (c48cbf4); resolve the three files keeping #139's code and this branch's `robotics` additions; run
   tt-cli's whole suite (fake mode) and `ruff`; update `PR.md` (#139 is in main now; what this replaces: #140, #141,
   #149). Do not push.
2. `~/.local/share/tt-robotics-v3/build-integration.sh`: build from the rebased branch with no #139 merge on top (it is
   in the base now). Prove it with a staging build only (scratch `TT_DATA_DIR`, as in round 1); the live team tt is not
   rebuilt now.
3. At the end of round 2 the lead tags `v2.1.0b2` and tells you: bump the pin to it (one commit), then the live rebuild
   of the team's tt and the restart of only the reference app on :8710 from `~/.tt-robotics` (D33), in the lead's
   window. Then State: review with handoff.md (SHA, suite counts, the staging and live proofs).

Scope: the tt-cli worktree `~/tt-cli-wt/robotics` and the build script. No pushes, no PR comments, nothing on GitHub.
