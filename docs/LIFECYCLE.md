# Start, stop and check TT-Robotics

Three commands bring the reference app's stack up, take it down and say what state it is in. They live under
`demo` (`tt robotics demo …` through tt, `tt-robotics demo …` directly); the old top-level names (`tt-robotics up`,
`down`, `open`, …) still work for one release and say their new name once on stderr. `tt-robotics status` (no
`demo`) is the status of every robotics model on the box, not only the reference app's.

The reference app is an example of what the chips do together (teach a robot by showing it), not a product. Its
models are the stack file `stacks/reference.yaml`, a tt-model deployment file (vision co-host on chip 0, speech
co-host on chip 1, gpt-oss on chip 2); the recipe (`backend/tt_robotics/recipes/default.toml`) keeps what a
deployment file cannot say: the members and their health paths, the status ports, the vision build and the optional
GR00T group on chip 3. Any other stack runs with `tt-robotics serve --stack FILE` and stops with `stop --stack FILE`.
HaMeR (MANO) and VGGT are licensed for non-commercial use only; `up` says so.

| Command | Does | Exit code |
|---|---|---|
| `tt-robotics demo up [--recipe R] [--port N] [--wait S] [--with-optional] [--yes] [--json]` | serves the stack's groups that are not running, waits for them, starts the app | 0 running (or the question answered no), 1 refused or failed, 2 it has gigabytes to download or write and no terminal to ask (`--yes`), 130 Ctrl-C |
| `tt-robotics demo down [--keep-models] [--json]` | stops the app and the groups `up` started; leaves everything else | 0, also when nothing runs |
| `tt-robotics demo status [--json] [--recipe R]` | what each chip serves and whether the app answers; starts and stops nothing | 0, also when nothing runs |
| `tt-robotics demo serve [--port N]` | the app alone, in the foreground (`up` runs it detached) | |
| `tt-robotics demo open [--browser]` | prints the app's address and the `ssh -L` line to reach it from a laptop | |

Other exit codes, for every command: 2 for a usage error, 7 for a feature this install lacks (for example MCAP export
without the `robot` extra).

## `up`

`up` does the following, in order, and stops at the first refusal:

1. **Reads the board**: Docker (which `tt-model-*` containers run on which chips) and each model's health URL. A group
   is `ready`, `booting`, `absent` or `blocked`; a running group is recognised by its container name
   (`tt-model-<manifest name>-<profile>`, or `…-<profile>.<instance>` when `tt-model deploy` started it), whatever
   started it.
2. **Refuses before touching anything** if a required group's chip is held by something else (another bundle, or a
   server answering on a member's port). Exit 1; a card on stderr names the holder and the way out (`tt model ps`).
   An optional group (GR00T) that is blocked is only noted.
3. **Says what the absent groups still need on disk, and asks**: each group's docker image (a bundle tt-model has not
   pulled, the vision co-host's member images docker does not have), the Hugging Face weights its servers read (less
   what the Hugging Face cache holds) and what its first start writes into tt-model's cache (less what is there), from
   the sizes in the recipe's `[groups.disk]`. Each part counts on its own filesystem (docker's, the Hugging Face cache's,
   tt-model's cache's); when one has less free space than it needs, `up` refuses with both numbers (exit 1). Otherwise
   it asks; `--yes` answers for it, and with no terminal or with `--json` it stops with exit 2. No is exit 0, with the
   commands that download each part by hand. Nothing is said or asked when nothing is missing.
