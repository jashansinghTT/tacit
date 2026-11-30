# Hardware plan H0-H19 (research/ttcli.md 7.4) on this box

`tt` is the integration build (`jashan/tacit-integration`: PR B, which contains #129, plus A and C) installed in
`~/.local/share/tacit-v2/bin`, with the Phase A tt-model (`TT_TOOL_BIN_TT_MODEL`, env.sh). Tacit is installed through
tt from the local repo at the local release tag (DECISIONS 15); the H-steps from H6 on run on Tacit **bde4172** (H5 ran on 04c9a97):
`TT_MANIFEST_PATH=~/.local/share/tacit-v2/supplement-local.toml`, written by
`~/.local/share/tacit-v2/scripts/local-supplement.sh` with `repo = "file:///home/jashan/tacit"` and
`golden_version = <v2.0.0b1 commit>`.

Steps that stop or start a model need a window from the chip's owner (board.json). DECISIONS 20/23: no stop/start
while a `tt-flash` or tt-installer without a pending SIGKILL is alive; tt-cli's suite always runs with
`-k "not refreshes_a_stale_cache_once"`.

| # | Step | Needs | Status | Result |
|---|---|---|---|---|
| H0 | PR C: watched `tt serve jashansinghTT/cohost-speech-blackhole --profile p150 --device-id 1 --port 21010 -y`, `tt model ps`, `tt model stop` | chip 1 (lead) | **pass** 18:39-18:44Z | `tt model stop`: clean shutdown, 35.6 s. Watched serve: the cohost checklist on hardware (device opened · models loaded 29.0 GiB DRAM per chip · models compiled · traces captured · members serving · endpoint answering), then the ready card with whisper/s2pro/music3 rows and `status curl :21013/`. **Warm boot 3 m 40 s** (cold was 917 s in step 1); exit 0. `tt model ps`: speech `healthy` from its status port, named `jashansinghTT/cohost-speech-blackhole` (the r3 label fix), devices 1, ports 21010-21013; vision and llm `healthy`. Speech left serving (hw/H0.txt) |
| H1 | install integration `tt`, `tt --version` | nothing | **pass** 18:20Z | `tt 1.3.0b1` from `jashan/tacit-integration` 213c920 at `~/.local/share/tacit-v2/bin/tt` (hw/H1.txt) |
| H2 | `tt launch list` | nothing | **pass** | `tacit · web service · its own recipe (9 models, 4 chips) · ready · Tacit app`; nothing installed (hw/H2.txt) |
| H3 | `tt tacit status --json` | nothing | **pass** | Before install: `installed: false`, chips 0-3 held (the stack is up), nothing installed. After H5: Tacit's own status merged. Vision, speech (found by container name despite r3's label) and llm `ready`, gr00t `booting`, app not running (hw/H3.txt) |
| H4 | `tt launch tacit --dry-run` (Tacit not installed) | nothing | **pass** | "tacit is not installed yet; `tt launch tacit` installs it, then picks a recipe."; exit 0; no `~/.local/share/tenstorrent/tools/tacit` (hw/H4.txt) |
| H5 | `tt launch tacit --list-recipes` (installs Tacit) | nothing on chips; the install only | **pass** 18:21Z | Installed `tacit 2.0.0b1 (04c9a97)` from `git+file:///home/jashan/tacit` in 11 s (71 packages, warm uv cache), 1.8 GB, torch `2.14.1+cpu` (no CUDA). The table shows the default recipe; nothing started (hw/H5.txt) |
| H6 | cold `tt launch tacit` | chips 0-3 free (stack down) | **pass** 19:27-19:31Z | Tacit bde4172 installed through tt. Vision, speech and llm stopped cleanly through tt (3 s, 5 s, 1 s); no container left. `tt launch tacit -y`: `tacit up` found the pinned vision member images, reused the cohost image (`003ea810f61d`) with its own manifest, and served 4 groups detached. **vision chip 0 ready 36.8 s · speech chip 1 2 m 40 s · llm chip 2 4 m 17 s · gr00t chip 3 `booting (optional; the app does not wait for it)` · app :8710 5.2 s · total 4 m 26 s**, exit 0 (warm kernel caches; first-ever cold boots were 626/917/724 s in step 1). Cosmetic: the `tt-model with the co-host runtime` row prints twice (Tacit). (hw/H6.txt) |
| H7 | `tt model ps` | nothing | **pass** 19:32Z | 4 rows, devices 0,1,2,3; vision, speech (named `jashansinghTT/cohost-speech-blackhole`) and llm `healthy`; gr00t `starting` (true: it is hung, see bringup.md) (hw/H7-H8.txt) |
| H8 | member health + status ports | nothing | **pass** 19:32Z | hamer/gaze/rfdetr/vggt/whisper `/health` 200 (S2 Pro and Music 3 have no `/health` route; the status port says ready); `:21004/` and `:21013/` every member ready; `:21020/v1/models` gpt-oss-20b; `:8710/api/health` `home: ~/.tacit` (hw/H7-H8.txt) |
| H9 | the UI over `ssh -L` (qa card) | app up | qa | |
| H10 | `tt launch tacit` again: "already running" within 5 s, containers' StartedAt unchanged | stack up | **pass** 19:32Z | `Tacit is already running at http://127.0.0.1:8710 (optional: gr00t booting).` in **0.61 s**, exit 0; all four containers' `StartedAt` unchanged (hw/H10.txt) |
| H11 | `tt tacit skill ingest`, `dataset build`, `train`, `eval`, `export` | app up | **pass** 19:32-19:38Z | All through `tt tacit … --json` on the real stack; every step exit 0 with **stdout pure JSON**. `skill ingest vase.mp4` 254 s → sk_7ea1b33d (5 steps); `task init`; `dataset build --preset quick` 21 s → 200 episodes, 191 kept (generator 95.5%, CI 91.7-97.6%), LeRobot v3 validated; `train --steps 2000 --seeds 1` 49 s → sim-val 50/50 (CI 92.9-100%); `eval --split test-id --episodes 20` → 20/20 (Wilson CI 83.9-100%); `export --format lerobot` → v3.0 validated, 191 episodes / 67,939 frames (hw/H11/) |
| H12 | `tt launch stop tacit --keep-models` | app up | pending window | |
| H13 | stop speech, `tt launch tacit -y` restarts only speech | chip 1 | pending window | |
| H14 | no-clobber, chip: another bundle on chip 3 | chip 3 | pending window | |
| H15 | no-clobber, port: `python3 -m http.server 21020` with llm stopped | chip 2 | pending window | |
| H16 | failure path: `TACIT_UP_TIMEOUT=60` on a cold vision group | chip 0 | pending window | |
| H17 | `tt launch stop tacit` | stack | pending window | |
| H18 | `uv run pytest` in both repos | nothing | see handoff | |
| H19 | telemetry: `TT_TELEMETRY_LOG_FILE=… tt tacit skill ingest /tmp/private/clip.mp4` | nothing | **pass** | Event `command: "tt tacit skill"`; the path is in no event (grep: 0). Release 04c9a97 predates Tacit's app verbs, so `tacit` answered "No such command 'skill'". The event records exit 0 because it is written before the hand-off, so tt cannot see the forwarded tool's exit code (same as `tt bio`) (hw/H19.txt) |
