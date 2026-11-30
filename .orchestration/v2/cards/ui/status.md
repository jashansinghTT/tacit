# Status: ui
State: running
Updated: 2026-11-30T18:12:43+00:00

## Works
- Slice 1 = checklist 1-5 (baseline, dependencies, styles, shell, primitives), v2/ui at 5dd0752 with main
  (fcd3a14) merged in cleanly. See handoff.md.
- At 5dd0752: `npm run typecheck`, `npm run lint`, `npm run build` green; `npm test` (vitest) 34/34;
  mock Playwright smoke + screenshots 58/58 (evidence/ui/slice1/e2e.txt): shell tests (sidebar, skip
  link, recents, box menu, footer, theme persistence, sidebar collapse, drawer, redirects, 404),
  primitives tests (step states, checklist, failure card, param preview + lock, copy via Clipboard API,
  copy fallback on plain HTTP, select + toast when nothing copies, log follow/jump/filter) and axe
  (wcag2a/aa, 21, 22aa) clean on the gallery in light and dark. Screenshots: evidence/ui/slice1/*.png.
- Real build: 0 mockFetch, gallery stripped, no Google Fonts, no dist/mock.
- Baseline (before any change): 27 passed, 6 failed (flows.spec F2-F7, real-stack only);
  evidence/ui/before/ (15 shots), evidence/ui/baseline-smoke.txt.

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
- Lead 18:12: slice 1 merged (2698528). Now: merge main; fix qa review items 2 (390px title), 3 (light
  drawer see-through), 4 (--device-id wraps in About), 7 (mock /api/health v2 shape); then data layer
  (with POST /api/pipeline/preview, DECISIONS 25) and Box.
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
