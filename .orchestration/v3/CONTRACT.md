# v3 contract between cards

The interfaces each card builds against. The owner of a section may extend it (add fields, add endpoints); a change
that breaks a consumer goes through the lead (message `lead`, who updates this file and tells every consumer). Field
names below are the first draft: the owner's implementation and tests become the truth, and the owner updates this
file in its first slice.

## 1. Command line (owner: core)

- Entry: `backend/tt_robotics/cli/__init__.py` (Typer). Each module adds commands with `register(app)`.
- Help panels, in this order: **Run**, **Train**, **Integrate**, **Simulate**, **Adapt**, then `demo` (the
  reference app) and `ui`. A card's module sets `rich_help_panel` to its panel name; core owns the order.
- Registration (v3 D20): `cli/__init__.py` is core's alone. It names every planned module (`run`, `demo`, `policy`,
  `train`, `simulate`, `adapt`) and registers each one that exists (`importlib.util.find_spec`, as `robot.py` is
  today), so policy, train and data never edit it. Until core's layout is on main a card may carry a local 3-line
  block there for its own testing; it is dropped at merge in favour of core's list.
- `backend/tt_robotics/robotics/__init__.py` is created by whichever card lands first with exactly these bytes (the
  two SPDX header lines, a blank line, then `"""The tt robotics experience: the library behind the CLI and
  /api/robotics (v3 CONTRACT 2)."""`), so identical additions merge cleanly; core owns later changes to it.
- Modules: core `cli/run.py` (list, serve, status, stop, logs), `cli/demo.py` (demo group, aliases); policy
  `cli/policy.py` (spec, check, bench); train `cli/train.py` (train), `cli/simulate.py` (sim); data `cli/adapt.py`
  (dataset, finetune). Each module must import nothing heavy at import time (`--version` stays fast).
- Rules kept from v2: progress on stderr; with `--json`, stdout holds exactly one JSON document; exit 0 ok, 1 error,
  2 usage, 7 unsupported (and "not available here" cases, with the reason). A failure ends in a failure card
  (`cli/ui.py`), naming what failed and what to do.
- Every command's `--help` text is what the walkthrough in `docs/robotics/` describes (docs owns the test).
- MODEL arguments accept: an instance name from `tt robotics status`, a Hub id (`changh95/GR00T-N1.6-3B-p150`), or a
  URL (`http://127.0.0.1:21030`). With none: the one robotics policy that runs; several → list them and ask (on a TTY)
  or exit 2 naming them (no TTY / `--json`).

