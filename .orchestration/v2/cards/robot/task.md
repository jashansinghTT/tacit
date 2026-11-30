# Card `robot`: a realistic Robot Lab

Owner: `tacit-v2-robot`. Worktree `~/tacit-wt/v2-robot`, branch `v2/robot`. Lead: `LEAD.md`.

## Read first

- `~/tacit/.orchestration/v2/{PLAN,DECISIONS,CONTRACT}.md`. You own CONTRACT section 3 and the robot
  verbs of section 4.
- `research/robot.md`: **your design, all of it**. Sections c (pipeline, presets, defaults), d (CLI
  verbs), e (what the UI shows), f (honest non-goals) and g (files, tests, milestones and gates).
- `research/tacit-map.md` sections 5, 10, 11.1-11.2 (the sim today; the OneCycleLR crash and the
  leaky validation are yours to fix).
- ECC reference skills: `mle-workflow`, `pytorch-patterns`, `python-testing`, `tdd-workflow`,
  `verification-loop`.

## Goal

Replace "20 trials, 20/20" with a robot pipeline a robotics team would trust: task spec with
in-distribution and held-out splits, realistic observations and variation, datasets in standard
formats, step-based training with real validation, evaluation with confidence intervals and paired
baselines, exports that load in other people's tools, and a policy server with parity and soak
checks. Every stage is a job in the shared job system (so the UI shows it) and a `tacit` verb (so
`tt tacit …` runs it).

## Order of work

1. **M1, honest numbers** (robot.md g, milestone 1): `task.py` (TaskSpec v1, split seed ranges),
   `stats.py` (Wilson, Clopper-Pearson, exact McNemar, sample size), `evaluate.py` (parallel episodes
   over splits, failure taxonomy, baselines; a shim keeps `evaluate_policy` working), `train.py`
   (steps, episode-level validation, cosine/EMA/clip, checkpoints, metrics.csv, seeds, resume; fixes
   the OneCycleLR tiny-run crash), LeRobot v3 and v2.1 writers with a validator, `tacit_sim/cli.py`
   (`tacit-sim`, for `--local` and CI). Backend: `backend/tacit/robot/{runs,queue}.py`, the v2 job
   runners in `lab.py` (v1 endpoints keep working as the `quick` preset), and the v2 router
   `backend/tacit/robot/api.py` (CONTRACT 3; included in `app.py` with one line). CLI verbs
   `task`, `dataset`, `train`, `eval`, `export` in `backend/tacit/cli/robot.py` (the `app` card owns
   the CLI framework: build on its slice once merged, or start with a minimal Typer app and merge).
   Commands come from the `app` card's `commands.py`.
   Gate: `realistic` state-only end to end on `sort2` and `kit3` in under 20 minutes; eval tables
   with intervals; datasets validate; all tests green; evidence in
   `~/tacit/.orchestration/v2/evidence/robot/m1.md`.
2. **M2, realistic observations and variation**: `randomize.py`, `observe.py` (`noisy_state` as
   default, `privileged` as oracle), the held-out split, camera datasets (optional, software EGL is
   slow here: keep cameras off by default), MCAP export (ROS 2 types, read back in tests), ONNX export,
   `serve.py`/`client.py` (policy server on port 21031, parity check, soak), DAgger, `deploy` and
   `sim` verbs, `sim/SIM_CARD.md`.
   Gate: test-ood reported; MCAP round trip; a 30-minute soak with 0 errors; `SIM_CARD.md`.
3. **M3 where it is honest**: human demonstration export (S0: the expert's motion as LeRobot and MCAP),
   GR00T paired 50-episode baseline plus the open-loop action check (GR00T is on chip 3 once the stack
   is up: call it read-only, never during a dataset build), the ZeroMQ bridge with its loopback
   equality test, `sim/scripts/isaac_env_server.py` and `isaac_eval_client.py` marked "not run: no
   GPU". The `--source human` generator (mimic) is a stretch; do it only if everything else is done.
4. **M4 (training on a TT chip) is not in this card.** `--device tt:N` and `--policy gr00t` exit 7 with
   the next step, as robot.md (d) and (f) say.

## Scope

`sim/` (package, tests, scripts, README, SIM_CARD), `backend/tacit/robot/`, `backend/tacit/cli/robot.py`,
robot tests in `backend/tests/`, `docs/API.md` (v2 robot section), `docs/SPEC.md` F5. Not `web/` (the
`ui` card builds the screens from CONTRACT 3 and robot.md e; answer its questions through the lead).

## Merge gate

M1 merged first, then M2, then M3, each with: sim and backend tests green, evidence file with measured
numbers (episodes, steps, times, success with intervals), `docs/API.md` updated for what landed.

## Notes

- CPU budget (8 cores / 16 threads, shared with the live models and other sessions): at most 6 sim
  workers, 2 torch threads per seed, `nice 10`; one heavy robot job at a time (the queue).
- Python env in your worktree (`uv venv --python 3.12 .venv` and the sim/backend installs from
  `research/tacit-map.md` 9). The root `~/tacit/.venv` runs `~/tacit`'s code, not yours.
- Your own backend for manual runs: port 18712, `TACIT_HOME` or `TACIT_DATA` inside your worktree.
- New dependencies (mcap, mcap-ros2-support, onnx, onnxruntime, pyzmq) go in optional extras; keep
  `lerobot` optional (the validator works without it; a test loads with it when installed).
