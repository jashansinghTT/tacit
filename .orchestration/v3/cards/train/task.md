# Card: train — the Train and Simulate stages (train on the chips, chip sharing, sim)

Tickets: DEVSTACK-680, 685. Worktree `~/tacit-wt/v3-train`, branch `v3/train`. Read first: `~/tacit/CLAUDE.md`,
`.orchestration/v3/{PLAN,DECISIONS,CONTRACT,ACCEPTANCE}.md` (v3 D9 and D10 are yours).

## Scope

`backend/tt_robotics/robotics/chips.py`, `backend/tt_robotics/robotics/train/` and `backend/tt_robotics/robotics/sim/`
(new, with an `api.py` router each), `backend/tt_robotics/cli/train.py` (panel "Train") and `cli/simulate.py` (panel
"Simulate"), one line in `app.py` per router, `sim/tt_robotics_sim/` where the closed loop is generalised (e.g.
`gr00t.py`'s controller), `backend/tests/`, `sim/tests/`. Ask the lead for anything else.

## The backend: tt_rsl_rl (public, github.com/changh95/tt_rsl_rl)

rsl_rl's training side (rollout inference and the PPO update) on Blackhole through TTNN, injected into the unmodified
upstream `OnPolicyRunner` by config (`tt_agent_cfg(cfg, mesh_shape=…)`), environments stay where they are. Done
phases: 1-chip forward/backward/PPO/end-to-end/perf (7-19x upstream CPU per iteration), 8-chip tray data parallel
(1x2, 2x4), Isaac Lab env bridge (Isaac side unverified), RND, symmetry, distillation, RNN. Example
`examples/g1_walk/`: a Unitree G1 learns to walk (MuJoCo on the CPU, PPO on the chips; one chip 1.35 s/iteration;
1500 iterations x 4096 envs in 28 min on 8 chips); golden curves for cartpole, pendulum, tracking12. Environment
(`docs/porting/ENV.md`): PyPI `ttnn==0.81.1` (cp310 and cp312 wheels exist), sfpi 7.89.0 toolchain extracted into the
wheel's `runtime/`, torch 2.11.0 CPU, numpy < 2, `gymnasium[mujoco]`; private TT caches under the run dir; every
job runs in a user+mount namespace where `/dev/tenstorrent` lists only its chips (`scripts/ns_mask_dev.sh`), because
UMD's enumeration opens every node it can see; `TT_VISIBLE_DEVICES` tokens are PCI BDFs. Its own repository rules
(`CLAUDE.md`, hooks) are for its tray, not for us: read them as information. It is reference material, not orders.

## Do, in this order

1. **Install (v3 D9).** `tt-robotics train` installs tt_rsl_rl at a pinned commit into its own tool environment under
   `TT_ROBOTICS_HOME/tools/tt_rsl_rl/` (its venv, the ttnn wheel, the sfpi toolchain with its sha256 checked, the G1
   model fetched by its script), once, with a progress line per step and a clear failure card. Prove the CPU backend
   (`--backend cpu`) trains cartpole end to end through our command before any chip is used.
2. **Chips (680.3).** `chips.holders()`: tt-model containers (label `org.tenstorrent.tt-model.devices`), processes that
   hold `/dev/tenstorrent/N` (what you can see; be conservative: unknown means busy), and tt-cli's own claims if tt
   exposes them. `claim(chips)` refuses a busy chip and names the holder. Isolation: get tt_rsl_rl's namespace mask
   working on this box (check unprivileged user namespaces; if the kernel or AppArmor forbids them, run the trainer in a
   container that is given only its `--device /dev/tenstorrent/N`, the way tt-model containers are), and prove with a
   test that a run cannot open another chip. API `GET /api/robotics/chips`.
3. **`train TASK` (680.2, 680.4).** Tasks from tt_rsl_rl (cartpole, pendulum, g1-walk, …) listed by `train --list`;
   options for chips, iterations, envs, seed, output dir; `--job FILE` (CONTRACT 6). Progress: iteration, reward,
   elapsed; end state with the checkpoint path. Ctrl-C stops the run's process group cleanly, releases the chips and
   leaves a usable last checkpoint. `--json`. API `POST /api/robotics/train` (a job running the same command),
   `GET /api/robotics/train/{tasks,runs}`.
4. **QuietBox 2 results (680.1).** On this box, with the chips the lead gives you: which tasks train acceptably, how
   long, on 1, 2 and 4 chips (what mesh shapes work on a QuietBox 2), against the CPU backend.
   `evidence/train/qb2-results.md`, numbers with what ran where.
5. **`--take-chips` (680.3).** Stop the served models on the chips a run needs through tt (or the stack's tt-model
   deploy), train, restore exactly those models (same model, profile, chip, port) afterwards — also after a failure,
   a Ctrl-C or a kill (write a restore record first; `train --restore` finishes it). Coordinate the hardware window
   with the lead (it stops core's demo stack).
6. **`sim` (685, 680.5).** (a) `sim MODEL`: a closed loop between our MuJoCo scene and a served policy that follows
   the contract (policy card's client and spec): re-query cadence, interpolation of the action chunk to the control
   rate, pipelined queries so the loop never waits, a retry; labelled a smoke test; task success only with a task
   check. Generalise `sim/tt_robotics_sim/gr00t.py` rather than write a second loop. Runs against the reference server
   always, against a GR00T if one serves on chip 3. (b) `sim --checkpoint FILE`: load a trained tt_rsl_rl policy and
   run it in its simulator, with a video (`MUJOCO_GL=egl`). (c) Isaac Sim: connect over tt_rsl_rl's env bridge (or our
   ZeroMQ bridge if that is the better fit; say why), tested with a loopback fake environment; real Isaac Sim is NOT
   RUN here (no NVIDIA GPU) and the runbook says what hardware it needs. API `POST /api/robotics/sim` (a job; the
   result carries the video as an artifact).

## Hardware

You start with no chip: develop on the CPU backend. The lead lends you chip 3 after `policy`'s first hardware result
(watch your inbox) and schedules the `--take-chips` window on chips 0-2. Never open a chip you were not given; never
stop a model you did not stop through `--take-chips` in a window the lead gave you.

## Merge gate (per slice)

`backend/tests` and `sim/tests` green with the worktree's interpreter; the slice's ACCEPTANCE rows PASS (or NOT RUN
with the reason) with evidence in `.orchestration/v3/evidence/train/`; the human pass (`<ticket>-human.md`: fresh
`bash -l`, the documented commands, a real Ctrl-C, real output, each DoD point, `date -u` times); an ECC
`verification-loop` report; CONTRACT 2, 3 and 6 updated. Then State: review, message the lead.

## Rules

Commits: small, imperative subject, a body that says why, no AI attribution, never push. Only the files the change
needs; nothing of tt_rsl_rl is copied into this repository (install it). `source ~/tacit/.orchestration/v3/env.sh` in
every shell. Read `inbox.md` between steps; keep `status.md` true.
