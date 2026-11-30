# Hardware plan H0-H19 (research/ttcli.md 7.4) on this box

`tt` is the integration build (`jashan/tacit-integration`: PR B, which contains #129, plus A and C) installed in
`~/.local/share/tacit-v2/bin`, with the Phase A tt-model (`TT_TOOL_BIN_TT_MODEL`, env.sh). Tacit is installed through
tt from the local repo at the local release tag (DECISIONS 15):
`TT_MANIFEST_PATH=~/.local/share/tacit-v2/supplement-local.toml`, written by
`~/.local/share/tacit-v2/scripts/local-supplement.sh` with `repo = "file:///home/jashan/tacit"` and
`golden_version = <v2.0.0b1 commit>`.

Steps that stop or start a model need a window from the chip's owner (board.json). DECISIONS 20/23: no stop/start
while a `tt-flash` or tt-installer without a pending SIGKILL is alive; tt-cli's suite always runs with
`-k "not refreshes_a_stale_cache_once"`.

| # | Step | Needs | Status | Result |
|---|---|---|---|---|
| H0 | PR C: watched `tt serve jashansinghTT/cohost-speech-blackhole --profile p150 --device-id 1 --port 21010 -y`, `tt model ps`, `tt model stop` | chip 1 (lead) | pending window | |
| H1 | install integration `tt`, `tt --version` | nothing | pending | |
| H2 | `tt launch list` | nothing | pending | |
| H3 | `tt tacit status --json` | nothing | pending | |
| H4 | `tt launch tacit --dry-run` (Tacit not installed) | nothing | pending | |
| H5 | `tt launch tacit --list-recipes` (installs Tacit) | nothing on chips; the install only | pending | |
| H6 | cold `tt launch tacit` | chips 0-3 free (stack down) | pending window | |
| H7 | `tt model ps` | nothing | partly done in step 1: bringup.md | |
| H8 | member health + status ports | nothing | done in step 1: bringup.md | |
| H9 | the UI over `ssh -L` (qa card) | app up | qa | |
| H10 | `tt launch tacit` again: "already running" within 5 s, containers' StartedAt unchanged | stack up | pending | |
| H11 | `tt tacit skill ingest`, `dataset build`, `train`, `eval`, `export` | app up | pending | |
| H12 | `tt launch stop tacit --keep-models` | app up | pending window | |
| H13 | stop speech, `tt launch tacit -y` restarts only speech | chip 1 | pending window | |
| H14 | no-clobber, chip: another bundle on chip 3 | chip 3 | pending window | |
| H15 | no-clobber, port: `python3 -m http.server 21020` with llm stopped | chip 2 | pending window | |
| H16 | failure path: `TACIT_UP_TIMEOUT=60` on a cold vision group | chip 0 | pending window | |
| H17 | `tt launch stop tacit` | stack | pending window | |
| H18 | `uv run pytest` in both repos | nothing | see handoff | |
| H19 | telemetry: `TT_TELEMETRY_LOG_FILE=… tt tacit skill ingest /tmp/private/clip.mp4` | nothing | pending | |
