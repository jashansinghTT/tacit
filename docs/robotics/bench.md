# Reading `bench`: latency, the control rate, and the cost of a busy box

`tt robotics bench` answers the question a robot integrator has after `check` passes: can this policy keep my robot
fed at its control rate, here, with everything else this box is doing? It times many requests, splits each one into
where the time went, and turns the round trip and the action horizon into the control rate the policy sustains. Back
to the [guide](GUIDE.md).

The output below is real: X-VLA on chip 3 of a QuietBox 2 on 2026-12-10.

## One run, line by line

```console
$ tt robotics bench xvla-base-p150 -n 100 --control-hz 10
 ✓ 100 queries back to back to http://127.0.0.1:20000  12.7s
✓ xvla-base-p150  http://127.0.0.1:20000  (contract: reduced)
  100 queries back to back (8.09/s), 0 error(s)
  latency ms        p50      p95      max
  client          119.7    147.8    169.1
  server          117.7    144.0    165.9
  device          114.9    140.9    161.1
  control     6.76 fresh chunks/s of 30 actions; executing 30 per chunk keeps up with 203 actions/s (pipelined)
              at 10 Hz: 2 stale action(s) per chunk pipelined; 9.53 Hz average if blocking
  · X-VLA through TT-Robotics' adapter (reduced contract): its server does not publish structured inputs or a demo.
  · timing_ms.device is X-VLA's timing_ms.inference: the policy call, including the vision encoder on the host CPU.
  · The demo request is made by the adapter (a grey frame in every view, zero state); there is no expected output.
```

**`100 queries back to back (8.09/s), 0 error(s)`.** After 3 untimed warm-up queries (`--warmup`), 100 requests
(`-n`), each sent when the previous answer arrived; `--rate 2` would send 2 per second instead. The same request
each time: the server's demo request, or yours with `--observation FILE`. Errors are counted, never hidden.

**The latency table** (milliseconds; p50 is the median, p95 what 1 request in 20 exceeds):

| Row | What it measures | Here |
|---|---|---|
| `client` | The whole round trip your code sees: encoding, HTTP, the server, decoding | 119.7 ms median |
| `server` | The server's own time for the request (`timing_ms.total`) | 2 ms less: HTTP and JSON on the box are cheap |
| `device` | The part the server reports for the model itself (`timing_ms.device`) | 114.9 ms |

Read the notes for what `device` means on each server. For GR00T it is the time on the chip. For X-VLA it is the
whole policy call, including a vision encoder that runs on the host CPU; that is why X-VLA slows down so much when the
host is busy (below). A server that reports no device time shows `not reported`.

**`control`** turns the latency into what a robot loop can do. With L the p95 client round trip (147.8 ms here: plan
for the slow requests, not the median), H the horizon (30 actions per chunk), K the actions executed per chunk
(`--execute`, default all H) and f the robot's control rate (`--control-hz`, default the policy's own fps from
`/info`):

| Number | Formula | Here | Means |
|---|---|---|---|
| fresh chunks/s | 1000 / L | 1000 / 147.8 = 6.76 | New chunks per second, one request at a time |
| keeps up with … actions/s (pipelined) | K x 1000 / L | 30 x 6.76 = 203 | Asking for the next chunk while executing the current one, the robot never runs out of actions up to this rate |
| stale actions per chunk at f | ceil(L x f / 1000) | ceil(147.8 x 10 / 1000) = 2 | Pipelined at f, the first actions of a new chunk are already in the past when it arrives; the loop skips them (28 of 30 are used) |
| average if blocking | K / (K / f + L / 1000) | 30 / (3 + 0.148) = 9.53 Hz | Ask, wait, execute K actions, ask again: the robot pauses L every K / f seconds |

So at a 10 Hz control rate this policy keeps up easily when pipelined (it could feed 203 actions per second), and
loses only 2 actions of each 30-action chunk to latency. With `--execute 10` (re-plan every 10 actions, for a policy
that should react faster) the same box gives 75.9 actions/s pipelined and 8.84 Hz if blocking:

```console
$ tt robotics bench xvla-base-p150 -n 20 --rate 2 --execute 10 --control-hz 10
 ✓ 20 queries at 2 Hz to http://127.0.0.1:20000  10.0s
✓ xvla-base-p150  http://127.0.0.1:20000  (contract: reduced)
  20 queries at 2 Hz (2/s), 0 error(s)
  latency ms        p50      p95      max
  client          115.5    131.8    272.7
  server          113.1    129.1    269.9
  device          110.5    124.2    267.3
  control     7.59 fresh chunks/s of 30 actions; executing 10 per chunk keeps up with 75.9 actions/s (pipelined)
              at 10 Hz: 2 stale action(s) per chunk pipelined; 8.84 Hz average if blocking
  …
```

