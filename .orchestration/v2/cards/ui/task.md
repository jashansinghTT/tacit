# Card `ui`: a simple Tacit on Vesper, with CLI step panels

Owner: `tacit-v2-ui`. Worktree `~/tacit-wt/v2-ui`, branch `v2/ui`. Lead: `LEAD.md`.

## Read first

- `~/tacit/.orchestration/v2/{PLAN,DECISIONS,CONTRACT}.md` (CONTRACT 1-3 are the data you render).
- `research/design.md`: **your design brief, all of it.** Section 12 is your checklist.
- `research/robot.md` section e (what each robot step shows) and `research/ttcli.md` 3.1-3.4 (how tt
  prints things: the step panel mirrors it).
- `research/tacit-map.md` section 4 (today's web app) and 9 (Node 24, Playwright setup).
- ECC reference skills: `design-system`, `frontend-design-direction`, `make-interfaces-feel-better`,
  `frontend-a11y`, `react-testing`, `e2e-testing`, `vite-patterns`, `frontend-patterns`.

## Goal

The web app feels like a sibling of TT Studio (Vesper tokens, components, fonts, light/dark/system)
and works like Open WebUI (sidebar with New skill and recent skills, one centred column, one header
control, settings in a modal). It is simple and practical: 7 routes, no demo layer. Every pipeline
step is a CLI step panel showing the exact `tt …` command from the backend, with copy, run, cancel,
checklist, live log and failure card.

## Order of work (design.md section 12)

1. Baseline screenshots and the mock suite on your branch.
2. Dependencies: React 19.3, r3f 9, drei 10, `@tenstorrent/vesper@0.5.3` exact, the two fontsource
   packages; remove recharts, Geist, Geist Mono, Instrument Serif. Typecheck and build green; the twin
   and sim viewer still render in the mock e2e. (Plan B in design.md 2.2 only if React 19 blocks.)
3. Styles and tokens (2.3, 3.4), theme script, fonts, Toasts.
4. Shell (6): AppShell, Sidebar, Header, Footer, route titles, error boundaries, skip link, drawer
   below 1024px.
5. Primitives (7, 10): `CommandBlock` + `copyText()` with the insecure-context fallback, `StepPanel`
   (header, params, Checklist, LogTail, LogViewer, FailureCard), EmptyPill, MatrixLoader, ChipTag,
   PipelineDots, CopyField, ControlledModal/Sheet. Unit-test `copyText`, the log follow logic.
6. Data: types, hooks and mock handlers for CONTRACT 2, 2b and 3 (pipeline steps, run/cancel, job
   logs over the socket, jobs list, box telemetry, robot v2). Mock streams replay a captured job log.
7. Box (serve panels per model group, devices, models table).
8. Skills (`/`, the table with search and status chips).
9. Skill → Pipeline with every step (process, task, dataset, train, eval, export, deploy) as a step
   panel, with the results robot.md e describes (loss and validation curves with seed bands,
   simulated-validation points with whiskers, eval table with Wilson bars and paired differences,
   failure taxonomy, trial grid, export artefacts with checksums). Then New skill (upload, sample,
   webcam capture with the coach; consent checkbox; command preview).
10. Runs and its log modal.
11. (Lessons, Lesson player, Skill → Lesson and Audit, Settings are the `ui2` card's. Leave their old
    pages working until `ui2` replaces them.)
12. Remove the cut layer (design.md 8.2 and 12.13) and add the redirects (8.3).
13. Accessibility pass (11): axe in the Playwright smoke project, light and dark; keyboard walk.
14. Tests: update specs and test ids; add tests for redirects, theme persistence, sidebar collapse,
    copy fallback, step states, failure card, log follow, Runs log modal, and "command shown == the
    backend's command".
15. Checks (12.16) and docs (12.17): screenshots light and dark, `web/README.md`, third-party notices.

When the `app` and `robot` slices land on `main`, merge `main` into your branch and switch from mock
to the real API on a backend you run on port 18713 (real models are on 127.0.0.1:210xx once the
stack is up; call them read-only).

## Scope

`web/` only (plus `docs/media/screenshots/`, `web/README.md`, a third-party notices file). Backend
needs go to the lead (design.md 10.12 is already in CONTRACT). Keep the mock mode working; the real
build must strip it.

## Merge gate (slices are welcome: shell + primitives first, then pages)

- `npm run typecheck`, `npm run lint`, `npm run build` green; mock Playwright suite green; axe clean
  in light and dark on every route; no console errors.
- Screenshots of every route in light and dark in
  `~/tacit/.orchestration/v2/evidence/ui/` and a short self-review against design.md (what matches,
  what deviates and why).

## Notes

- Playwright's mock dev server uses port 5719 for you; the `qa` card uses 5729.
- The UI never builds command strings (design.md 10.2): it shows `command` from the API.
- Keep `three` lazy (only routes and actions that need 3D).
