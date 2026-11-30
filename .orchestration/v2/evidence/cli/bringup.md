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
  files and no log lines. Findings (17:44Z):
  - Where it is: inside `Gr00tTT.from_pretrained` (app.py `lifespan` step 2). After the vision tower converts, that
    function runs `TTWeights.load` for the rest and then builds the model (the megakernel DiT arena), with no log
    lines between them.
  - Process (`/proc`): one thread of 48 is runnable at 100% of a core; the rest wait in futex/epoll. RSS is steady
    at 2.88 GB, and in 10 s there were ~1,030 CPU ticks but no voluntary context switches (703 over its whole
    life). That is a user-space loop with no I/O and no syscalls. It fits a busy-wait on device memory (how
    tt-metal waits on a command queue) better than host work, but it does not prove it.
  - Caches: weights 2.9 GB (the mixed_dit plan marked `.complete` at 17:15:41) and kernels 93 MB, nothing written
    since 17:16:04. The model card says a first start writes 3.0 GB of device-ready tensors and 0.5 GB of
    kernels, so the kernels are not done. It gives no expected cold-start time.
  - Chip 3 telemetry (sysfs, read-only): heartbeat advancing at the same rate as chips 0-2, fw 19.17.1.0,
    AICLK 1350 MHz. The ARC firmware is alive. tt-smi was not run, because it opens the devices and could block
    in `tt_cdev_open` like the stray tt-flash.
  - No stack: py-spy is not on the host or in the image, and `kernel.yama.ptrace_scope=1` forbids attaching to
    a non-child process without root (gdb is on the host but cannot attach, and would pause the server anyway).
  - Not restarted (DECISIONS 20: no model is stopped or started while a stray tt-flash is alive).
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

## GR00T restart (DECISIONS 23), 18:05Z

Log: `serve/gr00t-restart.log`; the second boot is polled every 15 s in `serve/gr00t-second-boot.tsv`.

- Before: vision 4/4, speech 3/3 and llm all answered; tt-flash 2215352 alive (D state, SIGKILL pending).
- `tt model stop changh95/GR00T-N1.7-3B-p150` (18:05:20Z): exit 0 after 164 s. tt-model reported
  `killed — mesh reset ran`: the server ignored SIGTERM (it was spinning), docker killed it, and tt-model
  reset the mesh with tt-smi in a throwaway container that saw only `/dev/tenstorrent/3`.
- After (18:08:11Z): **tt-flash 2215352 is gone** (its open returned and the pending SIGKILL ended it), and no
  tt-flash or tt-installer process is left. Vision, speech and llm still answered on chips 0-2. Every chip
  reads fw 19.17.1.0. Chip 3's heartbeat restarted from zero (474 against ~57,900 on chips 0-2), which
  confirms the reset touched chip 3 only.
- Served again exactly as before at 18:08:21Z: `tt serve changh95/GR00T-N1.7-3B-p150 --device-id 3 --port
  21030 --detach -y` (container up in 1 s).
- Docker reports the llm container `unhealthy`: the gpt-oss-20b bundle's own Docker healthcheck probes
  127.0.0.1:8000 while it serves on 21020, so it never passes, though chat works. `tt model ps` probes the real
  port (21020) and shows it `healthy`.

### Second boot: the same hang; GR00T stopped, chip 3 left free (18:28Z)

- The second boot logged its last line at 18:08:31 (`convert Qwen3VlVisionModel: done in 1s`, now from the cache),
  the same last line as the first boot, then went silent. For 20 minutes the server spun at 100% of a core with
  **zero syscalls**: voluntary context switches stayed at 6112 from minute 1 to minute 20, and `/health` never
  answered (`serve/gr00t-second-boot.tsv`). The hang is deterministic: same image, same chip, same step, cold
  and warm caches.
- Stopped at 18:28:33Z with `tt model stop changh95/GR00T-N1.7-3B-p150`: exit 0 after 164 s, `killed — mesh reset
  ran` again, scoped to chip 3 (its heartbeat restarted, 404 against ~71,800 on chips 0-2). Vision, speech and llm
  still answered; all chips fw 19.17.1.0. No tt-flash or tt-installer was alive before the stop.
- **Chip 3 is free.** GR00T stays down as an optional group (DECISIONS 22).

