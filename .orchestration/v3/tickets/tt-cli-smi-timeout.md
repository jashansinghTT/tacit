# Draft issue for tenstorrent/tt-cli (not filed; for the user to file)

**Title:** `tt model list` and `tt serve` hang forever when tt-smi blocks opening a chip

## What happens

`tt model list` (with neither `--hw` nor `--all`) and `tt serve` (without `--device`) detect the board by running
`tt-smi -s` and wait for it with no time limit. When the driver blocks a fresh open of `/dev/tenstorrent/N`, tt-smi
never returns, so neither does tt: no output and no error. The command never reaches the "device detection skipped" warning that already exists for a failing tt-smi.

## Where

- `src/tenstorrent/backends/smi.py`, `SmiBackend.raw_snapshot()`: `self.runner.capture([smi, "-s", "-f", out_file],
  tool=TOOL)`, no `timeout=`.
- Callers that would degrade gracefully if it raised: `commands/model.py:_detect_device()` (warns "device detection
  skipped … use --hw <device> or --all" and lists everything) and `commands/serve.py:_autodetect_device()` (step
  "auto-detect unavailable", "pass --device"). Also `tt device status/info`, `tt report`, `tt update`, `tt report
  bundle`, which need the snapshot and should fail with a card instead of hanging.

## How it was seen (2026-12-10, QuietBox 2, four Blackhole p300c, kmd 2.11.0, tt-smi 6.1.0, kernel 7.0.0-34)

With a model serving on every chip, a fresh `open()` of `/dev/tenstorrent/N` blocked inside the driver
(`tt_cdev_open`). `ps` at 17:59 UTC showed four `tt-smi -s -f /tmp/tt-smi-snapshot-…/snapshot.json` processes in
state `D` (uninterruptible), running for 15 to 46 minutes (the team traced them to `tt model list` and `tt serve` calls that never
returned); by 18:00 UTC they had exited. The Hub answered in 0.08 s; the network was not involved. `tt model list --hw p300x2` and
`tt serve … --device …` skip the snapshot and work.

The cause on that box: a GR00T N1.7 server had spun at full CPU on chip 3 since 01:49 UTC while holding it. It was
stopped with `tt model stop` at about 17:56 UTC; the kernel log shows chip 3 (`0000:04:00.0`) re-initialised at
17:57:03 UTC, and the four blocked tt-smi returned by 18:00 UTC. So one hung server on one chip is enough to make
every plain `tt model list` on the machine hang.

## Suggested fix

1. Give the detection snapshot a timeout (tens of seconds at most; a healthy `tt-smi -s` returns in seconds), so the existing
   "device detection skipped (tt-smi timed out after Ns)" warning appears and the command carries on.
2. Make the timeout real for a child stuck in the driver: `subprocess.run(..., timeout=)` kills the child and then
   calls `process.wait()` with no limit, and a process in state `D` does not die until the kernel call returns, so
   `Runner.capture` would still hang. Use `Popen` + `communicate(timeout=)`, and on timeout `kill()` and give up on
   the child (do not wait for it), saying in the warning that a tt-smi was left blocked on the device.
3. Tests: a fake `tt-smi` that sleeps past the timeout → `tt model list` prints the skip warning and lists all
   models; `tt serve` falls back as when tt-smi fails.

A blocked open itself is a driver matter (kmd), not tt-cli's; this issue is only about tt not hanging with it.
