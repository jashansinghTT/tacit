# ui: self-review against the design brief (research/design.md)

State at v2/ui 438e229 (main 47d84b4 merged). Scope: the `ui` card (brief section 12 steps 1-10 and
13-17); Lessons, the player, Skill → Lesson and Audit, and Settings are `ui2`'s.

## Matches

- **System (2-5).** React 19.3, Vite 7, Vesper 0.5.3 pinned, Tailwind 4 with Vesper's entry; Inter
  Tight and IBM Plex Mono self-hosted (0 remote font URLs in dist); light, dark and system themes set
  before paint; the focus ring raised to 3:1 (3.4); reduced motion stops animation; recharts, Geist,
  Instrument Serif and the framer-motion page transition gone.
- **Shell (6).** Sidebar (New skill, Skills, Lessons, Runs, Box, recent skills by day, collapse to a
  rail, a drawer below 1024 px), header with the page title, the box menu and theme, footer with the
  hardware badge and box figures, a skip link, one error boundary per route. Links are named by their
  label; the Runs and Box dots are their description (qa H9).
- **IA (8).** The 7 routes; every 8.3 redirect, plus `/robot/:id` to the pipeline step that holds the
  old lab mode's part. The cut layer (8.2) is gone: landing, exchange, listing, sell, library,
  earnings, team, Robot Lab and its index, tour, top bar, featured picks, the v1 skill page,
  `public/bg` (0 `.mp4` in dist).
- **Step panel (10).** Every backend step is a panel with the exact `tt …` command from the API (the UI
  builds none; edited params are rendered by `POST /api/pipeline/preview`), Run, Cancel, the checklist
  with counted progress, the live log (follows, stops when scrolled up, jumps back), the failure card
  (cause, consequence, actions; `role=alert` only for a failure seen live, including a Retry that
  fails at once), and "Last run" with the job's own command next to its results. A refused Run (501,
  409) stays on the panel with its next step. Commands always show whole (DECISIONS 33).
- **Pages (9).** Skills (TT Studio's table: search, status chips, pipeline dots, robot result);
  Skill → Pipeline with "Run remaining steps" as one server job (DECISIONS 29) and every robot step's
  results: the task's program, scene and a preview of the program in simulation; the dataset; training
  (loss with seed bands, simulated validation with Wilson whiskers, per-seed table); evaluation (Wilson
  bars, paired differences, McNemar, failure categories, a cell per episode from `episodes.csv`, the
  failed episodes as a table); exports (LeRobot, ROS 2 MCAP with topics, ONNX from the newest run, npz;
  each check's report); the deployed server (parity, latency, soak, Stop). New skill (source, name,
  expert, consent, the backend's ingest command, Start). Runs (filters, log modal, `?job=`, a ticking
  Took). Box (cards, devices, models, setup and serve panels).
- **Charts.** Hand-drawn SVG, two validated series colours per theme, intervals everywhere, hover and
  arrow-key readouts, a table alternative for each.
- **Accessibility (11).** axe (WCAG 2.2 AA) on every rebuilt route and the new robot views, light and
  dark; a keyboard-only walk from New skill to a step's log; landmarks, headings, `aria-current`,
  labelled controls, polite status per panel.
- **Checks (12.16).** No mock code, remote fonts or `.mp4` in dist; three.js only when a 3D view opens
  (a smoke test fails otherwise; the legacy Lesson tab used to pull it into every skill page).
- **Docs (12.17, 13).** `docs/media/screenshots/*-{light,dark}.png` from the real app on a copy of the
  box's home (paths neutralised) and the README table; `web/README.md`; `web/THIRD_PARTY_NOTICES.md`
  generated from what the build ships (`npm run notices`).

## Deviates, and why

- **Webcam capture is still v1, inside New skill.** `/new?source=webcam` embeds the v1 live capture
  (with the coach) as a `.tacit-legacy` island under the Vesper form. The brief says never to mix the
  systems on one page; I kept it to ship New skill without losing the coach. Rebuilding the capture view
  on Vesper (video, coach panel, a collapsed Telemetry accordion) is the next piece of my card.
- **Skill → Lesson and Audit tabs are v1 islands** until `ui2` rebuilds them (their card).
- **Watch trial N** is not wired: v1's run stream plays its own scene and policy, so it would not
  replay an evaluated episode. DECISIONS 38: robot adds a v2 route in M3; the grid gets Watch then.
- **The program preview uses the v1 sim stream**, labelled as a preview of the program, never a trial
  or a result (the lead's condition); it moves to robot's v2 route if that covers a scripted preview.
- **Soak** shows its last result on the deploy step but cannot be started from the UI yet
  (`POST /api/v2/robot/deploy/soak`); Stop is there.
- **No ControlledModal/ControlledSheet:** Vesper 0.5.3's Modal and Sheet are already controlled.
- **The log viewer** shows the newest 2,000 rows with a note instead of windowing (rows wrap).
- **The exchange API client, queries and mock routes** remain until `ui2` removes them with the
  personas (the lead's split).