What it is not: not a missing device (the device opened, and the vision tower's weights converted onto it in 1-23 s),
not the stray tt-flash (the first hang began 9 minutes before tt-flash started; the second ran with no tt-flash
alive), and not slow host work (no syscalls, no cache writes, flat memory).

Leads for whoever picks it up (not tried; each needs chip time):
- The bundle serves with `GR00T_DIT_BACKEND=megakernel` (the "TTPolicy default since 2026-09-18"). The hang sits
  right where the megakernel's arena is built (`Gr00tTT.from_pretrained` after the vision tower). A boot with the
  ttnn DiT backend would show whether the megakernel path is the cause.
- The bundle's tt-metal is v0.79.0-dev20260914; the chips run firmware 19.17.1. A firmware mismatch would fit a
  device-side busy-wait.
- research/ttcli.md's fallback: serve GR00T on chip 0 (vision moves to chip 3), to rule out the chip or its host path
  (tt-model issue #181).
- Ask the bundle's author (changh95) whether N1.7 p150 has been served on a p300c.

### Placement test, DECISIONS 27 (19:00-19:23Z): GR00T hangs on chip 0 too

Log: `hw/placement.txt`; 15-second samples in `hw/placement.tsv`.

- 19:00:03Z: no tt-flash, installer or tt-smi alive. `tt model stop <vision manifest>`: clean, 4.3 s.
- GR00T served on **chip 0** (`--device-id 0 --port 21030`), and vision on chip 3 right away.
- **Vision on chip 3 was ready in 75 s.** **GR00T on chip 0 was NOT ready after 1200 s.** Its log stopped at the same
  line (`convert Qwen3VlVisionModel: done`), with the same syscall-free spin (4375 voluntary context switches, all in
  the first minute).
- So the hang does not depend on the chip and is not tt-model #181: chips 0 and 3 sit on different boards, and chip
  0 is the one the manifest's `TT_DEVICE_ID=0` names. Three boots on two chips (cold, warm, warm) hung at the same step.
- Restored per DECISIONS 27: GR00T stopped (`killed — mesh reset ran`, 165 s, scoped to chip 0); vision stopped on
  chip 3 (clean, 4.7 s) and served again on chip 0 (ready in 35 s). Speech and llm answered throughout. All chips
  read fw 19.17.1.0. Layout: vision 0, speech 1, llm 2, chip 3 free. GR00T stays optional and down.

What is left: the bundle itself (megakernel DiT build in `Gr00tTT.from_pretrained`) on this software stack
(firmware 19.17.1, KMD 2.10.0) is the remaining suspect. That is for the bundle's author or a debug session; it goes to
the user.

### GR00T's Hub history (read-only, 19:27Z)

`changh95/GR00T-N1.7-3B-p150` has 22 commits. The one served today, b721b26d41 (2026-11-15), and the 2026-11-13
push use image `fe9b3da76223`. Older revisions:

| Revision | Date | Image | `GR00T_DIT_BACKEND` |
|---|---|---|---|
| d173d98ee2 | 2026-09-28 (v1 era; adds the LIBERO demo) | `4cfc5e1ffe29` | megakernel ("Stage-2 release: DiT denoise as one persistent megakernel", 09-17 21:31) |
| 36a48f0767 | 2026-09-17 13:33 | `bb2d79337305` | not set (before the megakernel release) |

Every revision sets `TT_DEVICE_ID=0`. Plan (lead, DECISIONS 31): after the H-steps, if df > 80 GB (110 GB now), one
pinned try of the v1-era d173d98ee2 on chip 3 with the 20-minute bound. If that also hangs, 36a48f0767 (pre-megakernel)
is the next experiment. It would separate the megakernel DiT path from everything else, but it is not in this window.

### v1-era revision on chip 3 (DECISIONS 31, 20:06-20:31Z): the same hang

- Pulled through tt: `tt model pull changh95/GR00T-N1.7-3B-p150@d173d98ee2955422c7d49e9a99dfc3e7732e9df5 --bundle`
  (82 s; image `4cfc5e1ffe29`, megakernel DiT, 2026-09-28).
- Served `--device-id 3 --port 21030` at 20:07:56Z. Its log stopped at the same line (20:08:39 `convert
  Qwen3VlVisionModel: done`), then the same syscall-free spin for 20 minutes; `/health` never answered
  (`serve/gr00t-v1-boot.tsv`, `hw/gr00t-v1.txt`).
- Stopped through tt at 20:28Z (`killed — mesh reset ran`, 163 s, chip 3 only). The current revision was re-pulled
  (12 s) so tt-model's installed record matches Tacit's recipe again (b721b26d41, image `fe9b3da76223`).
- **Conclusion:** GR00T N1.7 p150 hangs at the same step on two chips and two bundle revisions (Nov and Sep images, both
  with the megakernel DiT backend). It is the bundle on this stack (firmware 19.17.1, KMD 2.10.0), not tt or the
  chip. The one untried lever is the pre-megakernel revision 36a48f0767 (2026-09-17, image `bb2d79337305`). GR00T stays
  optional and down. A user item: ask its author.
