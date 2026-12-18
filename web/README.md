# TT-Robotics web app

React 19, Vite 7, strict TypeScript, Tailwind 4 with Tenstorrent's Vesper design system
(`@tenstorrent/vesper` 0.5.3, pinned), TanStack Query 5, react-router 6. three.js with
react-three-fiber 9 and drei 10 for the 3D views, loaded only when one opens. Inter Tight and IBM
Plex Mono are bundled (fontsource), so the app requests nothing from outside the box. Node 24, npm.

The app looks like a sibling of TT Studio and works like Open WebUI: a sidebar with New skill and
the recent skills, one centred column, one header control. The design brief is
`.orchestration/v2/research/design.md`; the API is `docs/API.md`.

## Run

```bash
npm install
npm run dev          # http://127.0.0.1:5710, proxies /api /ws /media /sim to the backend on :8710
npm run dev:mock     # same, but every request is answered by the in-app fake backend
npm run build        # web/dist, which the backend serves at /
npm run typecheck && npm run lint && npm test
```

`TT_ROBOTICS_BACKEND=http://host:port npm run dev` points the proxy at another backend.

## Routes

| Route | Page |
|---|---|
| `/` | Skills: every skill in a table, with search and status filters |
| `/new` | New skill: upload, webcam (with the coach) or a sample; expert, consent, the equivalent command |
| `/skills/:id` | A skill: Pipeline (default), Lesson and Audit tabs; `#step-<key>` opens a step |
| `/lessons`, `/lessons/:id` | Lessons and the lesson player (the `ui2` card rebuilds these) |
| `/runs` | Every job with its command; `?job=<id>` opens its log |
| `/box` | Boards and chips, the models, and the setup and serve steps |

Old links redirect (`src/App.tsx`): `/studio`, `/skills`, `/learn`, `/team`, `/robot`, `/robot/:id`
(to the pipeline step that has the old Robot Lab mode's part), `/exchange/*`, `/library`, `/earnings`.

## Step panels: the UI shows the backend's commands

Every pipeline step (`GET /api/pipeline`, `GET /api/skills/{id}/pipeline`) is a step panel: the exact
`tt …` command from the backend, Run with editable params, Cancel, a checklist, the live log and a
failure card. **The UI never builds a command string.** Edited params are rendered by the backend
(`POST /api/pipeline/preview`); a job's own command (`cli`) is shown as "Last run" next to its
results. Copy works on plain HTTP too (`src/lib/clipboard.ts` falls back to a hidden textarea, then
selects the command and says so).

- `src/components/step/`: `StepPanel` (the panel), `PipelineStepPanel` (binds a backend step: preview,
  run, cancel, job feed, refusals with their next step), `FailureCard`, `LogViewer`, `JobLogModal`.
- `src/components/ui/CommandBlock.tsx`: the whole command, always on screen; it wraps between words.
- `src/lib/jobs.ts`: `useJobFeed` (the whole log by line number, then the socket's snapshots and
  typed events, with a polling fallback), `useCommandPreview`, `useRunStep`, `useCancelJob`.
- `src/components/pipeline/`: the skill's pipeline and each robot step's results (task program and
  preview, dataset, training curves, evaluation with Wilson intervals and the episode grid, exports,
  the deployed server).
- `src/components/charts/`: hand-drawn SVG charts (loss with seed bands, simulated validation with
  intervals, rate and difference bars). Two series colours only, from the tokens below.

## Tokens and styles

- `src/styles/index.css`: Tailwind, Vesper's Tailwind entry (`bg-vesper-*`, `p-vesper-4`,
  `rounded-vesper-2`, `vesper-dark:`), the reduced-motion rule and base styles.
- `src/styles/tt-robotics-tokens.css`: TT-Robotics' few additions: the focus ring raised to 3:1, the layout sizes
  (header, footer, sidebar, column), the overlay colours for hands, gaze and parts, the chart colours
  `--tt-robotics-chart-1/-2/-neutral` (light and dark, checked for colour-blind separation) and the media
  surface.
- Theme: light, dark or system, set by `data-vesper-theme` on `<html>` (an inline script in
  `index.html` applies it before paint; the switcher stores it as `tt-robotics-theme`).

## Mock mode

