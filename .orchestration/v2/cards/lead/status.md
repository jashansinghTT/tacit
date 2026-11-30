# Status: lead
State: running
Updated: 2026-11-30T17:15:00+00:00

## Works
- Five workers live in tmux `tacit-v2` (cli, app, robot, ui, qa); supervisor up.
- Merged app slice 1 (packaging and paths) at 77a1fb3 after re-running its gate: backend 65, sim 37+2
  skipped in its worktree and on main; web typecheck and lint clean. Root `.venv` refreshed with
  `backend[dev]` (typer, rich).
- Decisions 14-17: app/robot Python seams; release commits carry `web/dist` for git installs; `/api/box`
  `host_load`; test-only `TACIT_FAULT`. Cards told; robot, ui, qa asked to merge main.

## Next
- app slice 2 review when it is ready; robot M1; ui shell and primitives (then enable ui2).
- Take the chips from `cli` once the four groups answer; grant hardware windows.

## Blockers
None.

## For the lead

## Needs the user
None yet.
