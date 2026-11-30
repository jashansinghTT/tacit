# Handoff: ui, slice 1 (checklist 1-5: baseline, dependencies, styles, shell, primitives)

Branch `v2/ui` at **5dd0752** in `~/tacit-wt/v2-ui`. Web only (`web/`). main (fcd3a14) is merged in at
59375e2 with no conflicts; main has no `web/` changes, so `git merge --no-ff v2/ui` is clean.

## What is in it

| Commit | What |
|---|---|
| 448de18 | React 19.3.1, r3f 9.8, drei 10.7, `@tenstorrent/vesper@0.5.3` exact, Inter Tight + IBM Plex Mono self-hosted; recharts, Geist, Instrument Serif out (Earnings page cut, `/earnings` redirects home). `three/Html.tsx` replaces drei's `Html` (drei logs a React 19 error on unmount). |
| 3978427 | Vesper Tailwind entry + `styles/tacit-tokens.css` (brief 3.4: focus halo fix, color-scheme, sizes, data colours), theme script before first paint, Vesper `<Toasts/>` (v1 `toast.*` calls forward to it), no page transitions. v1 tokens scoped to `.tacit-legacy` in `styles/legacy.css`. Vite pre-scans sources (no mid-test reloads). |
| 513764d | The shell (brief 6): Sidebar (New skill, Skills, Lessons, Runs, Box, recent skills, Settings, collapse remembered, rail 1024-1279, drawer below 1024), Header (title / `Skills › name`, Mock tag, box menu, theme switcher), Footer (version → About, hardware badge, MODELS/CPU/RAM/TEMP), page error boundary per route, skip link, Ctrl/Cmd+Shift+O and +S. The 7 routes and the 8.3 redirects. Box telemetry types (CONTRACT 2b) in types, normaliser and mock. |
| e1fadb3 | Primitives (brief 7, 10): `CommandBlock` + `copyText()` (Clipboard API, textarea fallback for plain-HTTP LAN, select + toast), `formatArgv`/`applyFlags` (match Python `shlex.quote`/`join`), `StepPanel` (states, actions, params locked while running, Checklist, progress only with a total, LogToolbar + LogTail, LogViewer with follow/jump, FailureCard, JobLogModal with level chips), EmptyPill/EmptyState, MatrixLoader, ChipTag, PipelineDots, CopyField, `formatDuration`. vitest for unit tests. Mock-only gallery at `/_primitives` (stripped from the real build). |
| 91bf66f | `host_load` per DECISIONS 16 (`host` stays the hostname). |
| 5dd0752 | Screenshots include the gallery. |

## How to check it

```
source ~/tacit/.orchestration/v2/env.sh; cd ~/tacit-wt/v2-ui/web
npm run typecheck && npm run lint && npm test && npm run build
grep -l mockFetch dist/assets/*.js | wc -l      # 0
grep -l page-primitives dist/assets/*.js | wc -l  # 0 (gallery is mock-only)
grep -rl fonts.googleapis dist | wc -l          # 0 (fonts self-hosted)
npx playwright test --project=smoke             # mock e2e, includes axe on the gallery light+dark
```

Results at 5dd0752 (after merging main): typecheck, lint, build green; unit 34/34; mock Playwright
58/58 (39 smoke incl. 11 primitives tests with axe light+dark, plus 19 screenshots): log
`evidence/ui/slice1/e2e.txt`; screenshots of every route and the gallery in light and dark in
`evidence/ui/slice1/*.png` (v1 pages show as dark islands, see deviations). Before: `evidence/ui/before/`.
Real build: 0 mockFetch, 0 gallery, 0 fonts.googleapis, no dist/mock.

## Self-review against design.md

Matches: Vesper tokens and components throughout the new code (no lucide/framer in it); TT Studio
shell sizes and classes; Open WebUI's one primary action, recents as history, one header control,
Settings as a modal; StatusIndicator vocabulary of 7.6; state borders of 7.4; step panel anatomy and
state table of 10.3-10.4; command block rules of 10.5; checklist glyphs and durations of 10.7; log
viewer rules of 10.8 (follow within 32px, jump button, ResizeObserver, `role=log aria-live=off`,
focusable, 5,000 lines kept); failure card of 10.9 (alert only when live); focus ring remap; axe
clean on the gallery in both themes; skip link, landmarks, `aria-current`, labelled icon buttons.

Deviations, and why:
- **v1 pages are dark islands.** Vesper themes only from `<html>`, so a v1 page cannot follow the
  theme locally; the brief says never to mix the systems on one page. Each island goes when its
  page is rebuilt (Box, Skills, Skill, New skill, Runs are mine next; Lessons/Lesson are ui2's).
- **Log virtualisation** past 2,000 rows shows the newest 2,000 with a note, instead of windowing:
  rows wrap, so fixed-height windowing would misplace them. The modal offers Download log.
- **No ControlledModal/Sheet wrappers**: Vesper 0.5.3's Modal and Sheet are already controlled
  (`open`/`onOpenChange`); TT Studio's wrapper exists for 0.5.1's imperative API.
- **Old primitives** (Panel, Segmented, Stat, …) stay until the v1 pages that use them are rebuilt.
- **Recent-skill "…" menu** (Rename, Delete) comes with the Skills page, which builds those dialogs.
- **Settings** has General and About only; ui2 owns the rest (Box, Data).
- **Footer** reads `Tacit <version>` from `/api/health`; the tt version is not in any API yet.
- `flows.spec.ts` (the real-stack SPEC suite) no longer runs in the mock smoke project.

## Not in this slice (next)

Data layer for CONTRACT 2/2b/3 on the real shapes in main (jobs, logs over WS, pipeline, box,
robot v2), then Box, Skills, Skill → Pipeline, New skill, Runs, the cut, accessibility pass.
