# Status: ui

State: running
Updated: 2026-12-10 18:08 UTC

## Works

- Step 1 on `v3/ui` at `1f267da` (5 commits, `web/` only): Models at `/` (Running from `status`, the
  catalog from `list` with a Verified/Unverified tag, the shipped stacks), Serve / Stop / Logs dialogs with the
  exact command, live job, ready state or failure card; sidebar Robotics / Reference app / Runs, Box; Skills at
  `/skills`; mock backend for `/api/robotics/{models,status,stacks,serve,stop,logs}` (this box as found).
- Gate on `1f267da`: typecheck, lint, build clean; vitest 70/70 (baseline 57); smoke 129/129 (baseline 119) incl.
  axe light/dark on the page and its dialogs. Evidence: `evidence/ui/{ia,step1-verification,
  step1-mock-walkthrough}.md` and 10 screenshots.

## Next

Now (before the review): align the catalog with core's built shape (`catalog` object, stale rows, 502
`catalog_unavailable`), per the lead's 18:02 message; then back to review.


After the lead's IA review: step 2 on mocks (`/models/:name` with Spec, Check, Bench, Sim; Train; Datasets), then
step 3 against the real API as it merges (port 8740, scratch home) and the D14 human passes.

## Blockers

None. Waiting on the lead's IA review (handoff.md).

## For the lead

- Review the IA: `evidence/ui/ia.md`. One change from the card: Runs sits with Box below both groups.
- For core (CONTRACT 3): please add **GET `/api/robotics/stacks`**; the fields, error codes, job kinds and
  `command` fields the page reads are in `ia.md` (last section).
- Renderer note for core: `web/src/lib/mock/commands.ts` `render()` still writes `tt tacit …` (seen in the
  mock's "Read the log" action); it follows when core moves `commands.py` to `tt robotics …`.

## Needs the user

Nothing.
