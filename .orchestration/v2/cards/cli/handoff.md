# Handoff: cli (slice 1: three branches, the stack through tt, the read-only hardware steps)

Written 2026-11-30 18:33Z. Nothing is pushed. Evidence: `~/tacit/.orchestration/v2/evidence/cli/`.

## The branches (tt-cli, local only)

| PR | Branch → base | Worktree | Commits | `uv run pytest -k "not refreshes_a_stale_cache_once"` | PR.md |
|---|---|---|---|---|---|
| C: cohost bundles and local packages in `tt serve` / `tt model ps` | `jashan/cohost-bundles` → `main` (e67cf29) | `~/tt-cli-wt/cohost-bundles` | 8, head 46f3c5e | **2055 passed**, 2 failed (env), 11 skipped, 1 deselected; 2069 collected (main: 2030) | written; only H0 pending |
| A: `tt tacit` | `jashan/tacit-command` → `beta/1.3` (88f4981) | `~/tt-cli-wt/tacit-command` | 2, head 1803759 | **2031 passed**, 2 failed (env), 11 skipped, 1 deselected; 2045 collected | written |
| B: `tt launch tacit` | `jashan/launch-tacit` → `raahem/launch-deep-research` (#129, e84f020) | `~/tt-cli-wt/launch-tacit` | 4, head 16faf47 | **2086 passed**, 2 failed (env), 11 skipped, 1 deselected; 2100 collected | written |
| integration (B + A + C) | `jashan/tacit-integration` (local) | `~/tt-cli-wt/integration` | 2 merges, head 213c920 | **2149 passed**, 2 failed (env), 11 skipped, 1 deselected; 2163 collected | n/a |

The 2 failures are accepted as environmental (lead, 17:05Z). They fail the same way on untouched `main` e67cf29
(2017 passed, 2 failed, 11 skipped there):
- `tests/cli/test_serve_cmd.py::test_a_foreground_workflow_skips_start_instead_of_holding_it_open`
- `tests/cli/test_serve_cmd.py::test_launch_releases_the_ui_before_the_child_takes_the_terminal`

Both hard-code `cwd="/tmp"` and write `/tmp/.env`, which on this box belongs to another user. Without them:
C 2055/2055, A 2031/2031, B 2086/2086, integration 2149/2149.

Deselected everywhere (DECISIONS 20): `tests/cli/test_self_update_cmd.py::test_update_refreshes_a_stale_cache_once`.
It runs the real tt-installer with firmware update on; that is a tt-cli bug on `main` too, for the user to raise.

To review: `git -C ~/tt-cli-wt/<worktree> log --stat <base>..HEAD`, then `uv run pytest -k "not refreshes_a_stale_cache_once"` in the worktree.

## Step 1: the stack through tt (`bringup.md`)

- Phase A tt-model 4986b0f isolated (`env.sh`); `tt` in `~/.local/share/tacit-v2/bin` is now the integration
  build (213c920).
- vision chip 0 (local cohost build, served by manifest path), speech chip 1, llm chip 2: serving, handed to the
  lead (board.json, all four chips are the lead's).
- GR00T chip 3: hung on both boots at the same step (`Gr00tTT.from_pretrained`, a syscall-free spin). Stopped,
  chip 3 free, optional per DECISIONS 22. Analysis and leads are in bringup.md.
- The stray tt-flash from tt-cli's own test is gone; no firmware was written (every chip reads 19.17.1.0).

## Hardware plan (`hardware.md`)

Done, without a window: **H1** (integration tt 1.3.0b1), **H2** (`launch list`), **H3** (`tt tacit status`, before and
after install), **H4** (dry run installs nothing), **H5** (Tacit installed through tt from the local release
04c9a97: 11 s, 1.8 GB, torch 2.14.1+cpu), **H19** (telemetry records `tt tacit skill`, never the path).
H7/H8 were done in step 1.

Waiting for a window from the lead (they stop or start models, or start `tacit up`):
- H0: watched `tt serve` of the speech group on chip 1, then `tt model ps` and `tt model stop`.
- H6: a cold `tt launch tacit`, all groups down.
- H10: "already running".
- H11: the pipeline verbs (needs the next release with Tacit's app verbs; 04c9a97 has no `skill`).
- H12-H17: keep-models, partial restart, the two refusals, the failure path, stop.

Any `tt launch tacit` will also try GR00T on chip 3, because `tacit up` serves an optional group without waiting.

## What the user must do (also in status.md)

- Push the three branches and open the PRs: C to `main`, A to `beta/1.3`, B as a draft on #129.
- First push Tacit and its release tag, then set `[tools.tacit] golden_version` in A and B to the pushed commit.
- Get tt-model-manager #214 merged and speech republished (r4); then bump PR C's tt-model pin.
- Raise the tt-cli test that runs the real installer.
- Decide what to do about GR00T N1.7 p150 on this box (bringup.md leads).