`VITE_TT_ROBOTICS_MOCK=1` is a build-time switch (`src/lib/api/client.ts`). Vite removes every
`if (MOCK)` branch and the dynamic imports behind them from a normal build, so the shipped app
only talks to the real backend (`grep -rl mockFetch dist` is empty). The real build also strips
`public/mock/` (the mock media).

The fake backend in `src/lib/mock/` answers every route and socket in `docs/API.md` with the same
shapes: `jobs2.ts` is one job engine computed from elapsed time (snapshots, logs and socket events);
`pipeline2.ts` the pipelines, previews and the run job; `robot2.ts` robot v2 with Wilson intervals
and seeded history. Switches, set in `localStorage` before the page loads:

| Key | Effect |
|---|---|
| `tt-robotics.mock.fault` = `export,train,…` | new jobs of those kinds fail at their first stage |
| `tt-robotics.mock.gr00t` = `booting` or `down` | the optional GR00T group is not serving |
| `tt-robotics.mock.down` = a group | a required model group is down |
| `tt-robotics.mock.robotics` = `xvla` or `empty` | `demo up` never ran: the reference app's models are not started, not down (`xvla`: X-VLA alone holds chip 0; with `tt-robotics.mock.down` = a group, `serve --stack reference` started only that group and it is down) |
| `tt-robotics.mock.nojobs` = `1` | a box that has run nothing |
| `tt-robotics.mock.nosamples` = `1` | a box whose setup has not fetched the samples |
| `tt-robotics.mock.noextra` = `1` | MCAP and ONNX exports answer 501 (no robot extra) |
| `tt-robotics.mock.simspeed` = `20` | simulation runs stream that many frames per tick instead of real time |

`/_primitives` (mock builds only) shows every step panel state for review and tests.

## Tests

```bash
npm test                                       # vitest: clipboard, argv, durations, log follow, stats, CSV
npx playwright test --project=smoke            # mock backend (starts a mock dev server on :5719, or TT_ROBOTICS_E2E_PORT)
TT_ROBOTICS_SHOTS_DIR=… npx playwright test --project=screenshots   # every route, light and dark
TT_ROBOTICS_E2E_BASE=http://127.0.0.1:8710 npx playwright test --project=smoke   # the real stack
```

- `e2e/global-setup.ts` makes the fake camera and microphone inputs and imports every lazy page once
  on the dev server, so no test is first to hit a cold import.
- `e2e/fixtures.ts`: `test` fails on any console error; `REAL`; `openReadySkill`; `studioUrl`.
- axe (WCAG 2.2 AA) runs on every rebuilt route in light and dark (`a11y.spec.ts` and per page), plus
  a keyboard-only walk from New skill to a step's log.
- On the real stack only touch "QA " skills; never write into demo data from a test.

## Checks before a release

- `grep -rlE 'fonts.googleapis|fonts.gstatic' dist` and `grep -rl mockFetch dist` are empty.
- three.js loads only for a 3D view (a smoke test fails if Skills, New skill, Runs, Box or a pipeline
  request it).
- `npm run notices` regenerates `THIRD_PARTY_NOTICES.md` (every package the build ships, with its
  licence text) when dependencies change.

## Where else things are

- `src/components/layout/`: AppShell, Sidebar (recent skills, Runs and Box dots), Header (title, box
  menu, theme), Footer (hardware and box figures), page error boundary, Settings modal.
- `src/lib/box.ts`: model groups from the box status and the serve steps (serving, booting, off, down).
- `src/lib/api/`: types from `docs/API.md`, the fetch client, sockets, `v2.ts` (CONTRACT 2 and 3) and
  the hooks for the v1 routes the app still serves (skills, lessons, capture); `normalize.ts` evens out
  their payloads.
- `src/lib/playback.ts`, `src/lib/media.ts`, `src/components/overlay/`: the video clock, camera and
  microphone, and the overlays drawn over video.
- `src/components/studio/`: the webcam capture with the coach (`LiveCapture`, `useCapture` over
  `WS /ws/capture/{skill}`).
- `src/features/robot/`: the simulation viewer and its stream, used by the task step's program preview
  and by Watch on an evaluated episode.
- `src/three/`: ghost hands, point cloud, the HTML overlay for the 3D views, and the Franka kinematics
  the mock's robot runs use.
- `scripts/notices.mjs`: writes `THIRD_PARTY_NOTICES.md`.
