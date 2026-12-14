# DEVSTACK-680.1: tt_rsl_rl on a QuietBox 2 — which tasks, how long, on how many chips

Written 2026-12-10 19:39 UTC from the runs' own records (`data/train/<run>/run.json` and `metrics.csv` in `~/tacit-wt/v3-train`), all
started with `tt-robotics train …` from `v3/train`. **One chip only**: 2 and 4 chips were tried in the --take-chips window
(21:05-21:14 UTC) and do not open on this box with ttnn 0.81.1, a tt-metal limit (below, and `680.3-take-chips.md`).

## The box and the software

QuietBox 2: four Blackhole chips on two p300c cards (ids 0-3; firmware 19.17.1.0; KMD 2.11.0), 16 CPU cores, 249 GB RAM,
Ubuntu 24.04. tt_rsl_rl 69b06dc (rsl_rl v5.5.2 + rsl_rl_tt), ttnn 0.81.1, sfpi 7.89.0, torch 2.11.0+cpu, Python 3.12.14.
Chip runs: one container per run with only its chip, tt_rsl_rl's TTPPO, traced, fp32 policy, the p150 mesh-graph descriptor
(one chip of a p300c). CPU runs: upstream rsl_rl PPO, 8 torch threads. The environments always run on the CPU.

**The host was shared**: other sessions ran test workers and benchmarks, and the 1-minute load average was 6-20 during
these runs (each row says its own). The small tasks are bound by the host (environment stepping, noise, dispatch), so
their times move with the load as much as with the backend; read them as what this box gave at that time.

| run | task | where | iterations | return (last) | wall s | first iteration s | s / iteration after it | load 1m start → end |
|---|---|---|---|---|---|---|---|---|
| `20261210-181611-cartpole` | cartpole | CPU, upstream PPO, 8 threads | 100/100 | 500.0 | 21.2 | 2.2 | 0.173 | not recorded (before ac8125c) |
| `20261210-193808-cartpole` | cartpole | CPU, upstream PPO, 8 threads | 100/100 | 500.0 | 11.2 | 0.1 | 0.100 | 12.16 → 12.27 |
| `20261210-191152-cartpole` | cartpole | chip 3, TTPPO 1x1 | 100/100 | 500.0 | 46.6 | 24.9 | 0.108 | 9.88 → 9.42 |
| `20261210-191328-cartpole` | cartpole | chip 3, TTPPO 1x1 | 100/100 | 500.0 | 32.6 | 1.1 | 0.287 | 7.99 → 14.44 |
| `20261210-181702-pendulum` | pendulum | CPU, upstream PPO, 8 threads | 178/200 | -147.0 | 28.4 | 0.2 | 0.154 | not recorded (before ac8125c) |
| `20261210-191540-pendulum` | pendulum | chip 3, TTPPO 1x1 | 200/200 | -139.4 | 28.5 | 0.5 | 0.127 | 10.28 → 10.81 |
| `20261210-193121-tracking12` | tracking12 | CPU, upstream PPO, 8 threads | 300/300 | 188.6 | 406.3 | 1.1 | 1.350 | 19.2 → 13.13 |
| `20261210-191402-tracking12` | tracking12 | chip 3, TTPPO 1x1 | 300/300 | 192.6 | 96.4 | 14.5 | 0.262 | 13.84 → 10.83 |
| `20261210-190818-remote` | remote (tracking12 over the env bridge) | CPU, upstream PPO, 8 threads | 30/30 | 66.2 | 25.2 | 0.8 | 0.800 | 7.47 → 10.9 |
| `20261210-192818-remote` | remote (tracking12 over the env bridge) | chip 3, TTPPO 1x1 | 30/30 | 56.9 | 11.4 | 0.8 | 0.287 | 5.49 → 6.71 |
| `20261210-192925-g1-walk` | g1-walk | CPU, upstream PPO, 8 threads | 10/10 | -0.1 | 115.0 | 9.1 | 11.594 | 6.67 → 20.26 |
| `20261210-191610-g1-walk` | g1-walk | chip 3, TTPPO 1x1 | 30/30 | 1.8 | 93.3 | 17.1 | 2.482 | 10.02 → 19.88 |

