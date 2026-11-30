# Status: cli
State: running
Updated: 2026-11-30T17:51:36+00:00

## Works
- **Step 1, the stack through tt** (evidence/cli/bringup.md): Phase A tt-model 4986b0f isolated; `tt` from branch C in `~/.local/share/tacit-v2/bin`; 7 bundles pulled through `tt model pull` (77 GB) plus the 4 vision members at build.sh's pinned revisions; the cohost-vision image built (44 s).
  - vision chip 0 :21000-21004 (served by manifest path), speech chip 1 :21010-21013, llm chip 2 :21020: **ready** (cold 626 s / 917 s / 724 s).
  - Chips 0-2 handed to the lead in board.json (17:40Z); lead and all cards messaged.
  - **GR00T chip 3 :21030 NOT ready**: see Blockers.
- **Branch C `jashan/cohost-bundles`** (`~/tt-cli-wt/cohost-bundles`, base main e67cf29), 8 commits, head 46f3c5e:
  manifest paths for serve/stop/logs; kind-aware readiness (cohost status port, /health for non-OpenAI) in watched serve and `tt model ps`; catalog engines cohost and http-server; --device warning names --device-id; ready card per cohost member; cohost checklist from a captured speech boot; dry run reads local manifests and shows member ports; ps names r3 speech after its installed bundle.
  - `uv run pytest -k "not refreshes_a_stale_cache_once"`: **2055 passed, 2 failed, 11 skipped, 1 deselected** (2069 collected; main e67cf29 collects 2030, so 39 new). The 2 failures are the accepted env ones: tests/cli/test_serve_cmd.py::test_a_foreground_workflow_skips_start_instead_of_holding_it_open and ::test_launch_releases_the_ui_before_the_child_takes_the_terminal (/tmp/.env owned by another user).
  - PR.md written in the worktree root; only H0 pending.
- **Branch A `jashan/tacit-command`** (`~/tt-cli-wt/tacit-command`, base origin/beta/1.3 88f4981): `tt tacit` written (16 forwarded verbs from CONTRACT 4, `exec` escape hatch, `up`/`down` point at `tt launch`, tt-owned `status --json` merging chips with `tacit status --json`, env per CONTRACT 5, `[tools.tacit]` pinned to local v2.0.0b1 cbc18b4). tests/cli/test_tacit_cmd.py 21 passed; full suite running; not committed yet.

## Next
- Commit PR A once its full suite is green, then PR.md for A.
- PR B (`tt launch tacit` on #129's branch).
- H0 for PR C and the H-steps: they need a hardware window, and DECISIONS 20 holds every stop/start while tt-flash 2215352 lives.

## Blockers
- **GR00T (chip 3) has not answered since its 17:15 serve.** Its log stops at 17:16:04 inside `Gr00tTT.from_pretrained`. One thread spins at 100% in user space (no syscalls, RSS flat, no cache writes since 17:16:04). The chip's firmware heartbeat is alive. No stack is possible (no py-spy; ptrace_scope=1). Full findings in bringup.md. Not restarted, per DECISIONS 20.
- **tt-flash 2215352** (from tt-cli's own test, see DECISIONS 20) is orphaned in D state in tt_cdev_open with **SIGKILL pending** (SigPnd 0x100). It exits the moment its open returns, before running any tt-flash code. All chips read fw 19.17.1.0.

## For the lead
- GR00T decision needed (yours or the user's). My recommendation: stop GR00T with `tt model stop changh95/GR00T-N1.7-3B-p150` and serve it again once. The tt-flash process can no longer act (SIGKILL pending), so the risk DECISIONS 20 guards against, a firmware tool grabbing a chip between a stop and a start, does not apply to it any more. A dirty stop resets only chip 3 (tt-model scopes the tt-smi reset container to /dev/tenstorrent/3).
- `tacit vision build` must pin member revisions (head RF-DETR no longer fits the VGGT base): vggt 5904b641, hamer 843986ed, gaze-lle d833eaf3, rf-detr 4d1ac7a8.
- Speech logged `s2pro compiled 1 program(s) after trace capture; a parked trace may be corrupted` after its first request. Worth a sanity check of S2 Pro output (qa/app).

## Needs the user
- Push the tt-cli branches and open the PRs (C to main, A to beta/1.3, B as a draft on #129) when ready; nothing is pushed.
- tt-model-manager #214 merged before PR C's tt-model pin bump; speech republished (r4) for #214.
- A fix for tt-cli's `test_update_refreshes_a_stale_cache_once` (it runs the real tt-installer with firmware update on), as its own upstream PR.
