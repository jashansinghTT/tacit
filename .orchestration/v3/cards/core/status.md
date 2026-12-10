# Status: core

State: running
Updated: 2026-12-10 17:47 UTC

## Works

- Read CLAUDE.md, v3 PLAN/DECISIONS (incl. D16)/CONTRACT/ACCEPTANCE/LEAD, card, inbox.
- Worktree venv being created (`uv pip install -e '.[robot]'` + test deps, fastapi 0.162.0 pair per CONTRIBUTING);
  downloads are slow (started 17:32Z).
- Measured: `tt model ps --json` 0.19 s (no chips in it: chips come from docker's device list, as board.py does).

## Next

1. Baseline: backend/tests and tests/contract counts on the untouched branch (when the install finishes).
2. Slice 1 = DEVSTACK-675: step 1 (layout: panels Run/Train/Integrate/Simulate/Adapt/Reference app, `demo` group,
   hidden aliases with one stderr line, `ui`, renderer writes `tt robotics …`) + step 2 (`list`).

## Blockers

None. (tt's `model list --json` lacks `pipeline_tag`: told the lead at 17:47Z; list falls back meanwhile.)

## For the lead

- Layout decisions (will go in CONTRACT 1 with the slice): explicit verb order owned by core in `cli/__init__.py`
  (Typer lists commands before groups, so panel order cannot rely on registration order); the job log stays at top
  level (`tt robotics logs JOB` works for every job, also the robotics command jobs), so there is no `demo logs`;
  the reference app's env-bridge `sim serve|check` moves to `demo sim` (the top-level `sim` is train's).

## Needs the user

Nothing.
