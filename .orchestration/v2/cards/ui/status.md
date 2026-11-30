# Status: ui
State: running
Updated: 2026-11-30T18:24:09+00:00

## Works
- Slice 1 (checklist 1-5) merged to main by the lead (2698528). main merged into v2/ui (fast-forward).
- qa review of 513764d, fixed in 9edad04: (2) 390px header keeps its title (box menu shows its dot below
  640px, count kept in its accessible name; theme switcher moves into the drawer; title min 6rem);
  (4) About uses Vesper Code, no mid-flag wrap; (7) mock /api/health is the v2 shape (2.0.0b1, home,
  recipe, pid). (3) the "see-through" light drawer: not a defect, qa's shot was taken ~60ms into
  Vesper's 0.2s fade; settled it is opaque (opacity 1, bg #f8fcfb) over a 0.6 scrim. Measured both
  with and without reduced motion; the drawer e2e test now checks it. (1) host_load was 91bf66f.
  Shell e2e 12/12 after the fixes. (5) and (6) come with the Runs page.
- Step 6 data layer (in progress, uncommitted): v2 types (JobV2, typed JobEvent, PipelineStep, robot v2
  per CONTRACT 3), lib/api/v2.ts, lib/jobs.ts hooks (useJobs, usePipeline, useSkillPipeline,
  useJobFeed: log history + socket events keyed on "type" + polling fallback, useCommandPreview for
  POST /api/pipeline/preview, useRunStep, useCancelJob). Mock: one v2 job engine (lib/mock/jobs2.ts,
  deterministic from elapsed time, so poll/log/socket agree), process replays the real captured
  job_7e097eae (34 lines) at 1/8 time, TACIT_FAULT-like switch (localStorage tacit.mock.fault),
  cancel via cancelling, typed socket events, robot v2 routes with Wilson intervals and seeded
  history, pipeline + preview routes (renderer ported for the mock only). vitest 41/41.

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

## Next
- Finish step 6: FailureCard by action kind, 'cancelling', null command; drop applyFlags (DECISIONS 25);
  a PipelineStepPanel that binds a PipelineStep + its job feed to StepPanel. Commit with the mock e2e green.
- Then Box (step 7): device cards, models table, serve panels.
- Step 6 data layer on main's real shapes (jobs list/log/cancel, typed WS events keyed on "type",
  /api/pipeline, /api/skills/{id}/pipeline, box telemetry, robot v2), mock handlers replaying the real
  captured process job (job_7e097eae, 34 lines) and a TACIT_FAULT-shaped failure.
- FailureCard: use action kinds (retry -> Retry button, log -> View log, command -> block); add the
  job status "cancelling"; let StepPanel take a null command (step needs an input first).
- Then Box, Skills, Skill -> Pipeline, New skill, Runs, the cut, a11y pass.

## Blockers
None.

## For the lead
- Slice 1 is ready for review (handoff.md). Merge note: qa changes web/playwright.config.ts
  (TACIT_E2E_MOCK_PORT); mine changes only the smoke project's testIgnore line, so they should merge.
- Proposal (CONTRACT 2): give each step's run a flag map, e.g. `run.flags: {"steps": "--steps", "policy": null}`,
  so the panel's preview of edited params can put the right flag in the command (today it can only
  guess --kebab-case from the param name; the job's own command replaces the preview once it runs).

## Needs the user
None.
