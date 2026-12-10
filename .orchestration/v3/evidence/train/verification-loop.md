# train slice 1: ECC verification-loop report

Written 2026-12-10 19:50 UTC. Branch `v3/train` at `f1b34a7` (main `89d4b71` merged at `7a6e9ad`), worktree `~/tacit-wt/v3-train`, its own
`.venv` (Python 3.12.14). 28 commits of the slice (`git log main..v3/train --no-merges`), nothing pushed.

| Phase | Result | What was run |
|---|---|---|
| Build | PASS | the package imports with the new modules (`.venv/bin/python -m py_compile` on every changed .py: ok); `tt-robotics --help` lists `train` (Train) and `sim` (Simulate) through core's loader |
| Types | NOT CONFIGURED | the repository has no type checker in its project or CI |
| Lint | PASS (new code) | ruff 0.17.7 `--select E,F,W,B,UP,SIM,I --line-length 140` on every file this slice added: all checks passed (B008 ignored: `typer.Option` defaults are Typer's idiom, used across the CLI). Files it only touched (`sim/tt_robotics_sim/policy.py`, `serve.py`, `_legacy.py`) keep their earlier findings; the slice adds none there |
| Tests | PASS | at f1b34a7 (after merging main with policy's slice 1 and adding the metrics and video endpoints), separate calls: backend 429 passed, 6 skipped; contract 91 passed; sim 148 passed, 15 skipped. Earlier, at d6689fb: `backend/tests` 376 passed, 6 skipped (baseline 239 passed, 5 skipped at 33b1ec4; main's own tests grew too); `tests/contract` 91 passed; `sim/tests` 148 passed, 15 skipped (baseline 147 + the format test). New: test_train.py (53), test_sim.py (10), test_chips.py (7), test_train_box.py (1, on the box with a lent chip: passed 19:09Z), sim test_policy.py (+1). Coverage not measured (pytest-cov is not in the environment) |
| Security | PASS | diff vs main: no tokens, keys or passwords; no `shell=True`, `eval`, `exec`, `pickle.loads`; subprocesses take argv lists. Downloads: tt_rsl_rl by commit sha, sfpi by sha256, the run image from a digest-pinned base; `tarfile` extraction with `filter="data"`. Chip runs: no `--privileged`, only the claimed `--device` nodes, this uid, read-only tool mounts. `torch.load(weights_only=False)` on checkpoints, as upstream rsl_rl does (the user's own files) |
| Diff | PASS | 32 files, +3817/-5. All in the card's folders (`robotics/chips*.py`, `robotics/train/`, `robotics/sim/`, `cli/train.py`, `cli/simulate.py`, `backend/tests/`), plus: `.gitignore` (`/tools/`), and the lead's regression for policy (`sim/tt_robotics_sim/policy.py`, `serve.py`, one line in `_legacy.py`, `sim/tests/test_policy.py`). No edits to `app.py`, `cli/__init__.py` or other cards' modules |

Overall: READY for review (slice 1: 680.1 one chip, 680.2, 680.3 without `--take-chips`, 680.4, 680.5, 685.2 loopback).

Target: VERIFIED on this QuietBox 2 for chip 3 and the CPU (evidence in this directory: `680-human.md`,
`680.2-680.4-chip-run-and-ctrl-c.md`, `680.3-chips-and-isolation.md`, `680.5-sim-checkpoint.md`, `685.2-isaac-bridge.md`,
`qb2-results.md`). NOT PERFORMED: 2- and 4-chip runs (need a window on chips 0-2), `--take-chips` (next slice), Isaac Sim
(no NVIDIA GPU here), `tt robotics …` through the forwarder (after merge: the integration tt installs from main).

Next permitted step: the lead's merge gate in this worktree at f1b34a7; a 2-chip and a 4-chip window for 680.1.

Issues found and fixed in this slice by using it (each with its commit): one chip of a p300c needs a mesh-graph descriptor
(020bbb4); the sfpi compiler needs libmpc/libmpfr/libexpat and ttnn libatomic in the image (020bbb4, 6799f07); the image
knows neither this uid nor git (c0c30a3); uv's venv names its Python by a version-agnostic link (62dd87a); the container
needs the host network for the env bridge (c7ab67b); render() now means `demo <verb>` (22fc91f); POST answers {job} only
(d6689fb); a new home fetched the 80 MB toolchain again, now kept in a per-user cache (49a96fb).
