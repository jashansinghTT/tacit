# Status: cli
State: running
Updated: 2026-11-30T17:02:28+00:00

## Works
- Phase A tt-model (tt-model-manager 4986b0f) installed isolated: `~/.local/share/tacit-v2/tt-model-4986b0f/bin/tt-model` (venv in `~/.local/share/tacit-v2/uv-tools/tt-model`); `launcher_for('cohost')` resolves. `~/tacit/.tools/ttm` -> that venv (gitignored).
- `env.sh` already had the right shape; verified it now resolves `TT_TOOL_BIN_TT_MODEL`/`TACIT_TT_MODEL`. No change needed.
- Branch C `jashan/cohost-bundles` (worktree `~/tt-cli-wt/cohost-bundles`, from origin/main e67cf29): commit 8be50bd "serve: accept a local package's tt_kernel_manifest.json path" (tt serve / tt model stop / tt model logs; 8 new tests).
  - `uv run pytest`: 2025 passed, 11 skipped, 2 failed. The 2 failures also fail on untouched main: they hard-code cwd=/tmp and `/tmp/.env` on this box is owned by another user. Environmental, not ours.
- That branch installed as `tt` (1.2.2) in `~/.local/share/tacit-v2/bin` (nothing in ~/.local/bin).

## Next
- Pulls running in background through `tt model pull --bundle` (sequential; disk floor check at 70 GB): vggt, hamer, gaze, rf-detr, speech, GR00T, gpt-oss-20b. Log: `evidence/cli/pulls/summary.tsv`.
- Then vision build (`models/cohost-vision/build.sh`), then serve the four groups through tt (chips 0-3), health checks, bringup.md, hand chips to lead.

## Blockers

## For the lead

## Needs the user
