# ui step 1: information architecture and the Models page (for the lead's review)

Branch `v3/ui` (commits listed in handoff.md). Everything below runs on the in-app mock backend built from
CONTRACT 2-3 (`VITE_TT_ROBOTICS_MOCK=1`); the real `/api/robotics/*` does not exist yet. Screenshots in this
folder: `models-{light,dark}.png` (whole page), `serve-*.png`, `stop-cohost-*.png`, `logs-*.png`,
`sidebar-{rail,drawer}.png`.

## The map

```
Sidebar                         Route                 Page
ROBOTICS
  Models                        /                     Running (status) · Models (list) · Stacks
                                /models/:name         a running model: Overview · Spec · Check · Bench · Sim   (step 2)
  Train                         /train                chips, tasks, runs, checkpoint, playback                 (step 2)
  Datasets                      /datasets             validate against a spec, convert                         (step 2)
REFERENCE APP
  Skills                        /skills               (was /)
  New skill                     /new
  Lessons                       /lessons
──────────
  Runs                          /runs                 every job, robotics ones included
  Box                           /box                  chips and the reference recipe's model groups
Settings (modal)
```

Decisions (and why):

1. **Models is `/`, the product's home.** Skills moves to `/skills` (it used to redirect there to `/`); `/models`
   redirects to `/`; the old links that led to Skills (`/robot`, `/exchange/*`, `/library`, `/earnings`) now
   land on `/skills`. A skill's header crumb and "Go to Skills" follow.
2. **Runs and Box sit below both groups, unlabelled** (the card put Runs under Reference app). Serve, stop, check,
   bench and train are jobs too, so Runs is where any of them is found again after its dialog is closed; Box shows
   the chips for both.
3. **No primary button at the top of the sidebar.** "New skill" was the one primary action of the v2 app; it is now
   an item of the reference app group (Ctrl/Cmd+Shift+O still opens it). The recent-skills history shows only on
   the reference app's pages, so the Robotics section's sidebar stays the product's.
4. **Train and Datasets join the sidebar with their pages (step 2), not before**: no placeholder pages ship.
5. **A running policy gets its own page (`/models/:name`)** with tabs, opened from its name in Running. Spec,
   Check, Bench and Sim are per model, so they live there, not as top-level pages.

## The Models page

Top to bottom, one column (max 80rem):

- **Running** (`tt robotics status`): one row per model, each co-host member its own row; role tag (policy /
  perception / what the reference stack's others are); where (`chip 3`, or `CPU` for the reference policy server,
  labelled "CPU reference server"); endpoint with a copy button; health `ready | busy | starting | down`; uptime;
  Logs and Stop. Policies first. A model stuck at Starting gets a one-line note pointing at its log. Under the
  table, one line on the reference app (running at its URL, "an example of what the models can do, not the
  product"). The `tt robotics status` command sits next to the heading.
- **Models** (`tt robotics list`): name and bundle id, role, hardware, size, on disk, and a **Verified** (green
  shield) or **Unverified** (amber warning) tag; Serve, or "Running as <name>" when it already runs, or "Needs
  n300" for another board. Filters: All / Policies / Perception, On disk only (`--cached`), Other boards too
  (`--all`); under the table, the tt command the rows came from, for which board and how long ago (from the API,
  the UI builds none). Rows from an older read get a warning with Try again; no rows at all get the error and the
  command to run (`catalog-{stale,down}-light.png`).
- **Stacks** (the shipped `stacks/*.yaml`): name, path, state (Up / Partly up / Not running), what each instance
  serves on which chip, Serve and Stop.

Dialogs:

- **Serve**: the bundle's facts, the exact command; for an unverified bundle the warning and a checkbox that
  answers tt's question (Serve stays disabled until it is ticked). Then the job: its own command (with `--yes`),
  status, the checklist (find bundle, pick a free chip, pull, start, wait for /health), the live log, and either
  "Ready. It answers at http://…" or the failure card. Closing keeps it running (Runs has it); Cancel serving
  cancels the job.
- **Stop**: what stops and what is freed ("frees chip 3"; "runs on the CPU, so no chip is freed"); for a co-host
  member, that its whole container stops ("hamer shares one container with gaze, rfdetr, vggt"); for a model
  started by plain `tt serve` or someone else, a warning; the command; then the job and "Stopped. chip 3 is free."
- **Logs**: the container's last 500 lines, re-read every 2 s, and `tt robotics logs NAME --follow`.

The mock is this box as found: the reference stack on chips 0-2, GR00T N1.7 on chip 3 stuck at Starting, the
CPU reference policy server. So the first Serve of a GR00T fails with "No free chip" naming chip 3's holder and the
stop command, which is what would happen here; stop gr00t, serve again, and it is ready on chip 3.

## What the page needs from core (through the lead)

The UI reads only these; all commands come from the API.

| Endpoint | The UI reads |
|---|---|
| GET `/api/robotics/models?all=&cached=&refresh=` | core's built shape `{models: [ModelRow], catalog: {device, command, age_s, stale, error, filter}}`: under the table the catalog's command and age; a stale copy gets a warning with Try again (`refresh=1`); 502 `catalog_unavailable` shows its message and `detail.next_step` (aligned at `f368944`) |
| GET `/api/robotics/status` | `{models: [RunningModel], app: {running, url, version, command}, command}`; per row `commands.logs`, `commands.stop`, `started_by`, `stack`, `group`, `container` |
| **GET `/api/robotics/stacks`** (new, not in CONTRACT 3) | `{stacks: [{name, path, description, instances: [{name, model, chips, port}], state: "up"\|"partial"\|"down", commands: {serve, stop, status}}]}`: the page cannot list the shipped stacks or their state without it |
| POST `/api/robotics/serve` | `{model, yes?}` or `{stack}` → `{job}`. Errors as the app's envelope: 409 `confirm_required` (unverified, no `yes`), 409 `already_running`, 404, 400 `unsupported`. `job.cli` = what a person types (`tt robotics serve ID --yes`, no `--json`); `job.result` for a model `{name, model, chips, endpoint}` (the ready line shows `endpoint` if present) |
| POST `/api/robotics/stop` | `{name}` or `{stack}` → `{job}`, `job.cli` = `tt robotics stop NAME` / `--stack FILE` |
| GET `/api/robotics/logs/{name}?tail=` | `{lines: [string], command}` (`command` = `tt robotics logs NAME --follow`); objects `{text, level?, t?}` also work |

Job kinds the UI labels in Runs: `serve`, `stop`. One renderer note: the mock's generic failure card still
writes `tt tacit logs <job>` for "Read the log" because it uses the port of `commands.py`'s `render()`; when core
moves `commands.py` to `tt robotics …` (v3 D11), `web/src/lib/mock/commands.ts` follows (core keeps them equal).
