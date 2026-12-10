# Robotics bundles on this QuietBox 2 (chip 3)

Times from `date -u`. Raw logs next to this file: `chip3-n17-stop.log`, `serve-n16.log`.

## GR00T N1.7 (changh95/GR00T-N1.7-3B-p150): hung at start, stopped

- Container `tt-model-gr00t-n1.7-3b-p150-default`, started 2026-12-10T01:49:17Z on `/dev/tenstorrent/3` (by `tacit up`
  2.0.0b2). `tt model ps` showed it `starting` after 16 h; `GET /health` on :21030: connection reset.
- Its log stops at `2026-12-10 01:49:24.572 convert Qwen3VlVisionModel: done in 1s` (v2 DECISIONS 37: the same hang).
- 2026-12-10T17:58:24Z `tt model stop changh95/GR00T-N1.7-3B-p150`: exit 0 after 2m 43s. tt-model reports the server
  ignored SIGTERM, so it was killed and `tt-smi -r` reset chip 3; chips 0-2 were not reset (in use).
- After (lead, from dmesg): container gone, chip 3 re-initialised 17:57:03Z, the four tt-smi processes blocked in
  state D (pids 3874519 3950306 3955044 4000019) returned by 18:00Z.

## GR00T N1.6 (changh95/GR00T-N1.6-3B-p150 @ 5fc9e2d5)

- 2026-12-10T18:01:34Z `tt serve changh95/GR00T-N1.6-3B-p150 --device-id 3 --port 21030 --yes` (tt 1.3.0b1, tt-model
  d121c50). Bundle image 0.98 GB (`docker load tt-model/gr00t-n1.6-3b-p150:91a79bbf258e` done by 18:03Z), weights
  `nvidia/GR00T-N1.6-3B` 6.57 GB: 1.3 GB by 18:05Z (about 10 MB/s).
- 18:06:40Z container started on chip 3; 18:06:44 device open (fabric, program cache); 18:06:48 last log line:
  `Loading pipeline: Gr00tTT.from_pretrained(n16, embodiment=gr1, layout=gr1, policy={'dtype_policy': 'mixed_dit',
  'dit_backend': 'megakernel', ...})`; 18:06:53 the converted-weight cache (2.6 GB,
  `weights/gr00t-tt/n16/d0814e7ecb19/...`) written and marked `.complete`. After that, for 20 minutes: no log line,
  no kernel compiled (kernel cache last written 18:06:47, only the dispatch kernels of device open; the card says the
  first start compiles about 0.36 GB of kernels), no file written, process IO counters flat (rchar 191.8 MB, wchar
  2.80 GB), memory flat at 2.24 GiB, `/health` connection reset. One thread at 100% CPU, almost all of it kernel
  time (utime 21.9 s, stime 1250.8 s at 18:27:15): the server spins inside a system call, i.e. in the driver, right
  after the weights reach the device and before the first program runs. 47 other threads in futex wait.
- dmesg (read by the lead): nothing for chip 3 since 18:06; firmware heartbeat ticking at 18:15.
- 18:27:15Z `tt model stop changh95/GR00T-N1.6-3B-p150`: exit 0 after 2m 42s; SIGTERM ignored, killed, `tt-smi -r`
  on chip 3 (`chip3-n16-stop.log`).
- Verdict: N1.6 does not start on this box (tt-metal v0.79.0-dev20260914 in the bundle image, firmware 19.17.1);
  it stalls one step earlier than N1.7 (which got through the vision-tower conversion). Two GR00T versions stalling
  at load is a finding for the bundles' author (Needs the user: Hyunggi Chang).

## X-VLA (changh95/xvla-base-p150 @ 65eed418): serves on chip 3

- 18:16:35-18:24:13Z `tt model pull changh95/xvla-base-p150` (bundle + `lerobot/xvla-base@cdb7964e` 3.5 GB), no chip.
- 18:53:49Z `tt serve changh95/xvla-base-p150 --device-id 3 --port 21030 --yes`: device opened, weights fp32 -> bf16,
  "Policy ready" in 19 s, warm-up (kernel JIT) 47.4 s, block-stack and BART traces captured, ready at 18:54:49Z
  (boot 66 s). `tt serve` exit 0 with its ready card.
