# v2 contract between cards

The lead owns this file. Cards build against it in parallel. To change it, write the proposed
change in your `status.md` under "For the lead" and message the lead; the lead edits this file,
records a decision in `DECISIONS.md`, and tells every affected card. When a part is implemented,
its owner also documents it in `docs/API.md` (section "v2").

Ids follow `storage.py`: `[a-z]{2,5}_[0-9a-z]{2,16}`. New kinds: `ds_` dataset, `tr_` training
run, `ev_` evaluation, `ex_` export, `dp_` deployment. Every error uses the existing envelope
`{"error": {"code", "message", "detail"}}`.

## 1. Health and identity (owner: app)

`GET /api/health` → `{"ok": true, "version": "2.0.0b1", "home": "/home/<user>/.tacit",
"recipe": "default", "pid": 41233}`. Cheap: no model probes.

## 2. Jobs, logs and equivalent commands (owner: app)

Every long action is a job in the existing job system (`jobs.py`), so the UI and the CLI see the
same thing.

- Job snapshot (`GET /api/jobs/{id}`, and every `WS /ws/jobs/{id}` message) gains:
  - `cli`: the exact `tt tacit …` command that does what this job does (string), e.g.
    `tt tacit train ds_8k2m --steps 20000 --seeds 3`, and `argv` (the same as a list);
  - per stage, `stages[i].cli` when that stage can be run alone (else `null`);
  - `log_tail`: the last 50 log lines in the snapshot;
  - `error`, when failed: `{cause, detail, evidence, consequence, actions: [..], log_path}`
    (tt-cli's failure-card shape, classified server-side).
- A log line is `{"n": int, "t": <unix float>, "level": "info"|"warn"|"error", "text": str}`.
  `WS /ws/jobs/{id}` also sends `{"type": "log", ...line}` as lines are written, and
  `{"type": "step"|"progress"|"error", ...}` events with the fields of tt-cli's serve events
  (`step {key, state: start|done|fail, label, detail}`, `progress {done, total, unit}`).
- `GET /api/jobs?kind=&skill_id=&status=&limit=` lists jobs, newest first.
- `GET /api/jobs/{id}/log?after=<n>` → `{"lines": [line, ...], "next": <n>}`.
- `POST /api/jobs/{id}/cancel` → the snapshot with `status: "cancelling"` then `"cancelled"`.
- Test-only fault injection (DECISIONS 17): `TACIT_FAULT=<kind>[,<kind>…]`, read once at app start,
  makes every job of those kinds fail at its first stage with a classified `error`
  (`cause: "injected fault (TACIT_FAULT)"`). Unset by default; never set by `tacit up` or tt.
- New job kinds: `task_check`, `dataset`, `train_v2`, `eval`, `export`, `deploy`, `soak`.
- Pipeline steps, rendered by one module (`backend/tacit/commands.py`) for both these endpoints
  and `job.cli`, so the command shown is the command run:
  - `GET /api/pipeline` → the box-level steps (`setup`, `serve`; one `serve` step per model
    group with its `tt serve … --device-id N --port P` command);
  - `GET /api/skills/{id}/pipeline` → that skill's steps, in order: `skill` (process video),
    `task`, `dataset`, `train`, `eval`, `export`, `deploy`.
  - Each step: `{"key", "title", "description", "command", "argv", "runs_on", "status",
    "job_id", "summary", "run": {"method": "POST", "path": "/api/…", "params": {defaults}}|null,
    "logs_command", "cancel_command"}`. `runs_on` is one of `cpu`, `chip:N`, `chips:0-3`,
    `gpu-host`. `status` is `idle|queued|running|done|failed|cancelled|skipped`. The UI runs a
    step by sending `run.params` (edited) to `run.path`, and shows `command` exactly as given.
  - `POST /api/skills/{id}/run` `{preset: "quick"|"realistic", from: <step key>|null}` → `{job_id}` (DECISIONS 29):
    one `run` job that runs the skill's remaining steps in order (the same stages as `tacit run`), each as its
    own job listed in the parent's log and stages, with `cli` = `tt tacit run <skill> --preset P`. `tacit run`
    is a client of this endpoint (it follows the parent job). The skill step of `GET /api/skills/{id}/pipeline`
    carries `run_all: {command, argv, run: {method, path, params}}` for the UI's "Run remaining steps".
  - `POST /api/pipeline/preview` `{skill_id|null, key, params}` → `{command, argv}` (DECISIONS 25): the
    command a step would run with edited params, rendered by `tacit.commands` like every other command.
    The UI calls it (debounced) while the user edits a step's params and shows the result; it never
    assembles a command string itself.
    Key `ingest` with `skill_id: null` (DECISIONS 32) previews New skill: `params {source: upload|sample|live,
    video, sample_id, title, expert, consent}` → `tt tacit skill ingest <video> [--title T] [--expert NAME]
    [--consent]` (a sample renders the path `tacit setup` put it at); `source: live` returns `command: null`
    with `note` ("live capture runs in the browser; the CLI ingests a recorded file").

## 2b. Skills, people, consent and the box (owner: app)

- Personas leave the UI. Skills gain `expert` (a name, free text) and `consent`
  (`{"motion_data": bool, "video": bool, "by", "at"}`), editable with `PATCH /api/skills/{id}`.
  Every export of a skill's data (section 3: the skill, its datasets of any source, its runs) refuses with
  409 `consent_required` when `consent.motion_data` is false, checked when the export is asked for and again
  when its job starts; an export that includes video also needs `consent.video` (DECISIONS 30). Training,
  evaluation and deploy on the box are not exports and need no consent.
  `X-Tacit-User` keeps working for old clients; lesson sessions take a `trainee` name.
- `/api/box` adds: `devices` (from `/sys/class/tenstorrent` and hwmon only, never `tt device status` or
  tt-smi, DECISIONS 26: index, board_type, temperature_c, power_w, aiclk_mhz, voltage_v; `null` where the
  board does not report a value),
  `host_load` (`cpu_pct`, `ram_pct`, `ram_gb`; `host` stays the hostname string, DECISIONS 16), and
  per model group `served_by` (bundle, container, started_by_tacit) and `serve_command`.

## 2c. Python seams between app and robot (owner: lead)

So the two cards build in parallel without waiting on each other (DECISIONS 14):

- `tacit.commands.render(verb: str, *args, **opts) -> {"command": str, "argv": list[str]}` (app).
  `verb` is a CONTRACT 4 verb path with spaces (`"train"`, `"dataset build"`, `"skill ingest"`,
  `"logs"`); `args` are positionals, `opts` long options (`seeds=3` → `--seeds 3`, `True` → bare flag,
  `None` dropped, lists joined by commas). `argv` starts `["tt", "tacit", …]` and `command` is
  `shlex.join(argv)`. Every `job.cli`, `stages[i].cli` and pipeline `command` comes from it; nobody
  else formats a `tt …` string. The box steps (`tt serve …`, `tt launch tacit`) use
  `tacit.commands.render_tt(*argv_after_tt)` with the same return shape.
- `tacit.robot.api.pipeline_state(skill_id: str) -> dict[str, dict]` (robot). Keys `task`,
  `dataset`, `train`, `eval`, `export`, `deploy`; each value
  `{"status", "job_id", "summary", "runs_on", "cli": {"verb", "args", "opts"}, "run": {"method", "path", "params"}|null}`
  where `cli` is what `render` takes and `run` the CONTRACT 3 call with its defaults (for example the
  newest dataset id for `train`). The app's `GET /api/skills/{id}/pipeline` calls it and adds `key`,
  `title`, `description`, `command`, `argv`, `logs_command`, `cancel_command`. Until robot lands it,
  the app imports it lazily and falls back to a stub (`idle`, default params) when it is missing.

## 3. Robot v2 API (owner: robot)

Routes live in a new router module (`backend/tacit/robot/api.py`) included by `app.py` with one
line. The v1 robot routes keep working unchanged (they become the `quick` preset).

| Route | Body / query | Returns |
|---|---|---|
| `GET /api/v2/robot/{skill_id}` | | overview `{skill_id, program, task, datasets[], runs[], evals[], exports[], deploy, presets}` (summaries, newest first) |
| `GET`, `PUT /api/v2/robot/{skill_id}/task` | TaskSpec v1 (research `robot.md` section S1) | the task |
| `POST /api/v2/robot/{skill_id}/task/check` | `{episodes: 20}` | `{job_id}`; result `{splits: {train: Rate, val: Rate, test_id: Rate, test_ood: Rate}}` |
| `POST /api/v2/robot/{skill_id}/datasets` | `{preset: "quick"\|"realistic", episodes, source: "scripted"\|"human"\|"mix", cameras: [], workers, seed}` | `{job_id, dataset_id}` |
| `GET /api/v2/robot/datasets/{dataset_id}` | | manifest: `{id, skill_id, task_hash, episodes, kept, generator: Rate, frames, robot_hours, size_bytes, formats[], lerobot_validated, path, created_at}` |
| `POST /api/v2/robot/datasets/{dataset_id}/train` | `{policy: "bc-mlp-noisy"\|"bc-mlp", steps, batch, lr, seeds, device: "cpu", dagger, val_every, sim_val_every, preset}` | `{job_id, run_id}` |
| `GET /api/v2/robot/runs/{run_id}` | | `{id, dataset_id, policy, config, device, seeds, best: {seed, step, sim_val: Rate}, files[], status, created_at}` |
| `GET /api/v2/robot/runs/{run_id}/metrics` | | `{rows: [{seed, step, loss, val_loss, lr, sim_val_k, sim_val_n, samples_per_s}]}` |
| `POST /api/v2/robot/evals` | `{skill_id, target: run_id\|"scripted"\|"gr00t"\|"replay", splits: ["test_id","test_ood"], episodes: 100, workers: 6, baseline, record: "failures"}` | `{job_id, eval_id}` |
| `GET /api/v2/robot/evals/{eval_id}` | | `{id, target, baseline, splits: [{name, n, k, rate, ci: [lo, hi], baseline: Rate\|null, paired: {diff, ci, mcnemar_p}\|null, failures: {reason: count}, time_to_success_s: [..]}], episodes_url, failure_media: [..]}` |
| `POST /api/v2/robot/evals/{eval_id}/watch` | `{split, seed, arm: "target"\|"baseline", realtime: true}` | `{run_id, ws: "/ws/robot/{run_id}", episode}`; the stream re-runs that evaluated episode (same split, seed, variation, noise, policy) and its `done` message has `trial: {matches, message: "matches the evaluated trial"\|the difference, differences, evaluated}` (DECISIONS 38) |
| `POST /api/v2/robot/exports` | `{source: dataset_id\|run_id\|skill_id, format: "lerobot"\|"lerobot-v21"\|"gr00t"\|"mcap"\|"onnx"\|"npz", include_video: false}` | `{job_id, export_id}`; a skill exports the expert's own demonstration (hands, gaze, detections, steps; lerobot, lerobot-v21 or mcap, no video) |
| `GET /api/v2/robot/exports/{export_id}` | | `{id, format, files: [{path, bytes, sha256}], validation: {ok, detail}, topics: [..] (mcap)}` |
| `GET /api/v2/robot/artifacts/{id}/download` | | the file or a zip |
| `POST`, `GET`, `DELETE /api/v2/robot/deploy` | `{run_id, target: "cpu", port: 21031}` | `{id, run_id, target, url, healthy, parity, latency_ms: {p50, p99}, started_at}` |

`Rate` = `{"k": int, "n": int, "rate": float, "ci": [lo, hi]}` (Wilson 95%).

Artifacts live under `<data>/skills/<skill_id>/robot/{task.json, datasets/ds_*, runs/tr_*,
evals/ev_*, exports/ex_*}/manifest.json`. One CPU-heavy robot job runs at a time; others queue.

## 4. The `tacit` command line (owner: app; robot owns its verbs)

Console script `tacit` from the root `pyproject.toml` (distribution `tacit`). Top-level names,
which tt-cli forwards as `tt tacit <name> …` (a contract test checks every one exists):

`status`, `run`, `skill`, `task`, `dataset`, `train`, `eval`, `export`, `deploy`, `sim`, `jobs`,
`logs`, `cancel`, `lesson`, `audit`, `open`, `setup`.

Not forwarded by tt (front door is `tt launch tacit`): `up`, `down`, `serve`, `recipes`, `vision`.
The Skill Exchange is cut from the product (DECISIONS 9): no `exchange` verb; its backend routes
stay untouched but unused.

Grammar of the main verbs (the backend's `commands.py` renders exactly these):
`tt tacit skill ingest <video> [--title T] [--expert NAME] [--consent]`,
`tt tacit skill list|show <skill>`, `tt tacit skill process|verify <skill>`,
`tt tacit audit run <skill> <video> [--worker NAME]`, `tt tacit task init|check <skill>`,
`tt tacit dataset build <skill> [--preset quick|realistic] [--episodes N]`,
`tt tacit train <dataset> [--steps N] [--seeds N] [--preset P]`,
`tt tacit eval <run|scripted|gr00t|replay> --skill <skill> [--split test-id,test-ood] [--episodes N]
[--baseline scripted|<run>]` (paired comparison, CONTRACT 3 `baseline`),
`tt tacit export <dataset|run|skill> --format lerobot|lerobot-v21|gr00t|mcap|onnx|npz`,
`tt tacit deploy <run> [--soak 30m] | --status | --stop`, `tt tacit run <video|skill> [--preset P]`,
`tt tacit sim serve <skill> [--endpoint tcp://127.0.0.1:5555]` (the skill's task over ZeroMQ for an outside
controller; runs in the foreground, not an app job), `tt tacit sim check --endpoint E [--steps N] [--json]`
(both need pyzmq, else exit 7),
`tt tacit jobs`, `tt tacit logs <job> [--follow]`, `tt tacit cancel <job>`, `tt tacit status`,
`tt tacit setup`, and for the box: `tt launch tacit`, `tt launch stop tacit`,
`tt serve <bundle> --device-id N --port P [--profile p150] --detach`, `tt model ps`,
`tt model logs <name> --follow`, `tt model stop <name>`, `tt device status`.

- The grammar above names each verb's main options; a verb may take more (`tacit <verb> --help`). Every run
  param a pipeline step exposes that has a flag is rendered by `tacit.commands` (DECISIONS 28), and
  `tests/contract/test_grammar.py` checks each rendered flag exists on the real verb.
- Pipeline verbs are HTTP clients of the running app (an explicitly set `TACIT_URL`, else
  `$TACIT_HOME/run/app.json`, else `http://127.0.0.1:8710`; DECISIONS 19). Progress goes to stderr; with `--json` stdout holds
  only the JSON result. Exit codes: 0 ok, 1 error, 2 usage, 7 unsupported (with the next step).
- `app` owns the framework (`backend/tacit/cli/__init__.py`, the HTTP client, progress rendering)
  and `status`, `run`, `skill`, `jobs`, `logs`, `cancel`, `lesson`, `audit`, `exchange`, `open`,
  `setup`, `up`, `down`, `serve`, `recipes`, `vision`. `robot` owns `task`, `dataset`, `train`,
  `eval`, `export`, `deploy`, `sim` in `backend/tacit/cli/robot.py`, registered by one line.
- When `TACIT_FRONTEND=tt`, hints say `tt launch tacit` / `tt tacit …`; otherwise `tacit …`.

## 5. tt ↔ Tacit (owners: app for Tacit's side, cli for tt's side)

Exactly as `research/ttcli.md` section 4: `tacit recipes --json`, `tacit status --json`,
`tacit up --recipe <path> [--port N]`, `tacit down [--keep-models]`, the environment tt sets
(`TACIT_HOME`, `TACIT_TT_MODEL`, `HF_HOME`, `HF_TOKEN`, `TACIT_FRONTEND=tt`, `PYTHONUNBUFFERED`),
and the recipe and status JSON shapes. Tacit's contract tests write `tests/contract/recipes.json`,
`status_up.json` and `status_down.json`; tt-cli's fakes copy them.

Optional groups (DECISIONS 22): a recipe group may say `optional = true` (the default recipe marks `gr00t`).
`tacit up` serves or reuses it like any group but does not wait for it: the app starts once every required
group is ready. In `tacit status --json` each group carries `"optional": bool`; `ready` is true when every
required group and the app are ready, and `degraded` is true when an optional group is not. tt-cli's
`tt launch tacit` treats "already running" the same way and prints the optional group's state.

Paths: `TACIT_HOME` defaults to the repo root in a source checkout (data stays in `data/`) and to
`~/.tacit` when installed as a package; `TACIT_HOME` or `TACIT_DATA` set explicitly always win.

## 6. Ports and chips (owner: lead)

| Group | Chip | Ports | Bundle | Profile |
|---|---|---|---|---|
| vision (cohost) | 0 | 21000-21003, status 21004 | local `tacit/cohost-vision` | p150 |
| speech (cohost) | 1 | 21010-21012, status 21013 | `jashansinghTT/cohost-speech-blackhole` | p150 |
| llm | 2 | 21020 | `jashansinghTT/gpt-oss-20b-blackhole-fast` | p150 |
| gr00t | 3 | 21030 | `changh95/GR00T-N1.7-3B-p150` | default |
| Tacit app | - | 8710 | | |
| robot policy server | - (CPU) | 21031 | | |

tt-model for cohost until tt-model-manager #214 merges: `feat/cohost-runtime` 4986b0f, installed
in its own uv tool dir (never over `~/.local/bin/tt-model`) and passed as `TT_TOOL_BIN_TT_MODEL`
to tt and `TACIT_TT_MODEL` to Tacit. The `cli` card installs it and writes its path in
`.orchestration/v2/env.sh`, which every session sources.
