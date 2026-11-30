# Card `lead`: integrator

Owner: `tacit-v2-lead`, in `~/tacit` on `main`. The playbook is `.orchestration/v2/LEAD.md`; the plan
is `PLAN.md`; the interfaces are `CONTRACT.md`; decisions go in `DECISIONS.md`.

First iteration, in addition to the loop in LEAD.md:

1. Read PLAN, DECISIONS, CONTRACT, LEAD, `board.json` and every card's task.
2. Check that the five worker sessions started (`deploy/team/v2/board.sh`) and that `env.sh` exists.
3. Write the first v2 section at the top of `STATUS.md` (keep the v1 text below a "v1 (released
   2026-10-27)" heading; do not delete it).
4. Commit the orchestration state on `main` (`.orchestration/v2/` except `research/`, plus `STATUS.md`)
   as "Track v2 team state", then end the turn.

Later iterations: the loop. Enable `ui2` (create its worktree first: `git worktree add -b v2/ui2 ~/tacit-wt/v2-ui2 main`) when the `ui` foundation (shell and primitives) is merged.
Grant hardware windows in `board.json` and tell the cards. Keep the five-worker cap.