The `--json` result has every number above, the `explain` sentence, and the inputs (`n`, `rate_hz`, `execute`); its
shape is in [POLICY-SERVER.md](../POLICY-SERVER.md#what-the-commands-print-with---json).

## Under load: `--load`

A robot application does not run its policy alone: perception models answer on other chips, and the host CPU decodes
camera frames. `--load` measures the same requests twice, quiet and then while the perception models answer requests
(at most one in flight per model) and half the host's cores are kept busy, and prints both. It stops the loaded run
after `--load-seconds` (60 by default) with whatever completed, and stops at once if a perception model stops
answering. This is X-VLA (then on port 21030) with the vision co-host on chip 0 answering and 8 busy processes on 16
cores, at 19:48 UTC:

```console
$ tt robotics bench http://127.0.0.1:21030 -n 100 --control-hz 10 --load
✓ xvla-base-p150  http://127.0.0.1:21030  (contract: reduced)
  quiet: 100 queries back to back (6.97/s), 0 error(s)
  latency ms        p50      p95      max
  client          115.9    284.2    865.1
  server          114.0    281.2    862.2
  device          111.4    221.9    761.6
  under load: 77 queries back to back (1.28/s) (time limit reached), 0 error(s)
  latency ms        p50      p95      max
  client          768.6   1342.0   1806.0
  server          765.8   1332.3   1801.5
  device          705.8   1246.8   1745.1
  load        8 busy processes on 16 cores (1-min load average 7.63 before, 19.67 at the end); perception requests:
              rfdetr 120, gaze 118, vggt 60
  control     3.52 fresh chunks/s of 30 actions; executing 30 per chunk keeps up with 106 actions/s (pipelined)
              at 10 Hz: 3 stale action(s) per chunk pipelined; 9.13 Hz average if blocking
  under load  0.75 fresh chunks/s of 30 actions; executing 30 per chunk keeps up with 22.4 actions/s (pipelined)
              at 10 Hz: 14 stale action(s) per chunk pipelined; 6.91 Hz average if blocking
  …
```

The median went from 116 to 769 ms (6.6 times slower) because X-VLA's vision encoder runs on the host CPU, which the
load takes. At 10 Hz, 14 of every 30 actions now arrive too late when pipelined. A policy whose model runs entirely
on the chip loses far less. `--load-cpu N` sets the number of busy processes. Run `--load` only when the perception
models are yours to load: they serve other clients too.

## How far to trust the numbers

- **Repeatability.** Three quiet runs of 100 queries on X-VLA gave a p50 of 128.7, 128.0 and 121.4 ms, within 3.7 %
  of their mean; the p95 moved more (212, 183, 178 ms) because other work on the box came and went. Compare p50s across
  runs; read p95 as what that moment gave. The same `tt robotics bench` at 22:01 UTC, while other sessions ran test
  suites on the host (1-minute load average 14-17 instead of 4-6), gave a median of 170 ms instead of 113 ms: X-VLA's
  host-side encoder shares the CPU with everything else.
- **Against the model card.** X-VLA's card reports 4,927 ms per call, measured on an 8-vCPU EPYC host where the vision
  encoder on the CPU takes 4.8 s of it; its device parts are 7.68 ms per denoising step plus 3.63 ms. On a QuietBox 2's
  Ryzen 7 9700X the whole call takes about 110-120 ms. The host part dominates on both, as the card's breakdown says.
- **What ran where.** The table says client, server, device; the notes say what device means for this server. Nothing
  is reported as chip time that is not.

## Reference

### `tt robotics bench`

Latency of a served policy (client round trip, server total, device time: p50, p95, max) and the control rate it
sustains, from its horizon and the measured latency.

`tt robotics bench [OPTIONS] [MODEL]`. MODEL is a policy's URL or a name from `tt robotics status`; by default the one
that runs.

| Option | What it does |
|---|---|
| `--requests N`, `-n` | Queries to time, after the warm-up (default 50). |
| `--rate HZ` | Queries per second (default: back to back). |
| `--warmup N` | Untimed queries first (default 3). |
| `--execute K` | Actions the robot executes per chunk (default: the whole horizon). |
| `--control-hz F` | The robot's control rate (default: the policy's fps from `/info`). |
| `--observation FILE`, `-o` | Send this `/predict` body (JSON) instead of the server's demo request. |
| `--load` | Measure again while the perception models answer requests and the host CPU is busy; show both side by side. |
| `--load-cpu N` | Busy processes under `--load` (default: half the cores). |
| `--load-seconds S` | Longest the loaded measurement runs; it reports what completed (default 60). |
| `--json` | Print the result as JSON on stdout. |
