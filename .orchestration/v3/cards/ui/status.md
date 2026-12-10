# Status: ui

State: running
Updated: 2026-12-10 18:32 UTC

## Works

- Step 1 on `v3/ui` at `f368944` (6 commits, `web/` only): Models at `/` (Running from `status`, the
  catalog in core's built `{models, catalog}` shape with a Verified/Unverified tag, its source command and age,
  stale rows with Try again, 502 with its next step; the shipped stacks), Serve / Stop / Logs dialogs with the
  exact command, live job, ready state or failure card; sidebar Robotics / Reference app / Runs, Box; Skills at
  `/skills`; mock backend for `/api/robotics/{models,status,stacks,serve,stop,logs}` (this box as found).
- Gate on `f368944` (18:10-18:16 UTC): typecheck, lint, build clean; vitest 72/72 (baseline 57); smoke 131/131
  (baseline 119) incl. axe light/dark on the page, its dialogs and the catalog's failure states. Evidence:
  `evidence/ui/{ia,step1-verification,step1-mock-walkthrough}.md` and 12 screenshots.

## Next

IA approved (v3 D21, lead 18:09). Finishing step 1 for merge now that core's slice 1 is on main: merge main
(core's renderer: `tt robotics demo …`) and fix the strings and specs core listed; the mock's verified flags as
tt's catalog has them (every changh95 bundle verified, source HuggingFace, RLDX-1-PT and RLDX-1-PT-IMG added, one
invented unverified row); Running table fits at 1280-1440; sections without an endpoint on main show one plain
line naming their command on a 404; the Models list against a real backend (:8740, scratch home) and the human
pass (`675-ui-human.md`). Then review, then step 2 on mocks (policy's built shapes, lead 18:14).

## Blockers

None. Waiting on the lead's IA review (handoff.md).

## For the lead

- Review the IA: `evidence/ui/ia.md`. One change from the card: Runs sits with Box below both groups.
- For core (CONTRACT 3): please add **GET `/api/robotics/stacks`**; the fields, error codes, job kinds and
  `command` fields the page reads are in `ia.md` (last section). The catalog already follows core's shape.

## Needs the user

Nothing.
