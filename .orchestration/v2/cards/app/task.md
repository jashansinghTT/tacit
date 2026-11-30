# Card `app`: Tacit as an installable app, its CLI, and one command renderer

Owner: `tacit-v2-app`. Worktree `~/tacit-wt/v2-app`, branch `v2/app`. Lead: `LEAD.md`.

## Read first

- `~/tacit/.orchestration/v2/{PLAN,DECISIONS,CONTRACT}.md`. You own CONTRACT sections 1, 2, 2b, 4
  (framework and app verbs) and Tacit's side of 5.
- `research/ttcli.md` sections 0, 2 (D1-D10), 3.4, 4, 6, 7.3: what tt-cli expects from Tacit.
- `research/tacit-map.md`: the codebase map, setup commands (section 9), bugs (section 11) and change
  maps 12a and 12c.
- `research/design.md` section 10.12 (what the UI needs from the backend).
- ECC reference skills: `python-testing`, `tdd-workflow`, `api-design`, `contract-first`,
  `verification-loop`.

## Goal

Tacit installs as one `tacit` distribution, starts and stops its whole stack with `tacit up` /
`tacit down`, is driven by `tacit <verb>` (which tt forwards as `tt tacit <verb>`), and its API gives
the UI and the CLI the same jobs, logs and commands.

## Order of work (merge in slices; tell the lead when each slice is ready)

1. **Packaging and paths.** Root `pyproject.toml` (DECISIONS 4; ttcli.md D8): distribution `tacit`,
   script `tacit = "tacit.cli:app"`, packages `backend/tacit` and `sim/tacit_sim`, dependencies of
   both, extra `robot` with the CPU torch wheel by direct URL, hatch `force-include` of `web/dist` →
   `tacit/_web`, `backend/tacit/recipes` → `tacit/_recipes`, `models/cohost-vision` → `tacit/_vision`.
   `config.py`: read-only assets from the package with a checkout fallback; writable state from
   `TACIT_HOME` (checkout default unchanged, installed default `~/.tacit`; `TACIT_DATA` still works);
   stop creating directories at import. `tacit --version`, `tacit serve` (foreground uvicorn).
   Keep the existing dev flows working (`deploy/run-backend.sh`, the root `.venv`, tests).
2. **Jobs, logs, commands, pipeline** (CONTRACT 2): log lines per job (stored, streamed over the job
   socket, `GET …/log?after=`), `GET /api/jobs`, cancel, tt-style `error`, `cli`/`argv` on jobs and
   stages; `backend/tacit/commands.py` renders every command in the CONTRACT grammar (robot verbs too:
   the `robot` card calls it); `GET /api/pipeline` and `GET /api/skills/{id}/pipeline` (robot steps'
   status comes from the `robot` card's overview function: agree the call through the lead, stub it
   until it lands). Land this slice early: `robot` and `ui` build on it.
3. **tt contract** (CONTRACT 5; ttcli.md 4 and D9): `backend/tacit/recipes/default.toml` from
   `deploy/stack.yaml`; `tacit recipes --json`, `tacit status --json`, `tacit up`, `tacit down`,
   `tacit vision build` (port of `models/cohost-vision/build.sh` using `TACIT_TT_MODEL`'s venv);
   board states ready/booting/absent/blocked; parallel start with one row per group on stderr in
   tt's style; failure rollback of only what this run started; provenance in
   `$TACIT_HOME/run/state.json`; the app started detached with `app.json`. Contract tests write
   `tests/contract/recipes.json`, `status_up.json`, `status_down.json` (the `cli` card copies them).
4. **Setup and assets.** `assets.lock.json` (URL, sha256, size, credit) and `tacit setup`: MediaPipe
   models and the two Pexels sample videos (research `tacit-map.md` section 8 has URLs, sizes and
   checksums to record), `samples.json`, resumable, verified, credits shown. The Pixabay clip is
   optional and skipped with a note.
5. **App verbs** (CONTRACT 4): `status`, `skill ingest|list|show`, `jobs`, `logs [--follow]`,
   `cancel`, `run` (skill then robot steps through the API), `open`, `lesson`, `audit`. HTTP clients of
   the running app; progress on stderr; `--json` keeps stdout clean.
6. **People, consent, box** (CONTRACT 2b): `expert` and `consent` on skills, export gate (409), lesson
   `trainee`; `/api/box` devices, host and `served_by`/`serve_command`.
7. **Degraded mode is fast** (tacit-map.md 11.3): skip a model whose health failed recently instead
   of retrying every frame.
8. **On the real box** (when the lead grants a window): `tacit up` reuses the running groups and starts
   the app; `tacit down` leaves reused groups; a cold restart of one group in a window.
9. Docs: `docs/API.md` v2 for your sections; README and `docs/OVERVIEW.md` quick start
   (`tt launch tacit`, and `tacit up` for development).

## Scope

Root `pyproject.toml`, `backend/` except `backend/tacit/robot/`, `tests/contract/`, `deploy/`,
`models/cohost-vision/` (build integration only), `assets.lock.json`, docs named above. Not `sim/`,
not `backend/tacit/robot/` (robot card), not `web/` (ui card). One-line hooks for other cards (for
example including the robot router in `app.py`) are fine; say so in your status.

## Merge gate (per slice, and for the card)

- Backend tests, new CLI tests and contract tests green; sim tests still green.
- `uv build` gives a wheel containing `tacit/_web/index.html`, `tacit/_recipes/default.toml`,
  `tacit/_vision/`; `uv tool install <wheel>` (isolated tool dir) gives `tacit --version` and
  `tacit serve` serving the UI from the package.
- On the real box: `tacit status --json` matches reality; `tacit up` / `down` as in step 8.
- `docs/API.md` v2 updated for your sections.

## Notes

- Your own backend for manual runs: port 18711, `TACIT_HOME` inside your worktree.
- Python env in your worktree: `uv venv --python 3.12 .venv`, then `uv pip install -e 'sim[export]'
  pytest` and `uv pip install -e 'backend[dev]'` (research `tacit-map.md` 9), or the root package
  once step 1 lands. The root `~/tacit/.venv` runs `~/tacit`'s code, not yours.
- The real models are on 127.0.0.1:210xx once the `cli` card hands the stack over. Call them
  read-only; never serve or stop models unless `board.json` names you.
