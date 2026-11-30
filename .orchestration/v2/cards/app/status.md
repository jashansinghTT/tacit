# Status: app
State: running
Updated: 2026-11-30T17:01:59+00:00

## Works
- Slice 1 (packaging and paths) committed on v2/app at 53efb04 (3 commits). Evidence:
  .orchestration/v2/evidence/app/slice1-packaging.md.
  - Root pyproject.toml: distribution `tacit` 2.0.0b1, script `tacit = tacit.cli:app`, packages
    backend/tacit + sim/tacit_sim, extra `robot` (mujoco, pyarrow, CPU torch 2.14.1 by URL+sha256).
  - hatch_build.py puts web/dist → tacit/_web, recipes → tacit/_recipes, models/cohost-vision →
    tacit/_vision, Panda model → tacit/_menagerie into a real wheel; editable installs need no web build.
  - config.py: assets from the package, checkout fallback; state under TACIT_HOME (checkout: repo root,
    installed: ~/.tacit; TACIT_DATA still wins); no mkdir at import (app startup calls ensure_dirs()).
  - /api/health → {ok, version, home, recipe, pid}. `tacit --version` (80 ms, prints git sha),
    `tacit serve` (foreground uvicorn, refuses a busy port, writes/removes $TACIT_HOME/run/app.json).
  - backend/tacit/recipes/default.toml: the four groups from deploy/stack.yaml (used by slice 3).
  - Tests: backend 65 passed (55 + 10 new), sim 37 passed + 2 skipped. Wheel built, installed with
    `uv tool install` in an isolated tool dir, `tacit serve` served /, /assets, /sim, /api from the package.

## Next
- Slice 2: job log lines (stored, streamed, GET …/log?after=), GET /api/jobs, cancel, tt-style error,
  cli/argv on jobs and stages, backend/tacit/commands.py (render, render_tt), /api/pipeline and
  /api/skills/{id}/pipeline (robot steps via tacit.robot.api.pipeline_state, stubbed until it lands).

## Blockers
None.

## For the lead
- Slice 1 can merge on its own (no conflict with other cards expected). After merging, the root
  ~/tacit/.venv needs `uv pip install -e backend[dev]` again (typer, rich are new backend deps) or,
  better, `uv pip uninstall tacit-backend tacit-sim && uv pip install -e '.[robot]' pytest pytest-asyncio respx`.
- robot card: its CLI verbs go in backend/tacit/cli/robot.py with `def register(app: typer.Typer)`;
  cli/__init__.py already imports it when the file exists (no edit to __init__ needed).
- In the wheel the Panda model is found through TACIT_SIM_PANDA_DIR, set by tacit.config when
  tacit/_menagerie exists (no change to sim/).

## Needs the user
