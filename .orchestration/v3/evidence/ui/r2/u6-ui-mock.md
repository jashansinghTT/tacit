# U6 on the mock: the Serve dialog's preflight, Models with no free chip, what a newcomer tries

When: 2026-12-14 19:10:06-19:10:53 UTC. Where: `v3/ui` at `c8a8ae0`'s pages (a mock dev server of the worktree on
:5729, `VITE_TT_ROBOTICS_MOCK=1`), headless Chromium 1440×1000 (`u6-ui-mock.mjs`, its log `u6-ui-mock.txt`), light and
dark. The mock follows CONTRACT 3's two reads (D43, D45): `GET /serve/preflight` (core) and `GET /first` (onboard's final
shape). The real API comes when core's and onboard's slices are on main.

| What a person does | What the page shows | Screenshot |
|---|---|---|
| Opens Models with every chip held | "Every chip is in use; stop one to serve another: chip 0: vision Stop · chip 1: speech Stop · chip 2: llm Stop · chip 3: gr00t Stop" | `u6-mock-held-{light,dark}.png` |
| Serve on GR00T N1.6 | Before Start: "No free chip. Every Blackhole chip on this box is in use: chip 0 (vision), … Nothing starts until one is free.", then each holder: "Chip 3: gr00t (changh95/GR00T-N1.7-3B-p150)", `tt robotics stop gr00t`, Stop. Serve disabled | `u6-mock-refused-{light,dark}.png` |
| Stop on gr00t, in the dialog | the Stop dialog over it ("Stop gr00t?", "Stopped. chip 3 is free."); the preflight asked again: "It will use chip 3, port 21032: free now, chosen because nothing else was asked for." Serve enabled; Serve: "Ready. It answers at http://127.0.0.1:21032." | `u6-mock-ok-{light,dark}.png` |
| A process tt did not start takes chip 3 (mock switch `tt-robotics.mock.foreign=3`, the tt-lab case of D42) | Models: "chip 3: tt-lab (tt did not start it)", no Stop for it; Serve: "Chip 3: tt-lab (a process) · tt did not start it, so TT-Robotics does not stop it.", Serve disabled | `u6-mock-held-foreign-dark.png`, `u6-mock-refused-foreign-{light,dark}.png` |
| A newcomer's box (nothing runs) | "New here? Three things to try": 1. The robot policies this box can serve `tt robotics list`, 2. Serve one on a free chip `tt robotics serve MODEL`, 3. The reference app: its models and the web UI `tt robotics demo up` (with only the reference stack running, the third is `tt robotics demo ingest VIDEO`, browser-tested) | `u6-mock-try-{light,dark}.png` |

Console errors: none. Found by looking and fixed (`c8a8ae0`): the holders' Stop buttons had different widths, so the
command blocks did not line up; the first screen's reasons started lower case on the page.

Gates at `a19db77` + `c8a8ae0`: typecheck, lint, unit 107/107, build, full mock smoke 169/169 (2 workers, 6.0 min, ended 19:07:55 UTC,
before the look fix), Models 16/16 with axe light/dark after it (the refused preflight, the held-chips line, the
newcomer panel).
