# Status: ui
State: running
Updated: 2026-11-30T19:07:59+00:00

## Works
- Slice 2 merged by the lead (93ffeeb). Since then on v2/ui (main b32a739 merged, fast-forward):
  - 94c9248 command blocks always show the whole command: wrap between words (a flag never splits at
    its hyphen; only a word wider than the block breaks), copy button in its own column; e2e checks
    no overflow, no overlap, whole words and one-command selection at 1440 and 390 px.
  - 2781735 robot mock/types match robot v2 as it landed (episode lengths, per-seed summary, paired 2x2,
    failure categories; test_id only; GR00T/replay targets, test_ood and deploy answer 501).
  - 98c0b89 Skills page (checklist 8): table with search, status chips, pipeline dots, robot result,
    rename and delete; a11y.spec (axe on rebuilt routes, light and dark).
- Tests at 98c0b89: typecheck, lint green; vitest 35/35; e2e skills+smoke 17/17, a11y 6/6,
  primitives+box 19/19 (full run comes with the slice).

## Decisions (mine)
- v1 pages render as scoped dark islands (.tacit-legacy) until each is rebuilt: Vesper themes only from
  <html>, and the brief forbids mixing systems on one page.
- Vite pre-scans all sources (optimizeDeps.entries): lazy Vesper entries caused mid-test reloads.
- three/Html.tsx replaces drei's Html: drei unmounts a nested root synchronously, which React 19 logs.
- vitest + jsdom for unit tests (copyText, formatArgv, durations, log follow). @axe-core/playwright added.
- Mock-only /_primitives gallery: tests and design review of every step state before pages use them.
- Log viewer past 2,000 rows shows the newest 2,000 with a note instead of windowing (rows wrap).
- No ControlledModal/Sheet: Vesper 0.5.3 Modal/Sheet are already controlled.
- flows.spec.ts no longer runs in the mock smoke project (it is the real-stack SPEC suite).
- Box shows each group's tt serve / tt model logs / tt model stop commands, not buttons: no serve or stop
  endpoints in the contract, and chips belong to their owner.
- Board state (ready/booting/blocked/absent, optional) comes from /api/pipeline serve steps, combined with
  /api/box in the header, footer, sidebar and Box.
- One mock job engine for v1 and v2 kinds, deterministic from elapsed time; switches tacit.mock.fault,
  tacit.mock.gr00t, tacit.mock.down (none in the real build).
- Legacy useJob ignores typed socket events (one-line guard in lib/api, not in the old views).

## Next
- Skill page: Pipeline tab on PipelineStepPanel with the robot results (task splits, dataset, train
  curves per seed with sim-val points, eval table with Wilson bars and paired differences, export
  files); Lesson and Audit tabs keep the v1 views (ui2 rebuilds them); ?tab= redirects.
- Then New skill, Runs (+ qa 5 and 6).

## Blockers
None.

## For the lead
- Proposal: give the skill pipeline a rendered run-all command (e.g. `run_all_command` on its `skill`
  step: `tt tacit run <skill>`), so "Run remaining steps" can show the command the CLI runs. Until then
  the UI runs the remaining steps in order itself and shows no command for that button.

## Needs the user
None.
