# Card: ui — the same experience in the browser

Tickets: the UI side of DEVSTACK-675-686 (rows `*.UI` in ACCEPTANCE). Worktree `~/tacit-wt/v3-ui`, branch `v3/ui`.
Read first: `~/tacit/CLAUDE.md`, `.orchestration/v3/{PLAN,DECISIONS,CONTRACT,ACCEPTANCE}.md` (v3 D11 is the rule you
build on), `web/README.md`, and the v2 design brief `.orchestration/v2/research/design.md` (local, untracked).

## Scope

`web/` only: routes, sidebar, pages, components, the data layer, mock handlers, unit and browser tests. Ask the lead
for anything else (an API field you need goes to the owning card through the lead).

## What exists

React 19 + Vesper (TT Studio's tokens), Open WebUI-style shell (`web/src/components/layout/`: `AppShell`, `Sidebar`,
`Header`, `SettingsModal`), routes in `web/src/App.tsx` (`/` Skills, `/new`, `/skills/:id`, `/lessons`,
`/lessons/:skillId`, `/runs`, `/box`; titles in `web/src/lib/routes.ts`), CLI step-panel primitives
(`components/ui/CommandBlock.tsx`, `components/step/{StepPanel,PipelineStepPanel,LogViewer,FailureCard,JobLogModal,
Checklist}.tsx`), data layer `web/src/lib/api/` (TanStack Query; `client.ts` MOCK flag), `lib/box.ts`, `lib/jobs.ts`,
an in-app mock backend (`web/src/lib/mock/server.ts`, `mockFetch`; scenarios via `localStorage` `tt-robotics.mock.*`;
`VITE_TT_ROBOTICS_MOCK=1`), the command renderer's port `lib/mock/commands.ts` (core keeps it equal to
`backend/tt_robotics/commands.py`). Tests: vitest; Playwright `--project=smoke` on the mock (:5719); real stack via
`TT_ROBOTICS_E2E_BASE`; axe in light and dark.

## The experience (simple; propose the details in your first slice with screenshots)

- Sidebar: **Robotics** — Models, Train, Datasets; **Reference app** — Skills, New skill, Lessons, Runs; **Box**.
  `/` is Models (the product); the reference app keeps its pages (Skills moves to `/skills`; old links redirect).
- **Models**: the catalog (`tt robotics list`: policy or perception, hardware, cached, verified/community badge that is
  obvious at a glance), Serve (a dialog with the exact command; the community-bundle confirmation; then a live log and
  the ready state), **Running** (`status`: one row per model and per co-host member, chips, endpoint, ready / busy /
  starting / down, uptime, Stop and Logs with their commands), and the shipped **stacks** (serve / stop).
- **A running policy** (`/models/:name`): Overview (status, live logs), **Spec** (cameras, state, actions, horizon;
  "reduced" shown when an adapter is used), **Check** (run the demo check; paste or upload an observation and see the
  field that is wrong; copy the curl), **Bench** (rate, samples, load toggle; client/server/device p50/p95/max, the
  control rate, quiet and loaded side by side), **Sim** (closed-loop smoke test with its video, labelled a smoke test).
- **Train**: chips (free, or held by whom), tasks, options (chips; "take chips" with a plain warning of what stops and
  that it comes back), start; runs with live iteration, reward chart, elapsed; the checkpoint path; playback video.
- **Datasets**: validate a path against a policy's spec (mismatches by field), convert.
- Every action shows the exact `tt robotics …` command it runs (CommandBlock, copy works over plain HTTP), streams its
  job log (LogViewer), and ends failures in a FailureCard. What cannot run here says why (no GPU, no framework).

## Do, in this order

1. IA + Models page on mocks built from CONTRACT 2-3 (add `/api/robotics/*` to the mock backend), light and dark, axe
   clean; screenshots in your evidence; the lead reviews the IA before you build the rest.
2. Model detail (Spec, Check, Bench, Sim) on mocks; Train; Datasets.
3. Switch each page to the real API as its endpoints merge (`git merge main` when the lead says so); run the page
   against a real backend from your worktree on port 8740 (scratch `TT_ROBOTICS_HOME`) and, for hardware-backed data,
   against the app the lead or `core` runs (read-only actions only unless the lead gives you a window).

## Merge gate (per slice)

`npm run typecheck`, `lint`, unit tests, `build`, mock browser tests with axe in light and dark — all green; for
real-API slices a browser run against a real backend; the human pass (`<ticket>-ui-human.md`: what you clicked, in a
real browser, what you saw, screenshots light/dark in `.orchestration/v3/evidence/ui/`, a few, not runner scratch);
ECC `browser-qa` verdict (smoke, interaction, visual, accessibility) and `verification-loop` report. Then State:
review, message the lead.

## Rules

Commits: small, imperative subject, a body that says why, no AI attribution, never push. Only the files the change
needs; no restyling of pages you are not changing. `source ~/tacit/.orchestration/v3/env.sh` in every shell (Node 24).
Read `inbox.md` between steps; keep `status.md` true.

## Round 2 (2026-12-14): the preflight and a newcomer's first look (v3 D39, D40; ACCEPTANCE U6)

`git merge main` first. 1) The Serve dialog shows core's preflight before Start: the chip and port it will use, or the
holder and the exact command (and a Stop action) that frees it; Start stays disabled while the preflight refuses. 2) Models
with no free chip: one plain line naming what holds each chip, with Stop. 3) Where a newcomer lands (Models), the same three
"try this" commands as onboard's first screen (from the same data), only while nothing of theirs runs. Build on the mock
from CONTRACT 3 (core writes `GET /api/robotics/serve/preflight`), switch to the real API when core's slice is on main.
Gate as before (typecheck, lint, unit, build, mock browser + axe light/dark, a real-browser human pass, browser-qa).
