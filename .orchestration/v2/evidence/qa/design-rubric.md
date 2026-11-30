# Design review rubric (v2 UI)

Source: `research/design.md` (the brief; § numbers below), DECISIONS 9 and 10, CONTRACT 2. Each item is
checked in light **and** dark at 1440 and 1024 wide (390 for the drawer). "Auto" names the Playwright check
in `web/e2e/v2/` (`npx playwright test -c e2e/v2/qa.config.ts`) that measures it; "Look" items are judged on
the screenshots in `evidence/qa/pw/<run>/shots/`. Status per review: ✓ pass · ✗ fail (finding filed) ·
~ partial · – not built yet. A finding goes to `ui` through the lead with the screenshot and the § it breaks.

Sign-off: every item ✓, or the deviation accepted by the lead in DECISIONS.

## T. Tokens and theme (§0.1, §2.3, §3)

| Id | Check | How | Status |
|---|---|---|---|
| T1 | `@tenstorrent/vesper` pinned **exactly** `0.5.3`; React `~19.3.1`; recharts, Geist, Geist Mono, Instrument Serif removed | `web/package.json` | ✓ ui@448de18 |
| T2 | Canvas `#f8fcfb` light / `#050f0e` dark with the 24px dot grid; `color-scheme` follows the theme | Auto `R-TOK-1` | ✓ 513764d |
| T3 | Colours come from Vesper utilities (`bg-vesper-*`, `text-vesper-*`), not raw hex or the old `ink`/`ion` tokens; never two systems on one page | grep `web/src` for `#[0-9a-f]{6}`, `ink-`, `ion` outside `tacit-tokens.css` and media/3D code | |
| T4 | `tacit-tokens.css` pasted as §3.4: focus remap to `border-accent-base`, layout vars, data colours, `prefers-contrast: more` border override | read the file | |
| T5 | Theme script in `index.html` before first paint (`tacit-theme` key), `theme-color` metas; System/Light/Dark switcher persists | Auto `R-THM-1`; read `index.html` | ✓ 513764d |
| T6 | Flat: no shadows on cards (only menus, toasts, modals, code insets); no `.panel` gradients, glow, glass, gradient text | Look; grep `shadow-panel\|shadow-glow\|backdrop-blur\|bg-gradient` | |

## S. Shell (§6)

| Id | Check | How | Status |
|---|---|---|---|
| S1 | Root `fixed inset-0 flex` + sidebar + column (header, `main#main` scrolls, footer); a page error boundary per route | Look; read `AppShell` | |
| S2 | Sidebar 240px ≥1280, 76px rail 1024–1279, drawer (left Sheet behind a menu button) <1024; state persisted in `localStorage['tacit.sidebar']` | Auto `R-SHL-1`, `sidebar collapses…` | ✓ 513764d |
| S3 | Sidebar order: brand row (teal Tenstorrent mark + "Tacit") → New skill (subtle, full width) → Skills, Lessons, Runs, Box → recents (Today / Previous 7 days / Older, max 20 + "All skills") → Settings → collapse button | Look; Auto `sidebar: New skill on top…` | ✓ 513764d |
| S4 | Nav items `NavLink` with `aria-current="page"`; active `tint-neutral-300`; collapsed: labels hidden, `aria-label` + tooltip, recents removed from the DOM | Auto | ✓ 513764d |
| S5 | Status dots on Runs (running pulse / failed red) and Box (model down), `role="img"` with a label | Look on mock with a failed/running job | ✓ Runs + Box dots (97cb67f) |
| S6 | Header 64px: `h1` page title (`heading-sm`), "Skills › name" on detail pages; right: Mock tag (mock only), box menu ("9/9 models" + StatusIndicator; menu lists groups + "Open Box"), ThemeSwitcher; **no reset button** | Auto `R-SHL-1`, `R-SHL-2`, keyboard menu test | ✓ 513764d |
| S7 | Footer 48px: "Tacit v2 · tt 1.x" (opens About), `HARDWARE:` + `P300C×2` badge (success/warning/danger), right group `MODELS 9/9 CPU % RAM % TEMP °C` mono, hidden <1024 | Look | ✓ host_load fixed (930419d) |
| S8 | No horizontal page scroll at 1440 / 1024 / 390 on any route; wide tables scroll in their own box | Auto (every route) | ✓ 930419d (390 title fixed) |

## I. Information architecture (§8, DECISIONS 9)