4. **Builds the vision group** if it is absent (`tt-robotics demo vision build`, pinned images), **pulls the bundles
   tt-model does not have** (`tt-model pull BUNDLE --with-weights`), then **serves the absent groups with one
   `tt-model deploy up`** on a copy of `stacks/reference.yaml` that holds only them (`run/stacks/reference.up.yaml`; the
   vision group's model is the manifest the build wrote) and reuses the running ones. Each group is recorded in
   `run/state.json` before the deploy starts it. tt-model starts them together and waits until each answers. The
   optional GR00T group is served (with `tt-model serve … --detach`) only with `--with-optional`; it is never waited for.
5. **Waits** for every required group to be ready, up to `--wait` seconds (default 1800).
6. If a group does not come up, tt-model **stops every group that deploy started**, and `up` stops any group this
   run started that still does not answer; groups that were already running stay. The card names the group that
   failed and quotes the first error tt-model wrote to `logs/serve.log`. The app is not started. Exit 1.
7. Runs `tt-robotics demo setup` if the MediaPipe models or sample videos are missing.
8. **Starts the app** detached: `python -m tt_robotics.cli demo serve --port P` on 127.0.0.1, waiting up to 90 s for
   `/api/health` to answer for this home.

**Ctrl-C** (exit 130). From step 4's deploy on, at any step, `up` stops what this run started: each group it recorded,
ready or not (`tt-model deploy down`; `tt-model stop` for an optional one), and the app if it started it. Groups that
were running before are left. Each group leaves `run/state.json` as it stops, so a second Ctrl-C leaves the rest, the
last line names them, and `down` stops them later; otherwise the last line is "Stopped. Nothing this run started is
left running". Before the deploy (at the question, or while pulling) nothing has been served: Ctrl-C says so, and what
was downloaded stays.

**The port.** With `--port N` the app listens on N, and `up` refuses (exit 1, "Port N is in use") if something answers
there; models are left running. Without it the app takes 8710 or the next free port up to 8729. Never beside the app of
another home (v3 D38): if a TT-Robotics app of another home answers on 8710-8729, `up` names it (its version and home)
and uses it instead of starting a second one; `tt-robotics ui --replace` stops that app (the app process only) and starts
this home's. Nothing is ever killed to free a port.

Running `up` again changes nothing: if every required group is ready and the app answers, it prints
`The reference app is already running: <url>` and exits 0.

**Output.** Progress and failure cards go to stderr. With `--json` stdout holds exactly one object:

```json
{"ok": true, "already_running": false, "url": "http://127.0.0.1:8710", "started": ["speech", "llm"], "reused": ["vision"]}
```

`started` is the groups this run served, `reused` the ones it found running. A refusal prints
`{"ok": false, "error": {"cause": ..., "detail": ..., "consequence": ..., "actions": [...]}}` and exits 1.

## `down`

`down` stops what `up` started and nothing else:

- **The app**, only if `up` started it: SIGTERM, a wait of up to 10 s, and SIGKILL only if the process is still there.
  Before it signals, it checks that the pid's command line is this package's and that the app at the recorded address
  answers for this home; otherwise it says `left alone: ...` and does not touch it.
- **The groups `up` started**: with `tt-model deploy down` for the ones its `deploy up` started, `tt-model stop` for
  the optional group. Groups it found running (`reused`) keep running, and a group that was served by hand after `up`
  is named as left running. `--keep-models` stops only the app.

It is idempotent: with nothing to stop it prints `Nothing to stop.` and exits 0. A stale `run/app.json` (a pid that is
gone) is removed without sending any signal. With `--json`:

```json
{"ok": true, "app": "stopped", "stopped": ["speech", "llm"], "left_running": ["vision"], "gone": []}
```

`app` is `"stopped"`, `"not running"`, `"not running (stale app.json removed)"`, `"left running"` (the app was not started by `up`),
`"left alone: ..."` or `null` (nothing recorded).

## `status`

`status --json` always exits 0, also when nothing runs, and every probe times out after 2 s:

```json
{"version": "2.1.0b1", "home": "/home/me/.tt-robotics", "recipe": "default", "ready": true, "degraded": false,
 "docker": true, "app": {"running": true, "pid": 41233, "url": "http://127.0.0.1:8710", "healthy": true,
                         "version": "2.1.0b1", "home": "/home/me/.tt-robotics", "elsewhere": []},
 "groups": [{"name": "vision", "title": "...", "bundle": "...", "state": "ready", "chips": [0], "container": "...",
             "optional": false, "started_by_tt_robotics": false,
             "members": [{"name": "hamer", "key": "hamer", "model": "HaMeR", "url": "...", "ready": true}]}]}
```

`docker` says whether Docker answered. `ready` means every required group is ready and the app answers; `degraded` means an optional group is not ready (the
stack works without it). Each group's `state` is `ready`, `booting`, `absent` or `blocked` (with `blocked_by`).
`app.healthy` needs the app at that address to answer for this home, so another checkout's app on the port does not
count; `app.version` and `app.home` are that app's when it answers. `app.elsewhere` lists the TT-Robotics apps of other
homes answering on 8710-8729 (`url`, `port`, `version`, `home`, `pid`, `this_home`), and the line without `--json` names
the first one when this home's app does not answer. The fixtures `tests/contract/status_up.json`, `status_down.json`,
`status_degraded.json` and `recipes.json` are checked against the real commands by the contract tests (versions
aside); `TT_ROBOTICS_WRITE_FIXTURES=1` rewrites them.

## Where it keeps records

In the home: `~/.tt-robotics` when installed, the repository root in a checkout, and nothing else by default
(`tt robotics home` says which; `TT_ROBOTICS_HOME` overrides it). An old `~/.tacit` is not read;
`tt robotics home migrate` moves it in when nothing runs from it and keeps it as `~/.tacit-backup-<time>`:

| File | Written by | Holds |
|---|---|---|
| `run/app.json` | the app, as it starts; removed when it shuts down | `pid`, `host`, `port`, `url`, `home`, `version`, `started_at`, `log` |
| `run/state.json` | `up` | the recipe and, per group, its container, whether `up` started it, its stack instance (or the `tt-model` target of the optional group); and whether `up` started the app (`pid`, `port`, `url`) |
| `run/stacks/` | `up`, `serve --stack` | the deployment files handed to `tt-model deploy`; per stack, what `serve --stack` started |
| `logs/app.log`, `logs/serve.log` | the app when `up` starts it, and `tt-model deploy` / `serve` / `stop` | the app's output; what the model servers said |

The pipeline verbs find the app through `TT_ROBOTICS_URL`, else `run/app.json`, else `http://127.0.0.1:8710`.

## Settings

| Variable | Meaning |
|---|---|
| `TT_ROBOTICS_HOME` | where the records, logs, build output and (in an install) data live |
| `TT_ROBOTICS_HOST`, `TT_ROBOTICS_PORT` | where `serve` listens; `up` passes `--port` instead |
| `TT_ROBOTICS_URL` | the app the verbs talk to |
| `TT_ROBOTICS_TT_MODEL` | the `tt-model` binary `up` uses (set by `tt robotics`; else tt's install `~/.local/share/tenstorrent/bin/tt-model`, else PATH); it must have the co-host runtime and `deploy` |
| `TT_ROBOTICS_FRONTEND=tt` | set by tt-cli: hints then name `tt robotics` commands |

## Calling it from another tool

- Use `--json` and read stdout only: it holds one JSON value and nothing else. Everything a person reads (progress,
  cards, notes) is on stderr.
- `up` may run for minutes (30 to 60 on a box that has never built the vision group), so stream it rather than capture it.
- `status --json` is cheap and never starts anything: use it to decide whether to call `up`.
- The old command `tacit` still runs the same code and prints one deprecation line on stderr (none with `--json` or
  `--version`); see `backend/tt_robotics/_legacy.py`.

## What is tested

`tests/contract/test_stack.py` runs `status`, `up` and `down` against a fake box (board states, parallel start, reuse,
rollback, the app's port, the stop checks) and `tests/contract/test_lifecycle.py` pins what is written above: a chosen
port in the records and in `status`, the JSON on stdout, a stale record, a process that ignores SIGTERM, and the real
app started on a port of its own, recording its pid and port and removing them on SIGTERM. Nothing here runs against
real chips; `docs/TESTING.md` part B does that.
