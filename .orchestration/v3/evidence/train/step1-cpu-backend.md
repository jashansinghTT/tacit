# train step 1: tt_rsl_rl installed by our command, cartpole trained on the CPU backend end to end

Written 2026-12-10 18:17 UTC. Worktree `~/tacit-wt/v3-train` at `cb567e2`. Core's CLI layout (which registers
`cli/train.py` by name, v3 D20) is not on main yet, so these runs use a 4-line entry that registers the module on
today's app (`/tmp/train-dev/dev.py`); the human pass through `tt robotics train` follows once core's layout is on main.
Home: the checkout (`TT_ROBOTICS_HOME` = repo root), so the tool is in `tools/tt_rsl_rl/` and runs in `data/train/`.

## Install (first run, 17:57-18:15 UTC)

The first attempt (17:57) was stopped by me after 12 min: a cache-prewarm I had started was pulling the same torch wheel,
doubling the load on PyPI (~77 KB/s per stream). It ended in the install failure card, as designed (the wording
"exited with -15" now reads "was stopped by signal 15"):
```
Training cartpole on the CPU (upstream rsl_rl PPO, 8 threads): 1024 envs × 24 steps × 100 iterations, seed 0
   run tr_20261210-175754-cartpole · ~/tacit-wt/v3-train/data/train/tr_20261210-175754-cartpole
 ✓ Fetch tt_rsl_rl 69b06dc  17.8s
 ✓ Create its Python 3.12 environment
 ✗ Install torch 2.11 (CPU) and rsl_rl  12m 01s
╭─ ✗ Could not install torch (CPU) and rsl_rl ─────────────────────────────────╮
│                                                                              │
│  uv exited with -15.                                                         │
│   Downloaded onnx                                                            │
│  Training did not start.                                                     │
│  → Check the network, then run `tt-robotics train --setup` again: it         │
│  continues where it stopped                                                  │
│  Log: /home/jashan/tacit-wt/v3-train/tools/tt_rsl_rl/install.log             │
│                                                                              │
╰──────────────────────────────────────────────────────────────────────────────╯
```
`train --setup` then continued where it stopped (source and environment skipped, torch from the cache):
```
 ✓ Fetch tt_rsl_rl 69b06dc
 ✓ Create its Python 3.12 environment
 ✓ Install torch 2.11 (CPU) and rsl_rl  5m 40s
```
`install.json`:
```json
{
  "commit": "69b06dc8c13a3483ca61c3bb7bdecf2c2236dd8b",
  "repo": "https://github.com/changh95/tt_rsl_rl",
  "components": {
    "base": {
      "pins": "80bd18e7951e5949",
      "installed_at": "2026-12-10T18:15:53Z",
      "seconds": 340.0
    }
  }
}
```
Tool environment: Python 3.12.14, torch 2.11.0+cpu, numpy 1.26.4, tensordict 0.15.7; checkout at 69b06dc8c13a3483ca61c3bb7bdecf2c2236dd8b (sparse: no docs/).

## Train cartpole on the CPU (18:16:11-18:16:33 UTC)

```
$ tt-robotics train cartpole --backend cpu
Training cartpole on the CPU (upstream rsl_rl PPO, 8 threads): 1024 envs × 24 steps × 100 iterations, seed 0
   run tr_20261210-181611-cartpole · ~/tacit-wt/v3-train/data/train/tr_20261210-181611-cartpole
  (live) iteration 1/100 · reward 22.1 · 4.1s
  (live) iteration 25/100 · reward 278.8 · 12.3s
  (live) iteration 50/100 · reward 305.9 · 15.4s
  (live) iteration 75/100 · reward 500.0 · 18.2s
  (live) iteration 100/100 · reward 500.0 · 21.2s
 ✓ Trained cartpole  100/100 iterations · reward 500.0  21.7s
   checkpoint  ~/tacit-wt/v3-train/data/train/tr_20261210-181611-cartpole/model_99.pt
   log         ~/tacit-wt/v3-train/data/train/tr_20261210-181611-cartpole/train.log
```
tt_rsl_rl's own record for this task (docs/porting/golden, upstream PPO on the CPU, 8 threads): return 500 after
100 iterations in about 20 s. Here: 500.0 in 21.7 s. Run directory: `config.json git job.json metrics.csv model_0.pt model_25.pt model_50.pt model_75.pt model_99.pt run.json train.log `.

The checkpoint is upstream rsl_rl's format: loaded back into the unmodified `OnPolicyRunner` and run deterministically on
64 new cart-pole episodes (seed 1, 500 steps each): `model_0.pt` (untrained) kept the pole up in 0/64, `model_99.pt` in 64/64.

## A real Ctrl-C (18:17:02-18:17:32 UTC)

`tt-robotics train pendulum --backend cpu --json` in a pseudo-terminal; SIGINT sent to the terminal's foreground process
group (what Ctrl-C does) at 18:17:31. The trainer runs in its own session, so it got exactly the one SIGINT the command
passed on; it finished the iteration, saved, and exited:
```
  (live) iteration 178/200 · reward -147.0 · 28.4s · stopping after this iteration (Ctr
 ○ Stopped pendulum  178/200 iterations · reward -147.0  28.8s
   checkpoint  ~/tacit-wt/v3-train/data/train/tr_20261210-181702-pendulum/model_177.pt
   log         ~/tacit-wt/v3-train/data/train/tr_20261210-181702-pendulum/train.log
exit 130
```
stdout (`--json`, abridged): `{"state": "stopped", "iteration": 178, "iterations": 200, "reward": -146.95093130141495, "checkpoint": "/home/jashan/tacit-wt/v3-train/data/train/tr_20261210-181702-pendulum/model_177.pt"}`
The trainer process (pid 155051) was gone at 18:17:32; the checkpoint `model_177.pt` is the state after the last full iteration.

## Tests

`.venv/bin/python -m pytest backend/tests -q`: 285 passed, 5 skipped (baseline 239 + 46 new) at 2e924d3; the train and
chips files: 48 passed at cb567e2 (incl. the chips API). The tests run the real `driver.py` against a fake rsl_rl (`backend/tests/fixtures/fake_tt_rsl_rl`),
send real SIGINTs through the command line (once: stop at the boundary with a checkpoint; twice: stop now, the last
periodic checkpoint stays), and never see the real chips (a fake box: device nodes, driver pid lists, docker).
