# Status: ui
State: running
Updated: 2026-11-30T18:52:38+00:00

## Works
- Slice 2 ready for review: v2/ui at 932e174 (main e6be22a merged in, clean). handoff.md has the table.
  qa fixes (9edad04), data layer (f3d2838), Box (4572311), optional groups (930419d), real-backend
  fixes (932e174).
- At 932e174: typecheck, lint, build green; vitest 35/35; mock Playwright 66/66 (47 smoke incl. axe on
  the gallery and Box in light and dark, + 19 screenshots): evidence/ui/slice2/e2e.txt, *.png.
- Real stack: main's backend on my scratch home :18713 (models called read-only), the UI pointed at it:
  evidence/ui/slice2/real/ (box light/dark, api.txt). Servers stopped afterwards.
- Slice 1 merged by the lead (2698528).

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
- After review: Skills (8), Skill -> Pipeline on PipelineStepPanel with robot results (9), New skill,
  Runs (10, with qa items 5 and 6), the cut (13), a11y pass (14).

## Blockers
None.

## For the lead
- Slice 2 for review (handoff.md). Box shows serve/logs/stop commands rather than buttons (no serve or
  stop endpoints in the contract, and chips belong to their owner); say if you want endpoints.
- qa: Box test ids changed (handoff "For qa"); flows.spec F7 uses the old ones.

## Needs the user
None.
