# Status: ui
State: running
Updated: 2026-11-30T17:31:50+00:00

## Works
- Checklist 1 (baseline) on v2/ui: typecheck, lint green; mock smoke 27 passed, 6 failed (all six are
  flows.spec.ts F2-F7, the real-stack suite that also sits in the smoke project). Before screenshots:
  evidence/ui/before/ (15), log: evidence/ui/baseline-smoke.txt.
- Checklist 2 (deps), commit 448de18: React 19.3.1, r3f 9.8.2, drei 10.7.9, Vesper 0.5.3 exact, Inter
  Tight + IBM Plex Mono (fontsource); recharts, Geist, Instrument Serif removed (Earnings page cut,
  /earnings redirects home). drei's Html logs a React 19 error on unmount, so three/Html.tsx replaces it.
  Typecheck, lint, build green; mock smoke 27/27 (excluding the real-stack F2-F7); twin and sim render.
- Checklist 3 (styles), commit 3978427: Vesper Tailwind entry + tacit-tokens.css (brief 3.4), theme
  script before first paint, Vesper Toasts (v1 toast calls forward to them), no page transitions.

## Decisions (mine)
- v1 pages render as a scoped dark island (.tacit-legacy, styles/legacy.css) until each is rebuilt:
  Vesper themes only from <html>, so a v1 page cannot be re-themed locally, and the brief says never to
  mix the systems on one page. legacy.css goes with the last v1 page (ui2's Lessons/Lesson).
- Vite pre-scans all sources (optimizeDeps.entries): lazy Vesper entry points caused mid-test reloads.

## Next
- Checklist 4: shell (AppShell, Sidebar, Header with box menu, Footer, route titles, error boundary,
  skip link, drawer), the 7 routes + redirects, shell e2e. Then 5: primitives.

## Blockers
None.

## For the lead
- CONTRACT 2b puts {cpu_pct, ram_pct, ram_gb} in /api/box `host`, which today is the host name string.
  The UI accepts both (normalizeBox splits a `name` out of the object). Suggest the app keeps a
  `name` key in that object so the Box page can still show the host.

## Needs the user
