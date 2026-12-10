# train: baseline suite counts

Recorded 2026-12-10 17:53 UTC in `~/tacit-wt/v3-train` at `33b1ec4` (= main), with the worktree's own interpreter
(`.venv`: Python 3.12.14, the same package set as `~/tacit/.venv`: torch 2.15.0+cpu, mujoco 4.0.1, fastapi 0.165.0).

| Suite | Command | Result |
|---|---|---|
| backend | `.venv/bin/python -m pytest backend/tests -q` | 239 passed, 5 skipped (103.5 s) |
| contract | `.venv/bin/python -m pytest tests/contract -q` | 90 passed (2.9 s) |
| sim | `cd sim && ../.venv/bin/python -m pytest tests -q` | 147 passed, 15 skipped (72.4 s) |
