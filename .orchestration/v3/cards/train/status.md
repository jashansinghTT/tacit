# Status: train

State: running
Updated: 2026-12-10 17:58 UTC

## Works

- Worktree env: `.venv` (Python 3.12.14, same packages as `~/tacit/.venv`). Baseline at 33b1ec4: backend 239 passed
  5 skipped, contract 90 passed, sim 147 passed 15 skipped (`evidence/train/baseline.md`).
- Written (uncommitted, in test): `robotics/train/tool.py` (installs tt_rsl_rl 69b06dc into
  `TT_ROBOTICS_HOME/tools/tt_rsl_rl/`: components base / tt / g1, one progress line per step, resumable, sfpi sha256),
  `robotics/train/driver.py` (one run in the tool's interpreter, JSON events, Ctrl-C stops at an iteration boundary with
  a checkpoint), `robotics/train/__init__.py` (tasks, plan(job), run, runs), `cli/train.py` (panel Train).
- `train --list` works. First real install + `train cartpole --backend cpu` running now.

## Next

Tests (fake rsl_rl, real driver, real SIGINT through the CLI); finish step 1 evidence; then step 2 (chips).

## Blockers

None. The network is slow (~70 KB/s at times); installs take a while.

## For the lead

- Finding for step 2: unprivileged user namespaces are disabled on this box (`kernel.unprivileged_userns_clone=0`,
  `apparmor_restrict_unprivileged_userns=1`), so tt_rsl_rl's namespace mask cannot run here. Chip runs will use a
  container given only `--device /dev/tenstorrent/N` (as the card allows). Its device guard reads a tray description
  (`scripts/tray_env.sh`, written for their nodes 16-23); the install writes one for this box's chips.
- One line outside my folders: `.gitignore` gets `/tools/` (in a checkout TT_ROBOTICS_HOME is the repo root, so the
  install lands in `tools/tt_rsl_rl/`).
- `cli/train.py` relies on core's MODULES loader (core's `cli/__init__.py`, not on main yet) to be registered; I do
  not touch `cli/__init__.py`. Until core's layout merges I test with my own app; the human pass needs it on main.
- `robotics/__init__.py` is byte-identical to policy's, so the merge is clean.

## Needs the user

Nothing.
