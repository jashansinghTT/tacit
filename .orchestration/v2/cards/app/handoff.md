# Handoff: app, slices 1 and 2

Branch `v2/app` at `b3131c7` (8 commits on top of main `3cb7743`). Merge with `git merge --no-ff v2/app`.

## What it gives

Slice 1, packaging and paths (CONTRACT 1, DECISIONS 4)
- Root `pyproject.toml`: distribution `tacit` 2.0.0b1, script `tacit = tacit.cli:app`, packages
  `backend/tacit` and `sim/tacit_sim`, extra `robot` (mujoco, pyarrow, CPU torch 2.14.1 by URL + sha256).
- `hatch_build.py` puts `web/dist` → `tacit/_web`, recipes → `tacit/_recipes`, `models/cohost-vision`
  → `tacit/_vision`, the Panda model → `tacit/_menagerie` into a real wheel (it refuses to build a
  wheel without `web/dist`); editable installs need no web build.
- `config.py`: read-only assets from the package with a checkout fallback; writable state under
  `TACIT_HOME` (checkout: the repo root, so data stays in `data/`; installed: `~/.tacit`;
  `TACIT_DATA` still wins). No directories are created at import; the app calls `ensure_dirs()`.
- `GET /api/health` → `{ok, version, home, recipe, pid}`. `tacit --version` (prints the git sha),
  `tacit serve` (foreground uvicorn, refuses a busy port with the next step, writes and removes
  `$TACIT_HOME/run/app.json`). `backend/tacit/recipes/default.toml` (the four groups).

Slice 2, jobs, logs, commands, pipeline (CONTRACT 2, 2c)
- `tacit.commands.render(verb, *args, **opts)` / `render_tt(...)`: the only place a `tt …` string is made.
- Jobs: log lines `{n,t,level,text}` (stages, throttled progress, `tacit`/`tacit_sim` log records made
  inside the job, also from its threads) in memory and `data/jobs/<id>.jsonl`; typed WS events
  (`log`, `step`, `progress`, `error`) between snapshots; `cli`/`argv` on jobs and on stages that run
  alone; tt-style failure cards in `error`; cancel (`cancelling` → `cancelled`; queued jobs at once;
  threads stop at `job.check_cancelled()`); lanes (`jobs.run(job, fn, lane="robot")` runs one at a
  time); `created_at`/`started_at`/`finished_at`; progress persisted on state changes and at most 1/s.
- Routes: `GET /api/jobs?kind=&skill_id=&status=&limit=`, `GET /api/jobs/{id}/log?after=&limit=`,
  `POST /api/jobs/{id}/cancel` (409 `not_running`), `GET /api/pipeline`, `GET /api/skills/{id}/pipeline`.
- `docs/API.md` section "v2" documents all of it.

## Gate evidence
- `.venv/bin/python -m pytest backend/tests -q` → **90 passed** (55 before + 35 new: test_cli 8,
  test_packaging 1, test_jobs 25, test_api health 1). `cd sim && ../.venv/bin/python -m pytest tests -q`
  → **37 passed, 2 skipped**. test_jobs ran 3 times in a row green under load average ~40.
- Wheel, isolated `uv tool install`, `tacit serve` from the package: `evidence/app/slice1-packaging.md`.
- Live API (real `tacit serve`, upload, process, cancel, log paging, socket events, pipelines):
  `evidence/app/slice2-jobs-pipeline.md`.

## After merging
- The root `~/tacit/.venv` needs the new backend deps (typer, rich): `uv pip install -e 'backend[dev]'`
  again, or switch it to the root package: `uv pip uninstall tacit-backend tacit-sim && uv pip install
  -e '.[robot]' pytest pytest-asyncio respx`. `deploy/run-backend.sh` is unchanged and still works.
- To build a wheel: `web/dist` must exist (`cd web && npm run build`), then `uv build --wheel`.

## For the robot card (no edits to app files needed)
- `backend/tacit/robot/api.py`: `app.py` already includes `robot_api.router` when the module exists,
  and `GET /api/skills/{id}/pipeline` calls its `pipeline_state(skill_id)` (CONTRACT 2c shape).
  Do not add another include line.
- CLI verbs: `backend/tacit/cli/robot.py` with `def register(app: typer.Typer)`; `cli/__init__.py`
  imports it when the file exists.
- Jobs: `jobs.create(kind, skill_id, stages, cli=commands.render("train", ds, steps=…, seeds=…))`,
  stages may be dicts `{"name", "label", "cli"}`; `jobs.run(job, fn, lane="robot")` for the
  one-CPU-heavy-job rule; call `job.check_cancelled()` in long thread loops; `job.log(text, level)`;
  `job.stage_progress(frac, detail, done=, total=, unit="episodes")`; `failures.register(Exc, fn)`.
- v1 `robot/lab.py`: cancelling a v1 train job leaves `robot.policy.status = "training"` until a
  restart (CancelledError is not an Exception); worth the same fix as processing got.

## For the ui card
- Contract additions beyond CONTRACT 2 (all additive): `stages[i].label`; job `created_at`,
  `started_at`, `finished_at`; step event `state` may be `skip`; progress `unit` is `"fraction"` with
  `total` 1 when a stage gives no count; serve steps carry `group` and `bundle`; process, verify and
  audit POSTs also return `command`; list items omit `log_tail`.
- Transition: the current (old) web UI renders `job.error` as text and treats every socket message as
  a snapshot, so with this merged its processing view glitches on failures and log events until the
  new UI lands. The new UI should key on `"type" in msg`.

## Proposed for CONTRACT 4 (lead)
- Verbs the app renders that the grammar list does not name yet: `tt tacit skill process <skill>`,
  `tt tacit skill verify <skill>`, `tt tacit audit run <skill> <video> [--worker NAME]`. They will be
  implemented with the app verbs (slice 5).