- Re-served through core's command from a fresh `bash -l` (676.1): 18:57:20Z `tt-robotics serve
  changh95/xvla-base-p150 --device-id 3 --port 21030 --yes` -> "Ready in 19.8s · via tt-model" (`676-1-serve-xvla.md`).
- Stops cleanly: `tt model stop` 2.3 s and 2.2 s (it honours SIGTERM, unlike the GR00T server).
- Contract: no structured `/info`, no `/demo` (404): read through the adapter, "reduced". `spec`, `check` (actions
  30 x 20, finite), the pasted `--print` curl: all work. Fixture recorded with `check --record` (now the repo's
  `tests/fixtures/policy/xvla-base-p150`, source "recorded").
- Latency (1 denoising step, the adapter's demo request; this host: AMD Ryzen 7 9700X, 16 threads, AVX-512 BF16):
  check 18:54:58Z client 104.8 ms, server 102.7, inference ("device") 99.9; three quiet runs of 100 at 18:58:09,
  18:58:23, 18:58:37Z: client p50 128.7 / 128.0 / 121.4 ms (within 3.7 % of their mean 126.0; stated tolerance
  10 %), p95 212.0 / 182.5 / 177.6 ms (the box's 1-min load average went from 5.0 to 11.0 during the runs: other
  teams' work), 0 errors (`bench-xvla-quiet-{1,2,3}.json`).
- Against the model card: its device parts are 7.68 ms per denoising step + 3.63 ms for BART; its served 4,927 ms
  (median) was measured on an 8-vCPU AMD EPYC-Rome host where the vision encoder's bf16 convolutions on the CPU take
  4.80 s of the call. Here the same call takes about 100-120 ms: the host part dominates in both, and this Zen 5 CPU
  with AVX-512 BF16 runs it about 40 times faster. Consistent with the card's own breakdown; X-VLA reports no
  device-only time (`timing_ms.inference` is the whole policy call), so `device` here is that call.
- The X-VLA contract patch (`xvla-contract.patch`) was not run on the chip: that needs the author's rebuilt bundle
  image; it is checked device-free against the server code (`xvla-patch-check.txt`).

## GR00T N1.5 (changh95/GR00T-N1.5-3B-p150 @ a6a958d2)

- 18:30:17Z-18:38:30Z `tt model pull` (bundle + `nvidia/GR00T-N1.5-3B`), no chip. Not served yet: chip 3 goes to X-VLA
  (a policy that serves, for sim, UI and qa) per v3 D27.
- Tried 2026-12-10 (slice 2): 20:03:16Z `tt robotics serve changh95/GR00T-N1.5-3B-p150 --device-id 3 --port 21030
  --yes` from a fresh `bash -l` (integration tt). Image tt-model/gr00t-n1.5-3b-p150:32ffd84de31f, weights
  nvidia/GR00T-N1.5-3B@869830fc (5.4 GB, cached). 20:03:23 config, weights, tokenizer; 20:03:23 "Opening device 0"
  (chip 3 in the container); 20:03:30 last log line `Loading pipeline: Gr00tTT.from_pretrained(n15, embodiment=gr1,
  layout=gr1, ...)`; 20:03:38 converted-weight cache (2.5 GB, `weights/gr00t-tt/n15/869830fc749c/...`) `.complete`.
  Then for 10 minutes: no log line, no file written, IO counters flat (rchar 191.2 MB, wchar 2.71 GB), one thread
  spinning almost entirely in kernel time (20:04:56 -> 20:05:26: user +0.05 s, kernel +30.7 s; at 20:13:47 user
  25.9 s, kernel 621.3 s), 47 threads waiting: the same stall as N1.6, at the same step.
- Decision: stopped at 10 minutes, not 20, because the signature was identical to N1.6's 20-minute stall and every
  minute kept chip 3 without a policy (within the lead's 20-minute rule). 20:13:47Z `tt model stop
  changh95/GR00T-N1.5-3B-p150`: exit 0 after 2m 42s; SIGTERM ignored, killed, `tt-smi -r` on chip 3
  (`chip3-n15-stop.log`, `serve-n15.log`).
- Verdict: none of the three GR00T versions starts on this box; N1.5 and N1.6 stall right after the weights reach
  the device (kernel-time spin in the driver before the first program), N1.7 a step later. A finding for the bundles'
  author (Needs the user: Hyunggi Chang).
