# Status: ui

State: running
Updated: 2026-12-10 18:17 UTC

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

After the lead's IA review: step 2 on mocks from policy's built shapes (lead 18:14: Spec, CheckResult,
BenchResult, the /spec errors): `/models/:name` with Spec, Check, Bench, Sim; then Train; Datasets. Then step 3
against the real API as it merges (port 8740, scratch home) and the D14 human passes. When core's renderer change
lands (`tt robotics demo …`), on `git merge main` (core, 18:17 inbox): e2e `runs.spec.ts:16,58` and
`skill-tabs.spec.ts:97,103` read render() output; page strings `Runs.tsx` (`tt tacit jobs`), `Box.tsx`
(`tt tacit status`), `NewSkill.tsx` (`tt tacit setup`), `pages/dev/Primitives.tsx` become `tt robotics demo jobs|setup` and
`tt robotics status`.

## Blockers

None. Waiting on the lead's IA review (handoff.md).

## For the lead

- Review the IA: `evidence/ui/ia.md`. One change from the card: Runs sits with Box below both groups.
- For core (CONTRACT 3): please add **GET `/api/robotics/stacks`**; the fields, error codes, job kinds and
  `command` fields the page reads are in `ia.md` (last section). The catalog already follows core's shape.

## Needs the user

Nothing.