| Id | Check | How | Status |
|---|---|---|---|
| I1 | Exactly the 7 routes: `/`, `/new`, `/skills/:id` (Pipeline · Lesson · Audit via `?tab=`), `/lessons` (Lessons · Progress), `/lessons/:id`, `/runs`, `/box`; Settings is a modal (General · Box · Data · About) | Auto `route …`, `Settings is a modal…` | ✓ 7 of 7 routes and all four Settings tabs on release 3bdf2bc |
| I2 | Cut layer gone: landing, personas/persona switcher, tour/"Show me", Exchange/Library/Earnings/Sell, Reflex glove, intro music, real-vs-AI showcase, 3D chip map, page transitions, `public/bg/*.mp4` | ✓ 3bdf2bc: no cut pages or links; `dist/` no longer ships `bg/*.mp4` |
| I3 | Redirects of §8.3 (studio, skills, learn, team, robot, exchange/**, library, earnings, home, old `?tab=` values) | Auto `redirect …` | ✓ 513764d |
| I4 | Consent is a checkbox on New skill and editable on the skill; Export waits with "The expert has not consented to export" + "Edit consent" | Auto `New skill: …`; Look | |
| I5 | NotFound: EmptyPill "Page not found" + "Go to Skills" | Auto | ✓ 513764d |
| I6 | Open WebUI simplicity: one primary action per view, one centred column (≤60rem for pipeline/forms, 80rem for player/tables), secondary actions in "…" menus, no hero/eyebrow headers | Auto `R-LAY-1`; Look | |

## Y. Typography (§4)

| Id | Check | How | Status |
|---|---|---|---|
| Y1 | Inter Tight + IBM Plex Mono, self-hosted (fontsource); no Google Fonts request; no Geist/Instrument Serif | Auto `R-TYP-1`, guard (no foreign requests); `grep -r fonts.googleapis dist/` empty | ✓ 513764d |
| Y2 | Titles only in the header (`main` has no `h1`); modal titles `heading-md`; step titles `heading-xs` `<h3>` | Auto (every route) | |
| Y3 | Buttons, text buttons, status labels uppercase **by CSS**, mono; sentence case in the DOM | Auto `R-TYP-2` | ✓ 513764d |
| Y4 | Numbers mono `tabular-nums` with a unit (`68.3 ms`, `20/20`, `312 MB`); missing values `---` | Look on Box, Runs, step results | |
| Y5 | SOP markdown: h1 `heading-sm`, h2 `heading-xs`, body `copy-sm`, max 70ch | ~ 3bdf2bc: SOP renders as headings one size down (keeps the outline under "Work instruction"); runs the 60rem column, not 70ch |

## P. Spacing, radii, borders, motion, icons (§5)

| Id | Check | How | Status |
|---|---|---|---|
| P1 | Vesper 4px scale only (`p-vesper-*`, `gap-vesper-*`); cards 16px inside, lists 12px, sections 24px, page gutter 24px (40px on tables/Box), page top/bottom 40px | Look; grep for Tailwind numeric spacing (`\bp-[0-9]`, `gap-[0-9]`) in new code | |
| P2 | Radii: 8px buttons md/lg, cards, code blocks; 4px snippets/command blocks/tags/sm buttons; 12px modal/menu; 16px tables/badges | Look | |
| P3 | 1px borders; 2px only for the log-row stripe and the active tab underline; state border map of §7.4 (running warning, queued accent, done tertiary/secondary, failed error) | Look on a pipeline with mixed states (mock) | |
| P4 | Motion functional only; reduced motion stops pulse/spin/MatrixLoader (static `◉`) | Auto `R-MOT-1` | ✓ 513764d |
| P5 | Vesper icons (CircleAdd, AIVideoGen, OrgUniversity, ClockCounterClockwise, QuietBox, Gear, Sidebar…); lucide only for Play/Pause/Camera/Video/Hand/Robot | grep `lucide-react` imports | |

## V. Status vocabulary (§7.6)

| Id | Check | How | Status |
|---|---|---|---|
| V1 | One vocabulary everywhere: Waiting, Not run, Queued, Running, Done/Serving, Failed/Down, Cancelled/Stopped, + "Out of date" tag; StatusIndicator dot **always** with its text (mono uppercase label) | Auto `step states read in words…`; Look on Runs/Box | |
| V2 | Tags for metadata (`chip 0` lowercase mono, 0-based), Badges for counts, Chips for filters with `aria-pressed` | Look; Auto Box `chip N` | ✓ chip tags, count badges, filter chips |
| V3 | Progress bar only with a real total, counter in `label-xs-mono` (`120/200 episodes`); MatrixLoader otherwise; durations `420ms`/`5.0s`/`3m 34s`, only past 0.8s | Look on a running job (real stack) | ✓ counter + bar with value (gallery) |
| V4 | Empty states: EmptyPill + one sentence + one action + the command that does the same | Auto `Skills: … empty state` | ✓ (97cb67f) |
| V5 | Toasts only for results not visible where the user is; never step progress; errors without timeout | Look | |

## K. CLI step panel (§10, DECISIONS 10, CONTRACT 2)

| Id | Check | How | Status |
|---|---|---|---|
| K1 | Every pipeline step is a `<section aria-labelledby id="step-<key>">` with index (`02`, mono tertiary), `<h3>` title that toggles (`aria-expanded`), status + detail, primary action, "…" menu | Auto `every step panel…`, keyboard walk | ✓ gallery @main 2698528 |
| K2 | The command shown is the backend's `command` **verbatim** (the UI never builds it); param edits preview through one `formatArgv()`; after Run the job's command replaces the preview | Auto (real: panel text == API `command`; Run: `job.cli` == shown) | ✓ 97cb67f (panel command == backend's; preview via backend, DECISIONS 25) |
| K3 | CommandBlock: `$` prompt not copied, one line, horizontal scroll, `code[aria-label=Command]` focusable, "Copy command" icon button, "Command copied" status; copy works on localhost, over plain HTTP (textarea fallback) and fails loudly (select + danger toast) | Auto `copy works …` ×3 | ✓ copy secure + plain HTTP (gallery) |
| K4 | States table §10.4: waiting (disabled Run + "Needs: 03 …"), ready (primary if next), queued/running (Cancel text button, checklist, progress, log tail 6 lines), done (collapsed one-line result, Re-run), failed (failure card, Retry contrast), cancelled ("Cancelled at … Nothing was saved."), stale (Out of date) | Auto partial; Look on mock fixtures | ✓ all 8 states (gallery) |
| K5 | Checklist rows tt-cli style: `✓ ◉ ○ ✗` glyphs with colour **and** sr-only state text; skipped rows say why; durations right-aligned mono | Look; a11y tree | ✓ glyphs aria-hidden + sr-only state |
| K6 | Live log: toolbar (LOG · n lines · k errors · ● LIVE · Copy log · Full log ↗), rows `[HH:MM:SS] LEVEL text` with line numbers, error/warn stripes, follow within 32px + "Scroll to the latest output" button, `role="log" aria-live="off"`, focusable | Auto `Run streams the live log…`; Look | ✓ toolbar, role=log aria-live=off, rows, error stripe (gallery) |
| K7 | Failure card: cause (classified, bold error), one line of evidence with its log line, consequence, ≤2 buttons (Retry, View log) + the command to try; `role="alert"` only for live failures | Auto `a failed step shows the failure card…` | ✓ cause/evidence (log line)/consequence, no alert on load (gallery); live alert: fault instance pending |
| K8 | Results per step (§10.10) carry honest numbers: eval shows k/n **and** the Wilson interval (DECISIONS 7), robot-ready = test-id lower bound ≥80%, GR00T baseline row with its n; every model row names its chip or CPU | Look on real stack after the API suite's pipeline run | ✓ 97cb67f (k/n + Wilson, robot-ready on lower bound, paired, McNemar) |
| K9 | Box serve panels: one per group with `tt serve … --device-id N --port P`; Serve (primary) when down; Stop (danger, confirm) only for containers Tacit started, else "Started outside Tacit"; Logs → `tt model logs <name> --follow` | Auto `Box: four chips…`; Look | |

## A. Accessibility (§11)

| Id | Check | How | Status |
|---|---|---|---|
| A1 | axe (WCAG 2.2 A/AA) clean on every route and Settings, light and dark | Auto (every route) | |
| A2 | Focus indicator ≥3:1 on the page (the §3.4 remap; Vesper's own halo is 1.3–1.7:1) | Auto `R-A11Y-1`, keyboard walk | ✓ 513764d |
| A3 | Landmarks: skip link first → `main#main`; `nav[aria-label=Main]`, `header` with the `h1`, `main`, `footer` | Auto | ✓ 513764d |
| A4 | Keyboard: every action reachable; Escape closes modals/sheets/menus and focus returns; arrow keys in menus | Auto keyboard tests | ~ menus ✓; pipeline walk waits on panels |
| A5 | Colour never the only signal (status text, log level words, pipeline dots and trial cells labelled) | Auto partial; Look | |
| A6 | Live regions: one polite `role=status` per step panel; `role=alert` only for new failures; logs `aria-live=off` | Look (a11y tree) | |
| A7 | Targets ≥24×24 (Vesper `xs`), page actions `sm` 32px | axe `target-size` (WCAG 2.2) | |
| A8 | Inputs keep visible labels (never placeholder-only); errors wired with `aria-describedby` | Auto New skill (`getByLabel`); axe | |

## L. Licensing and hygiene (§13, §12.16)

| Id | Check | How | Status |
|---|---|---|---|
| L1 | Third-party notices list Vesper (MIT), Base UI (MIT), `@pierre/highlights` (Apache-2.0), shiki (MIT), Inter Tight and IBM Plex Mono (OFL-1.1, texts shipped), lucide (ISC) | ~ 3bdf2bc: `web/THIRD_PARTY_NOTICES.md` complete, but not shipped in `dist/` or linked from About |
| L2 | Any copied TT Studio file keeps its SPDX/copyright header and is marked modified; Apache-2.0 text in notices | grep `SPDX` in `web/src` | |
| L3 | No Open WebUI code, icons or wording | Look | |
| L4 | About names model licences (HaMeR/MANO, VGGT non-commercial; S2 Pro research licence), sample credits, and "chip N is `tt device status` #N" | ~ 3bdf2bc: licences and chip numbering ✓; sample credits only "where it plays"; no notices link |
| L5 | Built app: no `fonts.googleapis` in `dist/`, `mockFetch` count 0 in `dist/assets/*.js`, `three` loaded only on 3D routes/actions | ✓ 3bdf2bc: no `fonts.googleapis`, `mockFetch` 0 in `dist/` |
| L6 | No console errors on any route (light, dark) | Auto guard on every test | ✓ shell |

## Reviews

| Date | Branch@commit | Light | Dark | Findings filed | Result |
|---|---|---|---|---|---|
| 2026-11-30 | v2/ui@448de18 (deps only) | – | – | none | T1 ✓; no shell yet, nothing else to review |
| 2026-11-30 | v2/ui@513764d (shell, 7 routes; pages still legacy) | ✓ shell | ✓ shell | 7 (`reviews/ui-513764d.md`) | shell passes; 1 contract + 1 layout + 5 small findings |
| 2026-11-30 | main@2698528 (ui slice 1 merged: primitives) | ✓ gallery | ✓ gallery | 0 new | step panel primitives pass all §10 checks on `/_primitives` (10/10 both themes); pages still legacy |
| 2026-11-30 | v2/ui@930419d (Box rebuilt) | ✓ shell+Box | ✓ shell+Box | 1 small (`reviews/ui-930419d.md`) | 513764d findings 1,2,4,7 fixed, 3 withdrawn (QA capture), 5-6 wait for Runs; Box passes |
| 2026-11-30 | v2/ui@97cb67f (Skills, Skill → Pipeline, Runs) | ✓ | ✓ | 1 small + 1 wording (`reviews/ui-97cb67f.md`) | rebuilt pages pass; findings 5-6 fixed; New skill and Lessons still pending |
| 2026-11-30 | v2/ui@05c4bcd on the **real stack** (H9) | ✓ | ✓ | 3 (`RESULTS.md` 21:16Z) | rebuilt pages pass on real data; findings: title not kept (app), live failure not an alert (ui), Runs link name (ui); bg/*.mp4 still shipped |
| 2026-11-30 | main@548828f (ui slice 3 merged) | ✓ | ✓ | 0 new (`reviews/ui-main-548828f.md`) | New skill passes; all slice 3 pages pass on the mock; only ui2's Lessons and Settings tabs remain |
| 2026-11-30 | main@47d84b4 (ui2 slice 1: Lessons, player) | ✓ | ✓ | 0 (`reviews/ui2-47d84b4.md`) | Lessons and player pass; only Settings' Box/Data tabs remain |
| 2026-11-30 | release 3bdf2bc (v2.0.0b1: ui2 slices 1-2) on the **real stack** | ✓ | ✓ | 4 small deviations (`reviews/ui2-3bdf2bc.md`) | Skill → Lesson, Skill → Audit and Settings pass (`skilltabs.qa.ts` 6/6); deviations: About credits/notices link, tt version in Box, Settings height jump, SOP line length |