"first iteration" is the time to the first logged iteration: start-up, and on the first chip run on a cold kernel cache
the compilation of the kernels (24.9 s; 1.1 s once they are in the tool's cache). Returns are the mean episode return of
the last iteration (upstream's `Train/mean_reward`).

## What it shows

- **All four tasks train on one Blackhole chip of this box** through `tt robotics train`. cart-pole reaches 500 (the
  maximum), pendulum -139.4 (tt_rsl_rl: about -150 is solved, a random policy -1224), tracking12 192.6 (tt_rsl_rl's CPU
  reference: 190.7 ± 1.4 after 300 iterations). The cart-pole checkpoint keeps the pole up in 64/64 new episodes (sim).
- **Where the chip pays off: the larger networks.** Per iteration, tracking12 (MLP 128-128-64, 2048 envs) 0.262 s on the
  chip vs 1.350 s on the CPU (5.2x; tt_rsl_rl measured 77 s vs 230 s for the run on its quiet 64-core host); the G1
  (MLP 512-256-128, 4096 robots in MuJoCo) 2.48 s vs 11.6 s per iteration (4.7x; tt_rsl_rl: 1.35 s vs 3.9 s on 64
  cores, where the CPU simulation is 76 % of an iteration); tracking12 over the env bridge 0.287 s vs 0.800 s (2.8x).
- **cart-pole and pendulum gain nothing**: 0.10-0.29 s per iteration either way. Their 64-64 networks are too small; the host
  side dominates, as tt_rsl_rl's own PERF.md says for these tasks.
- **g1-walk is long on one chip here**: 1500 iterations at ~2.5 s would take about an hour on chip 3 (tt_rsl_rl: 34 min on
  one chip of its host, 28 min on its 8-chip tray). Only 30 iterations were run (enough to time it and to get a checkpoint);
  a full run needs a one-hour window.

## Mesh shapes on a QuietBox 2

| chips | mesh | descriptor (ttnn 0.81.1 wheel) | status |
|---|---|---|---|
| 1 (any chip) | 1x1 | `p150_mesh_graph_descriptor` | works (chip 3, all tasks above) |
| 2 (one p300c card: 0+1) | 1x2 | `p300_mesh_graph_descriptor` | does not open (tried twice, 21:05Z and 21:11Z): tt-metal fabric setup TT_FATAL, below |
| 4 (both cards: 0-3) | 2x2 (what `p300_x2` declares; tt-robotics asked 1x4 before 5b3436b) | `p300_x2_mesh_graph_descriptor` | does not open (21:13Z): the same TT_FATAL |

Why (from the runs' logs, `data/train/tr_20261210-2105…`, `-2111…`, `-2113…/train.log`):

1. The ttnn 0.81.1 wheel does not ship tt-metal's `tests/tt_metal/tt_fabric/physical_groupings/` directory, so a mesh of
   more than one chip fails at once: `SAT placement: mesh 'M0' (mesh 0) has no grouping in the provided valid-groupings
   map`. tt-robotics now writes a grouping file per multi-chip run and points `TT_METAL_PHYSICAL_GROUPING_DESCRIPTOR_PATH`
   at it (5b3436b); that moves the run past this error.
2. tt-metal does not know this box's motherboard: `Unknown motherboard 'B850M-C' for chip_id=0 (bus_id=0x1) — falling
   back to bus_id as tray_id. Add this motherboard and its bus IDs to mobo_to_bus_ids in physical_system_discovery.cpp.`
   Each chip becomes its own tray, and no grouping can be placed: `Physical groupings: Mesh graph descriptor 'M0': no PGD
   grouping could be placed on the PSD (1 topology match(es))`, then `TT_FATAL ... SAT placement: mesh 'M0' (mesh 0) has
   no PGD grouping and no embeddable MGD fallback`. The table is hard-coded in tt-metal (three server boards; also in a
   newer tree on this box, v0.81.0-dev20261017+6). Naming each chip's tray (its bus number) in the grouping file did not
   help (tried at 21:13Z, reverted). The fix belongs in tt-metal (add the QuietBox 2's board); until then, training here
   runs on one chip, and several runs can use the four chips side by side.

The models on the chips were stopped and served again around each try (`--take-chips`, `680.3-take-chips.md`).
