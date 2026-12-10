# DEVSTACK-680 (and 685.2), train slice 1: human pass

Written 2026-12-10 19:46 UTC. `v3/train` at `d6689fb` (main 640f288 merged). The commands are the ones a developer
types in a checkout (`.venv/bin/tt-robotics`, CONTRIBUTING); the slice is not on main, so `tt robotics …` (the team's
integration tt) does not have it yet; it runs the same CLI once merged. Chips: chip 3 in the lead's window (19:08-19:36Z,
handed back 19:28Z); chips 0-2 are core's demo stack and were never touched.

## The pass

1. **Fresh login shell, the commands as typed** (19:44:26-19:44:47): `680-human.sh` run with `env -i … bash -l`; full
   output in `680-human.txt`. `--version`, `--help` (train under Train, sim under Simulate), `train --help`, `train --list`,
   `train cartpole --backend cpu` (100/100, 500.0, live lines every tenth), `sim --help`, `sim --checkpoint <that run>`
   (64/64 task check, MP4), then the refusals: `train cartpole` with every chip held → "Chips 0, 1, 2, 3 are in use" naming
   the four models (chip 3 then served policy's X-VLA); `--chips 0` → "Chip 0 is in use" (vision co-host); `--backend cpu
   --chips 3` → usage error (exit 2); `--job /dev/null` → "is not JSON" (exit 2). Nothing was started by the refusals.
2. **A real Ctrl-C from a fresh login shell** (19:45:06-19:45:20): `bash -l -c '… tt-robotics train pendulum --backend cpu'`
   in a pseudo-terminal, SIGINT to the terminal's foreground group at iteration ~40:
```
   (live) iteration 45/200 · reward -155.1 · 13.9s · stopping after this iteration (Ctrl
Script started on 2026-12-10 19:45:06+00:00 [COMMAND="env -i HOME=/home/jashan USER=jashan LOGNAME=jashan TERM=xterm PATH=/usr/bin:/bin bash -l -c 'cd ~/tacit-wt/v3-train && date -u +%T && .venv/bin/tt-robotics train pendulum --backend cpu; echo "[exit $?] $(date -u +%T)"'" <not executed on terminal>]
 ○ Stopped pendulum  45/200 iterations · reward -155.1  14.5s
   checkpoint  ~/tacit-wt/v3-train/data/train/tr_20261210-194506-pendulum/model_44.pt
   log         ~/tacit-wt/v3-train/data/train/tr_20261210-194506-pendulum/train.log
[exit 130] 19:45:20
```
   No trainer process left. The same on chip 3 at 19:13 (`680.2-680.4-chip-run-and-ctrl-c.md`): container gone, chip free.
3. **On chip 3** (19:09-19:28): the isolation probe, the first chip run (after two fixes found there), a Ctrl-C, the 680.1
   one-chip runs and tracking12 over the env bridge on the chip: `680.2-680.4-chip-run-and-ctrl-c.md`, `qb2-results.md`.
4. **The API, through the app** (19:45:28-19:45:56): `tt-robotics ui --port 8730` (train's port, this checkout's home), then:
   `GET /api/robotics/chips` (four chips with holder, p300c, temperature, power, the telemetry watcher), `GET /train/tasks`
   (five tasks, all four components installed), `GET /train/runs`; `POST /train {task: cartpole, backend: cpu,
   iterations: 20}` → job `job_04f8ee36`, `job.cli` = `tt robotics train cartpole --backend cpu --iterations 20`, done in
   4 s, result the TrainRun, progress in the job log; `POST /sim {checkpoint: tr_20261210-194536-cartpole, episodes: 16}` →
   job done, result a SimResult (task check 0/16: 20 iterations is not enough, and it says so) with the MP4; `POST /train
   {chips: [0]}` → 409 `chips_busy` naming the vision co-host; `POST /sim {checkpoint: tr_nope}` → 400. App stopped with
   the lifecycle's `stop_app` (checks the pid and the home). One fix from this: the POST answers are `{job}` only (d6689fb).

## Definition of done, point by point

| # | Done means | Here | Status |
|---|---|---|---|
| 680.1 | Results on a QuietBox 2: which tasks, how long, how many chips | `qb2-results.md`: cartpole, pendulum, tracking12, g1-walk (30 it), tracking12 over the bridge, on 1 chip and on the CPU, with load | PASS for 1 chip; 2 and 4 chips NOT RUN yet (need a window on chips 0-2) |
| 680.2 | `train` runs at least one task end to end on this box and produces a checkpoint | cartpole on chip 3: 100/100, 500.0, `model_99.pt` (19:11:52-19:12:43); all four tasks on chip 3 | PASS |
| 680.3 | With models served: only free chips, or with the flag stop and restore them; never opens a held chip | refusals above, held chips named, nothing started; isolation probe on the box; tests (holders, claims, guard, abandoned open) | PASS for "only free chips" and "never opens a held chip"; `--take-chips` (stop and restore) NOT YET: next slice |
| 680.4 | Ctrl-C stops cleanly and releases the chips | chip 3 (19:13) and fresh login shell (19:45): after the iteration, checkpoint, exit 130, chip free, no container | PASS (restoring served models belongs to `--take-chips`) |
| 680.5 | The trained policy loads and runs in the framework's simulator | `sim --checkpoint`: cartpole 64/64 + MP4; G1 chip checkpoint in MuJoCo + MP4 (`680.5-sim-checkpoint.md`) | PASS |
| 680.6 | A walkthrough covers one task from start to checkpoint | docs card | not this card's |
| 680.UI | Train page | ui card, against `/chips`, `/train/*`, `/sim` (built and checked above) | API ready |
| 685.2 | Connects to Isaac Sim on an NVIDIA GPU | tt_rsl_rl's env bridge: `sim --env` and `train --env` on loopback, CPU and chip 3 (`685.2-isaac-bridge.md`); Isaac itself | loopback PASS; Isaac Sim NOT RUN (no NVIDIA GPU here; runbook given) |