- **The forwarder (owner: cli; v3 D16).** `tt robotics ARGS…` execs `tt-robotics ARGS…` verbatim (`--help`,
  `--version`, `--` included; tt parses nothing; the exit code is tt-robotics'). It sets, unless the user exported a
  value (HF_HOME excepted, which is always tt's): `TT_ROBOTICS_TT_MODEL` = tt's pinned tt-model (installed if
  missing), `TT_ROBOTICS_TT` = absolute path of the running `tt`, `TT_ROBOTICS_FRONTEND=tt`, `HF_HOME` = tt's HF
  cache, `HF_TOKEN` = tt's token if any. TT-Robotics execs `tt serve` and `tt model ps|stop|logs|list` through
  `TT_ROBOTICS_TT`, and tt-model through `TT_ROBOTICS_TT_MODEL`. Run directly (no forwarder): `tt` from PATH;
  tt-model from `TT_ROBOTICS_TT_MODEL`, else tt's install `~/.local/share/tenstorrent/bin/tt-model`, else PATH, and a
  command that needs `deploy` or the cohost kind fails with a card naming what to install when the binary lacks it.

## 2. Library (Python) — the same functions back the CLI and the API

| Module | Owner | Functions (first draft) |
|---|---|---|
| `tt_robotics.robotics.catalog` | core | `list_models(all=False, cached=False) -> list[ModelRow]` |
| `tt_robotics.robotics.running` | core | `running() -> list[RunningModel]`; `resolve(model: str | None) -> RunningModel` (raises `NoPolicy`, `Ambiguous`) |
| `tt_robotics.robotics.serving` | core | `serve_argv(model, **flags) -> list[str]`; `stop(name)`; `logs(name, follow)`; stacks: `stack_up/down/status(path)` |
| `tt_robotics.robotics.policy` | policy | `PolicyClient(base_url)`: `health() info() demo() predict(obs) reset()`; `contract.validate_*`; `spec.describe(info) -> Spec`; `check.run(...) -> CheckResult`; `bench.run(...) -> BenchResult` |
| `tt_robotics.robotics.chips` | train | `holders() -> dict[int, Holder | None]` (containers by tt-model labels, processes by open `/dev/tenstorrent/N`); `claim(chips) -> Claim` (context manager) |
| `tt_robotics.robotics.train` | train | `tasks() -> list[Task]`; `plan(job) -> Plan`; `run(job, on_progress) -> TrainResult` |
| `tt_robotics.robotics.sim` | train | `run_policy_loop(model, …) -> SimResult`; `play(checkpoint, …) -> SimResult` |
| `tt_robotics.robotics.data` | data | `validate(path, spec) -> ValidationReport`; `convert(src, dst, to)`; `finetune.backends()` |

Shapes (JSON as the API returns them; dataclasses in Python):

```jsonc
// ModelRow (list)
{"id": "changh95/GR00T-N1.6-3B-p150", "name": "GR00T N1.6 3B", "role": "policy",     // "policy" | "perception"
 "hardware": ["p150"], "runs_here": true, "cached": false, "verified": false,          // verified = tt's catalog says so
 "source": "community", "size_gb": 7.1, "command": "tt robotics serve changh95/GR00T-N1.6-3B-p150"}
// RunningModel (status) — one per model; a co-host member is its own row
{"name": "gr00t", "model": "changh95/GR00T-N1.7-3B-p150", "role": "policy", "group": null,
 "chips": [3], "endpoint": "http://127.0.0.1:21030", "health": "ready",               // ready | busy | starting | down
 "uptime_s": 5400, "container": "tt-model-gr00t-n1.7-3b-p150-default", "stack": null,   // stack = deployment name, if any
 "started_by": "tt-robotics",                                                           // or "tt", "other"
 "commands": {"logs": "tt robotics logs gr00t", "stop": "tt robotics stop gr00t"}}
// Spec (spec --json): read from /info, never per-model code
{"model": "...", "embodiment": "...", "contract": "full",                              // "full" | "reduced" (adapter)
 "cameras": [{"name": "exterior_image_1_left", "frames": 2, "spacing_s": 1.0, "sizes": [[320, 180]]}],
 "state": [{"name": "joint_position", "width": 7, "convention": "rad"}],
 "instruction": {"max_words": 30}, "actions": [{"name": "joint_position", "width": 7, "units": "rad"}],
 "horizon": 40, "notes": []}
// CheckResult (check --json)
{"ok": true, "request": "demo", "shape_ok": true, "finite": true, "matches_expected": true, "max_abs_err": 0.0,
 "errors": [{"field": "images.wrist_image_left", "problem": "missing camera", "expected": "...", "got": "..."}],
 "timing_ms": {"client": 71.2, "server": 63.0, "device": 58.1}, "curl": "curl -sS ..."}
// BenchResult (bench --json)
{"model": "...", "rate_hz": 5, "n": 100, "load": false,
 "latency_ms": {"client": {"p50": 0, "p95": 0, "max": 0}, "server": {...}, "device": {...}},
 "horizon": 40, "control": {"requery_hz": 0, "supported_control_hz": 0, "explain": "..."}, "loaded": null}
// Holder (chips)
{"chip": 3, "kind": "container", "name": "tt-model-gr00t-…", "pid": null, "since": "…", "ours": true}
// TrainRun (train --json and the API)
{"id": "tr_…", "task": "g1-walk", "backend": "tt_rsl_rl", "chips": [3], "state": "running",
 "iteration": 120, "iterations": 1500, "reward": 12.4, "elapsed_s": 300, "checkpoint": "…/model_100.pt",
 "job": {"kind": "train", "inputs": {"task": "g1-walk", "config": {}}, "target": "local", "outputs": {"checkpoint": "…"}}}
```

## 3. HTTP API for the web UI (prefix `/api/robotics`)

Instant reads return data; actions return `{"job": Job}` with `job.cli` = the exact `tt robotics …` command, its log
streamed through the existing `/api/jobs/{id}/log?after=` and `/ws/jobs/{id}`, and `job.result` = the command's
`--json` output. Owner of the generic runner (`jobs.run_command(argv, kind)`): core. Owner of each endpoint: the
card that owns the command.

| Method, path | Owner | Body / query → result |
|---|---|---|
| GET `/models?all=&cached=` | core | `{models: [ModelRow]}` |
| GET `/status` | core | `{models: [RunningModel], app: {...}}` |
| POST `/serve` | core | `{model?, stack?, yes?, offline?}` → `{job}` |
| POST `/stop` | core | `{name?, stack?}` → `{job}` |
| GET `/logs/{name}?tail=` | core | `{lines: [...]}` (follow through a job: POST `/logs/{name}/follow` → `{job}`) |
| POST `/demo/{up,down}`, GET `/demo/status` | core | `{job}` / the `demo status --json` shape |
| GET `/spec?model=` | policy | `Spec` |
| POST `/check` | policy | `{model?, observation?}` → `{job}` (result `CheckResult`) |
| POST `/bench` | policy | `{model?, rate_hz?, n?, load?}` → `{job}` (result `BenchResult`) |
| GET `/chips` | train | `{chips: [{id, holder: Holder | null, temp_c, …}]}` |
| GET `/train/tasks`, GET `/train/runs`, POST `/train` | train | `{tasks}`, `{runs}`, `{task, chips?, take_chips?, iterations?, …}` → `{job}` |
| POST `/sim` | train | `{model? | checkpoint?, episodes?, task_check?}` → `{job}` (result `SimResult`, with a video artifact) |
| POST `/dataset/validate`, `/dataset/convert`, `/finetune` | data | → `{job}` |

Every response that maps to a command carries `command` (or `job.cli`) rendered by `commands.py`.

## 4. Stack files (owner: core)

tt-model deployment YAML, unchanged (`deployment:` and `instances: [{name, model, profile, chips, port, args}]`;
tt-model rejects unknown keys). Shipped in `stacks/`: `reference.yaml` (the reference app's stack) and
`gr00t-perception.yaml` (a policy plus perception models, no language model hard-coded). Read by `serve --stack`,
`stop --stack`, `demo up/down`, and by `train --take-chips` to restore what it stopped.

## 5. Policy-server contract (owner: policy)

`docs/POLICY-SERVER.md` and `schemas/policy-server/*.schema.json`; recorded responses for each bundle in
`tests/fixtures/policy/<bundle>/{health,info,demo,predict}.json`. Consumers: spec, check, bench (policy), sim (train),
dataset validate (data), the UI.

## 6. Training job file (owner: train)

`{"kind": "train", "inputs": {"task": …, "config": {…}}, "target": "local", "outputs": {"checkpoint": …}}` — what
`train --job FILE` reads and `train --json` echoes, so a job can later be sent elsewhere unchanged.

## 7. Test isolation on the shared box

Unit and integration tests use scratch homes (`TT_ROBOTICS_HOME=$(mktemp -d)`) and fakes (`tests/contract/fakebox.py`,
a fake `tt`, a fake `tt-model`, recorded policy fixtures). Real-stack runs use the default home only by the card that
owns the chips involved. App ports for a card's own scratch app: core 8710 (the demo), policy 8720, train 8730,
ui 8740, data 8750, qa 8760, docs 8770, lead 8780. Policy servers started for tests: 21040-21049 (policy),
21050-21059 (train).
