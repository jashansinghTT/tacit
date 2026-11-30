# Bring-up through tt: the four model groups (cli card, step 1)

2026-11-30, this box (4 x Blackhole p300c, chips 0-3, firmware 19.17.1, KMD 2.10.0). Every serve, pull
and stop went through `tt` built from tt-cli branch `jashan/cohost-bundles` (PR C), installed at
`~/.local/share/tacit-v2/bin/tt`, with the Phase A tt-model (tt-model-manager `feat/cohost-runtime`
4986b0f) at `~/.local/share/tacit-v2/tt-model-4986b0f/bin/tt-model` via `TT_TOOL_BIN_TT_MODEL`
(`~/tacit/.orchestration/v2/env.sh`). Nothing was installed into `~/.local/bin`.

## What runs where

| Group | Chip | Ports | Served from | Container | Ready |
|---|---|---|---|---|---|
| vision (cohost: HaMeR, Gaze-LLE, RF-DETR, VGGT-1B) | 0 | 21000-21003, status 21004 | `~/tacit/build/cohost-vision/tt_kernel_manifest.json` (local build) | `tt-model-cohost-vision-p150` | yes, 626 s cold |
| speech (cohost: Whisper large-v3, S2 Pro, MiniMax Music 3) | 1 | 21010-21012, status 21013 | `jashansinghTT/cohost-speech-blackhole` (r3) | `tt-model-cohost-speech-blackhole-p150` | yes, 917 s cold |
| llm (gpt-oss-20b) | 2 | 21020 | `jashansinghTT/gpt-oss-20b-blackhole-fast`, profile p150 | `tt-model-gpt-oss-20b-blackhole-fast-p150` | yes, 724 s cold |
| gr00t (GR00T N1.7 3B) | 3 | 21030 | `changh95/GR00T-N1.7-3B-p150`, profile default | `tt-model-gr00t-n1.7-3b-p150-default` | NOT YET (see below) |

Ready times are from `tt serve … --detach` returning to every member answering (`serve/ready.tsv`), on
cold kernel and tensor caches. Warm restarts are much faster (v1: vision 31 s, speech ~100 s).

The exact commands (`serve/*.log`):

```
tt serve ~/tacit/build/cohost-vision/tt_kernel_manifest.json --device-id 0 --port 21000 --profile p150 --detach -y
tt serve jashansinghTT/cohost-speech-blackhole --device-id 1 --port 21010 --profile p150 --detach -y
tt serve jashansinghTT/gpt-oss-20b-blackhole-fast --device-id 2 --port 21020 --profile p150 --detach -y
tt serve changh95/GR00T-N1.7-3B-p150 --device-id 3 --port 21030 --detach -y
```

Stop any of them with `tt model stop <the same bundle id or manifest path>` (only the chip's owner in
`board.json`).

## Health checks (17:33Z)

- `curl :21004/` → `members: hamer, gaze, rfdetr, vggt` all `ready: true`; each member `/health` 200.
- `curl :21013/` → `members: whisper, s2pro, music3` all `ready: true`.
- `curl :21020/v1/models` → `openai/gpt-oss-20b`.
- `curl :21030/health` → no answer yet.
- `tt model ps` (branch C head): vision, speech, llm `healthy`; gr00t `starting`. On tt-cli main, vision would
  show `starting` forever (no `/v1/models`), and speech `healthy` as soon as Whisper alone answered.

## Pulls (`pulls/summary.tsv`)

`tt model pull <bundle> --bundle`, one at a time (concurrent pulls race on tt-model's `installed.json`):

| Bundle | Time | Disk used |
|---|---|---|
| changh95/vggt-1b-p150 (head) | 92 s | 9 GB |
| changh95/hamer-p150 (head) | 58 s | 6 GB |
| changh95/gaze-lle-p150 (head) | 31 s | 4 GB |
| changh95/rf-detr-p150 (head) | 35 s | 4 GB |
| jashansinghTT/cohost-speech-blackhole | 348 s | 41 GB |
| changh95/GR00T-N1.7-3B-p150 | 132 s | 13 GB |
| jashansinghTT/gpt-oss-20b-blackhole-fast | 20 s | 0 (already pulled) |
| the 4 vision members at the build's pinned revisions (below) | 67-72 s each | 49 GB together |

Free disk went from 286 GB to 121 GB (floor 60 GB).

## Vision build (`vision-build.log`)

`models/cohost-vision/build.sh` pins member images from the 2026-10-05 Hub revisions. The Hub heads have
moved: all four are still on tt-metal 8b98410e73, but their venvs diverged. Head RF-DETR's server imports
`orjson`, which the VGGT base venv lacks, so the first build failed its own import check. Decision: pull the
pinned revisions through tt (`changh95/<member>@<sha> --bundle`) and build unchanged. That took 44 s and made
image `tt-model/cohost-vision:003ea810f61d` (6.2 GB). The revisions are vggt 5904b641, hamer 843986ed,
gaze-lle d833eaf3 and rf-detr 4d1ac7a8. `tacit vision build` (app card) must pin them the same way. The head
images (16 GB) are still on disk and unused.

## Observations

- **GR00T (chip 3)**: the container started 17:15:11. Its log stops at 17:16:04 ("convert Qwen3VlVisionModel:
  done"), inside `Gr00tTT.from_pretrained`. Since then one thread has spun at 100% CPU, with no new cache
  files and no log lines. It looks like a hang, not slow progress. Still being investigated.
- **Speech runtime warning** at 17:32:01: `cohost: s2pro compiled 1 program(s) after trace capture (1 so far); a
  parked trace may be corrupted`. It happened on the first S2 Pro request after boot. Worth a check that S2 Pro
  output is sane (qa/app).
- **Firmware incident (not caused by serving)**: tt-cli's own test suite, on main too, runs the real
  tt-installer with `--update-firmware=on`:
  `tests/cli/test_self_update_cmd.py::test_update_refreshes_a_stale_cache_once`. In my runs at 16:55, 17:00 and
  17:12 it wrote nothing ("ROM does not need to be updated": ROM 19.17.1 is newer than the bundle's 19.15.0).
  The 17:25 run's tt-flash (PID 2215352) is blocked in the driver's `tt_cdev_open` (D state), holding
  `/dev/tenstorrent/0-2`, before its DETECT stage. Nothing has been written. It was left alone on another
  session's request. tt-cli tests here now run with `-k "not refreshes_a_stale_cache_once"`.
  At 17:41 my harness stopped that pytest (time limit). The installer exited; tt-flash is orphaned, still blocked,
  with SIGKILL pending (`SigPnd 0x100`), so it exits as soon as the open returns, before any chip access. All
  four chips report `tt_fw_bundle_ver` 19.17.1.0 (sysfs, 17:42), the same as before.
