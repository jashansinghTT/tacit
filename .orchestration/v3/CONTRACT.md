# v3 contract between cards

The interfaces each card builds against. The owner of a section may extend it (add fields, add endpoints); a change
that breaks a consumer goes through the lead (message `lead`, who updates this file and tells every consumer). Field
names below are the first draft: the owner's implementation and tests become the truth, and the owner updates this
file in its first slice.

## 1. Command line (owner: core)

- Entry: `backend/tt_robotics/cli/__init__.py` (Typer). Each module adds commands with `register(app)`.
- Help panels, in this order: **Run**, **Train**, **Integrate**, **Simulate**, **Adapt**, then **Reference app**
  (`demo`, `ui`, `home`). A card's module sets `rich_help_panel` to its panel name, exactly one of those strings; core owns
  the order (built, core slice 1): `cli.OrderedGroup` sorts by `PANELS`, then by the verb order `ORDER` (`list serve
  status stop logs train spec check bench sim dataset finetune demo ui home`), because Typer lists commands before groups
  whatever order they were registered in. A verb not in `ORDER` goes last in its panel.
- `demo` (built): the reference app's verbs, `demo up|down|status|serve|setup|open|recipes|vision`, `demo skill|run|
  audit|lesson|jobs|cancel`, `demo task|dataset|train|eval|export|deploy|sim` (`demo sim` is the old env bridge,
  `sim serve|check`). `demo status --json` keeps the v2 shape (`docs/LIFECYCLE.md`). The old top-level names
  `_legacy.OLD_VERBS` (`up down open setup recipes vision skill lesson audit run jobs cancel task eval export
  deploy`) are hidden aliases for one release: one stderr line (`tt-robotics: \`up\` is now \`tt-robotics demo up\`…`),
  none with `--json`. `serve status dataset train sim` (`_legacy.TAKEN`) are robotics verbs now; only the deprecated
  `tacit` command still maps them to `demo`. A job's log is the top-level `logs JOB` (every job), so there is no
  `demo logs`. `ui` starts the app in this home if no app answers (recorded in `run/state.json`, so `demo down`
  stops it) and prints its URL; `--json` → `{ok, url, started, pid, home, this_home}` (+ `version` for another home's).
- One home (round 2, D38, D44; built on v3/core 9ff6f1c, 47825b0): `~/.tt-robotics` (or `TT_ROBOTICS_HOME`) is the
  only default home; an old `~/.tacit` is not read, and state-reading commands say once a day that `home migrate`
  moves it in. `home [--json]` → `{home, data, legacy (path | null), apps: [{url, port, version, home, pid,
  this_home}]}`. `home migrate [--from DIR] [--dry-run] [--json]` → `{ok, source, target, moved, backup (path | null),
  dry_run, files, bytes, same, conflicts: [rel paths kept as the home has them], database: {source, copied | target +
  added: {table: rows} + left_out}}`; refused (exit 1, `Failure`) while anything runs from the source (its app, a
  TT-Robotics process whose environment names it, and for a move a container serving a file under it), exit 2 in a
  checkout unless `TT_ROBOTICS_HOME` names the target. Nothing is deleted: `~/.tacit` becomes
  `~/.tacit-backup-<UTC time>`; `--from DIR` leaves DIR. `status`, `demo status`, `ui` and `demo up` find a
  TT-Robotics app of another home on 8710-8729 by its `/api/health` (`home`), name its version and home, and never
  start a second app beside it; `ui --replace` stops only such an app process (never a model, nothing else on those
  ports) and starts this home's.
- Hints and rendered commands (built): `commands.render(verb)` = `tt robotics demo <verb> …` (the reference app's
  verbs; `GRAMMAR` keys unchanged), `commands.render_robotics(verb)` = `tt robotics <verb> …`, `commands.logs(job)` =
  `tt robotics logs JOB --follow`; in the CLI `client.tt(cmd)` / `client.demo(cmd)` and `common.prog()` print
  `tt robotics …` under `TT_ROBOTICS_FRONTEND=tt`, else `tt-robotics …`. `web/src/lib/mock/commands.ts` mirrors it
  (`render`, `renderRobotics`, `renderTt`, `logsCommand`, `cancelCommand`).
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
| `tt_robotics.robotics.catalog` | core | built: `list_models(all=False, cached=False, refresh=False) -> Listing` (`.models: list[ModelRow]`, `.to_dict()` = the `list --json` / API shape); `device_config() -> str \| None` (this box's tt device config from sysfs, `p300x2` here; `TT_ROBOTICS_HW` overrides; never runs tt-smi, v3 D17) |
| `tt_robotics.robotics.tools` | core | built: `tt()` = `TT_ROBOTICS_TT`, else PATH (v3 D16) |
| `tt_robotics.robotics.running` | core | built (core slice 3): `running(probe=True) -> list[RunningModel]` (from `tt model ps --json --no-probe` + docker's containers; co-host members from the co-host's status endpoint); `resolve(name, rows=None) -> list[RunningModel]` (an instance or co-host name, a bundle id, an endpoint URL or a container; raises `NotRunning`); `free_chips(rows) -> list[int]` (sysfs); `judge(...)` the health rule. Picking "the one policy that runs" for a MODEL-less verb is policy's (`resolve` gives the rows). |
| `tt_robotics.robotics.serving` | core | built: `serve_argv(model, device_id=, port=, profile=, yes=, dry_run=, detach=, offline=, json=, extra=) -> list[str]` (`tt serve …`); `role_of(model) -> "policy"\|"perception"\|None` (kept catalog copy, no tt call); `running_container(model, container=None)`. Stop and logs are the CLI's (`tt model stop\|logs`, a tail via `docker logs`). Stacks: step 6. |
| `tt_robotics.robotics.policy` | policy | built (policy slice 1): `client.connect(url=None, recorded=None, record=None) -> PolicyClient` (`health() info() demo() predict(body) -> Reply reset() wire(body)`; `.contract` "full", or "reduced" for the X-VLA adapter); `client.target(model) -> url` (URL as is; None -> the one running row with role policy; else core's `running.resolve`, preferring role policy; raises `NoPolicy`, `Ambiguous(names)`, `NoTarget`); `contract.validate(kind, doc) -> [FieldError]`, `contract.parse(kind, doc)`, `contract.validate_observation(body, inputs) -> [FieldError]`; `spec.describe(info, url, contract) -> Spec`; `check.run(client, observation=None) -> CheckResult`; `bench.run(client, n, rate_hz, warmup, observation, execute, control_hz, load=Load|None) -> BenchResult`; `load.Load(cpu=None, perception=True)` |
| `tt_robotics.robotics.chips` | train | built (train): `chip_ids()`; `holders(watchers=None, include_claims=True) -> dict[int, Holder \| None]` from the driver's `/proc/driver/tenstorrent/N/pids` (every user's processes; a container's by its cgroup), containers given a chip (`--device` or tt-model's devices label) and TT-Robotics claims; telemetry readers are watchers, not holders; what cannot be seen is held by `unknown`; never opens a node (v3 D17); `free()`; `facts(chip)` (sysfs: card, firmware, temp_c, power_w); `board()` (the `/chips` shape); `claim(chips, label, allow=()) -> Claim` (box-wide flock per chip in /tmp, then a look; raises `ChipBusy(busy)` naming holders, `NoSuchChip`) |
| `tt_robotics.robotics.train` | train | built (train): `tasks() -> list[Task]`; `task(name)`; `job_from_options(task, **config)`, `read_job(path)`; `plan(job, out=None) -> Plan` (task defaults, backend `tt`\|`cpu`, chips: the asked ones or the first free one; with `take_chips`, chips held by models tt serves are allowed; raises `Failure` with exit codes 2/7); `run(plan, ui, on_event, on_stop) -> TrainRun` (installs what it needs, claims the chips for the run, with `take_chips` stops the models on them just before the trainer starts and serves them again before the claim ends, follows `driver.py`'s events); `runs(limit) -> [TrainRun]`; `tool.ensure(components, ui)`, `tool.status()` (components `base`, `tt`, `sim`); `take.plan(chips) -> [Model]` (refuses, before anything stops, a chip held by anything tt does not serve, and a stack instance that could not come back as it ran: a locally built co-host needs a build of the image that ran, in any home, `stacks.render(..., images=)`), `take.pending() -> [TakeRecord]`, `take.restore_pending(ui)` (`train --restore`) |
| `tt_robotics.robotics.sim` | train | built (train): `resolve_checkpoint(ref, task=None)` (a run id, a run dir or a `.pt`); `play(ref, ui, task_name=None, episodes=None, seed=0, video=True, out=None) -> SimResult`; `run_policy_loop(model, ui, *, episodes=1, seed=0, seconds=None, task_check=False, requery=None, asynchronous=True, video=True, out=None) -> SimResult` (a served policy on the contract in the closed loop; refuses with exit 7 what the scene cannot give, from `/info` alone). The loop itself is `sim/tt_robotics_sim/gr00t.py`: `ContractController(env, inputs, predict, …)`, `served_episode(program, inputs, predict, …)`, `problems(inputs)` |
| `tt_robotics.robotics.data` | data | built (data slice 1): `read.read(path) -> Dataset` (LeRobot v3.0/v2.1, with GR00T's `meta/modality.json`; ROS 2 MCAP: a file, a rosbag2 dir, a dir of episodes; raises `NotADataset`, `Unsupported` (ROS 1, rosbag2 sqlite3; `.next_step`)); `validate.load_spec(path) -> (Info, policy, notes)` (a recording dir, an /info JSON, `spec --json` output); `validate.validate(ds, info, policy, maps) -> ValidationReport` (one /predict body from the dataset's first step through `contract.validate_observation`, plus action groups and fps; no per-model code); `validate.parse_maps(["FIELD=KEY[a:b]"])`; `convert.convert(src, dst, to, maps, task, fps) -> ConvertResult` (`to`: `lerobot`, `lerobot-v21`, `mcap`); `finetune.plan(job) -> Plan`, `finetune.run(plan) -> FinetuneRun` (claims with `chips.claim`), `finetune.backends()`, `finetune.BACKENDS` (empty: exit 7, v3 D10) |

Shapes (JSON as the API returns them; dataclasses in Python):

```jsonc
// list --json and GET /models (built, core slice 1): {"models": [ModelRow], "catalog": {...}}
// ModelRow: one per model id (tt's Hub and local rows merged: cached/verified if either copy is)
{"id": "changh95/GR00T-N1.6-3B-p150", "name": "GR00T N1.6 3B", "role": "policy",     // "policy" | "perception"
 "hardware": ["p150"], "runs_here": true, "cached": false, "verified": true,           // verified = tt's catalog says so
 "source": "HuggingFace", "size_gb": null, "command": "tt robotics serve changh95/GR00T-N1.6-3B-p150"}
// catalog: where and when the rows were read; stale = tt failed now and these rows are from fetched_at
{"device": "p300x2", "command": "tt model list --include-unverified --json --hw p300x2", "fetched_at": 1797000000.0,
 "age_s": 12.0, "stale": false, "error": null, "filter": "pipeline_tag"}               // or "known ids" (older tt)
// status --json and GET /status (built, core slice 3): {"models": [RunningModel], "app": {running, url, version,
//   home, this_home, command}, "free_chips": [3], "command": "tt robotics status"}
//   app (round 2, D38): the app a person reaches: this home's, else another home's TT-Robotics app answering on
//   8710-8729 (running true, this_home false, command = "tt robotics ui --replace"); demo status --json's app keeps
//   the v2 keys {running, pid, url, healthy} (this home's) and adds version, home and elsewhere: [{url, port,
//   version, home, pid, this_home}]
// RunningModel — one per model; a co-host member is its own row (name = member, group = its co-host's instance name)
{"name": "xvla-base-p150", "model": "changh95/xvla-base-p150", "role": "policy", "group": null,   // role: policy | perception | null
 "chips": [3], "endpoint": "http://127.0.0.1:21030", "health": "ready",               // ready | busy | starting | down
 "why": "answers",                                                                      // what the health rests on
 "uptime_s": 260, "container": "tt-model-xvla-base-p150-default", "stack": null,       // the reference stack's groups: "reference"
 "started_by": "tt",                                                                    // tt-robotics (demo up) | tt | other
 "bundle": "changh95/xvla-base-p150",                                                   // the bundle its container serves
 "commands": {"logs": "tt robotics logs xvla-base-p150", "stop": "tt robotics stop xvla-base-p150"}}
// bundle (core 53a21ab): tt's bundle id for the row's container, the same for every member of a co-host (Whisper's
// row: model "Whisper large-v3", bundle "jashansinghTT/cohost-speech-blackhole"), so the catalog can say a co-host
// bundle is running instead of offering Serve. "" only for a row built outside running().
// Instance names: a co-host member's name (hamer), the reference stack's group (vision, speech, llm, gr00t), else
// tt-model's name for the container (its org.tenstorrent.tt-model label). A member's commands name its co-host.
// Health: ready = answers (and the co-host says ready); busy = a co-host member holding the chip (device_owner) or a
// check timed out from a model that answered in the last 120 s (run/health.json); starting = not answered since its
// container started, up to 1 h; down = anything else.
// Spec (spec --json; built, policy slice 1, documented in docs/POLICY-SERVER.md): read from /info, never per-model code
{"model": "NVIDIA Isaac GR00T N1.7-3B", "name": "GR00T-N1.7-3B-p150", "url": "http://127.0.0.1:21030",
 "contract": "full", "embodiment": "...",                                               // "full" | "reduced" (adapter)
 "cameras": [{"name": "exterior_image_1_left", "frames": 2, "offsets_steps": [-15, 0], "spacing_s": null,
              "size": "landscape, width/height 1.686-1.814 (16:9), sides 64-4096 px", "canonical_wh": [320, 180]}],
 "state": [{"name": "joint_position", "width": 7, "units": null, "steps": 1}],
 "instruction": {"max_chars": 2000, "token_budget": 51},
 "actions": [{"name": "joint_position", "width": 7, "units": null, "steps": null}],
 "horizon": 40, "fps": null, "chunk_s": null, "notes": ["actions: ..."]}              // GET /spec adds "command"
// CheckResult (check --json; exit 0 iff ok)
{"ok": true, "url": "...", "model": "...", "contract": "full", "request": "demo", "sent": true,
 "shape_ok": true, "finite": true, "matches_expected": true, "pcc": 0.99998, "pcc_min": 0.999, "max_abs_err": 0.012,
 "horizon": 40, "actions": {"joint_position": [40, 7]},
 "errors": [{"field": "images.wrist_image_left", "problem": "missing camera", "expected": "...", "got": "..."}],
 "timing_ms": {"client": 71.2, "server": 63.0, "device": 58.1}, "curl": "curl -sS ... --data-binary @FILE",
 "payload": "FILE", "notes": []}       // ok false: also "error" (a failure card listing each field), exit 1
// BenchResult (bench --json)
{"model": "...", "url": "...", "contract": "full", "n": 100, "rate_hz": null, "achieved_hz": 10.6, "errors": 0,
 "latency_ms": {"client": {"p50": 0, "p95": 0, "max": 0, "mean": 0, "n": 100}, "server": {...}, "device": {...} | null},
 "horizon": 40, "control": {"latency_ms": 94.0, "horizon": 40, "execute": 40, "requery_hz": 10.6,
   "supported_control_hz": 425.5, "at_hz": {"control_hz": 15, "chunk_s": 2.667, "stale_actions": 2,
   "fresh_actions": 38, "keeps_up": true, "blocking_hz": 14.5} | null, "explain": "..."},
 "load": false, "loaded": null,       // --load: {latency_ms, errors, achieved_hz, n (completed), stopped_early, rate_hz, control, load: {cpu_processes (default half the cores), cores, perception: {requests, per_s, not_answering}, loadavg_1m_before, loadavg_1m, seconds}}; the loaded run stops at --load-seconds (60)
 "notes": []}
// Holder (chips): kind "model" (a tt-model container) | "container" | "process" | "claim" (ours: true) | "unknown"
{"chip": 0, "kind": "model", "name": "tt-model-cohost-vision-p150", "pid": 4180684, "since": "2026-12-10T02:22:15Z",
 "ours": false, "model": "cohost-vision"}
// GET /chips: one per chip
{"id": 3, "free": true, "holder": null, "watchers": ["tt_telemetry_server"], "card": "p300c", "firmware": "19.17.1.0",
 "temp_c": 46.0, "power_w": 31.0}
// TrainRun (train --json, run.json in the run directory, GET /train/runs); state: starting | running | done | stopped
// (Ctrl-C: after the iteration, with a checkpoint) | interrupted (a second Ctrl-C) | failed (error filled)
{"id": "tr_20261210-181611-cartpole", "task": "cartpole", "framework": "tt_rsl_rl", "commit": "69b06dc",
 "backend": "cpu", "chips": [], "mesh": null, "where": "the CPU (upstream rsl_rl PPO, 8 threads)",   // tt: "1 Blackhole chip (3; tt_rsl_rl TTPPO, mesh 1x1)"
                                                     // mesh: what the chips' descriptor declares (2 of a p300c: 1x2, 4 of a QuietBox 2: 2x2)
 "state": "done", "iteration": 100, "iterations": 100, "reward": 500.0, "episode_length": 500.0, "elapsed_s": 21.2,
 "checkpoint": "…/model_99.pt", "num_envs": 1024, "num_steps": 24, "seed": 0, "dir": "…/data/train/tr_…", "log": "…/train.log",
 "started_at": "…Z", "finished_at": "…Z", "pid": null, "container": null,           // tt: the trainer container's name
 "machine": {"cpus": 16, "load_1m_start": 3.1, "load_1m_end": 3.4},                   // what else ran: the CPU side shares the box
 "error": null,                                                                        // {exit_code, type, message, evidence}
 "taken": null,     // train --take-chips: [{"name": "changh95/xvla-base-p150", "chips": [2], "port": 20000, "state": "restored", "error": null}]
                    // state: running (not stopped) | stopped | restored | failed (not served again: train --restore)
 "job": {"kind": "train", "inputs": {"task": "cartpole", "config": {"backend": "cpu"}}, "target": "local",
         "outputs": {"checkpoint": "…/model_99.pt"}}}
// TakeRecord (DATA/train/take-chips/<run id>.json, written before anything stops; train --restore --json: {ok, restored, records, pending});
// train --restore serves again every model whose chips are free and leaves the others failed, "error" naming the chip's holder
{"run": "tr_…", "pid": 4242, "pid_since": "…Z", "chips": [1, 2], "at": "…Z", "state": "taking|taken|restoring|restored|failed",
 "models": [{"name": "jashansinghTT/cohost-speech-blackhole", "target": "…", "container": "tt-model-…", "chips": [1], "port": 21010,
             "profile": "p150", "stack": "…/stacks/reference.yaml", "instance": "speech",   // null, null: served again with `tt serve`
             "image": "tt-model/cohost-speech-blackhole:…",   // what it ran; a local package (vision) comes back only as that build
             "state": "restored", "error": null, "commands": {"stop": "tt model stop …", "restore": "tt robotics serve --stack reference"}}]}
// Task (train --list --json: {tasks, tool}; GET /train/tasks)
{"name": "cartpole", "title": "Cart-pole", "env": "cartpole", "about": "…", "num_envs": 1024, "num_steps": 24,
 "iterations": 100, "save_every": 25, "needs": ["base"], "reference": "return 500 (the maximum); …"}
// ValidationReport (dataset validate --json; exit 0 iff ok; exit 1 adds "error", a failure card listing every field)
{"ok": false, "command": "tt robotics dataset validate PATH --spec DIR",
 "dataset": {"path": "…", "summary": "LeRobot v2.1: 1 episode, 16 frames, 15 fps", "format": "lerobot",   // lerobot | ros2
             "version": "v2.1", "episodes": 1, "frames": 16, "fps": 15.0, "layout": "feature names",   // | meta/modality.json | topic names
             "cameras": [Stream], "state": [Stream], "actions": [Stream],
             "tasks": {"count": 1, "examples": ["pick up the block"], "longest_chars": 17}, "problems": [], "ignored": [],
             "bookkeeping": [],    // what LeRobot's loader also wants (stats, totals): a note, not a misfit (data slice 2)
             "notes": []},         // what the reader could not look at (a video it cannot decode)
 "policy": {"model": "NVIDIA Isaac GR00T N1.7-3B", "name": "GR00T-N1.7-3B-p150", "url": "http://…" | "recorded:DIR" | "file:F",
            "contract": "full", "takes": "2 cameras (2 frames each at steps [-15, 0]; …), 3 state groups and an instruction; returns 3 action groups x 40 steps"},
 "fields": [{"field": "images.exterior_image_1_left", "ok": false, "expected": "2 frames at steps [-15, 0]; width/height 1.686-1.814, sides 64-4096 px",
             "found": "observation.images.exterior_image_1_left: 96x72 image", "source": "observation.images.exterior_image_1_left",
             "paired": "name"}],                                                     // one per policy field, then instruction (and fps); paired: name | only one | --map | null
 "errors": [{"field": "images.wrist_image_left", "problem": "missing camera", "expected": "2 frame(s)",
             "got": "nothing named wrist_image_left (the dataset's cameras: …)"}],   // policy's FieldError; also field "dataset" (layout) and "fps"
 "unused": ["observation.images.top"], "notes": ["…"],   // only notes about the dataset (not the policy's own)
 "suggest": ["images.wrist_image_left=observation.images.wrist_left"]}   // --map pairs by the closest unused name; never applied
// Stream: {"key": "observation.state.joint_position" | "/joint_states", "kind": "camera|state|action", "name": "joint_position",
//          "width": 7, "height": null, "start": null, "end": null, "encoding": "image|video|sensor_msgs/msg/CompressedImage|…" | null,
//          "fps": 15.0, "source": "/joint_states[0:7]"}
// ConvertResult (dataset convert --json): src and dst are Dataset documents (dst read back after writing)
{"ok": true, "to": "lerobot", "src": {…}, "dst": {…}, "episodes": 1, "frames": 16, "dropped": 0, "problems": [],
 "names": {"/observation/state/joint_position": "observation.state.joint_position"}, "elapsed_s": 0.4, "notes": [],
 "command": "tt robotics dataset convert SRC DST --to lerobot", "next": "tt robotics dataset validate DST --model MODEL"}
// finetune --list --json and GET /finetune: {"families": [Family], "why_not": "…"}; GET adds "command"
{"name": "GR00T N1.x", "models": ["changh95/GR00T-N1.5-3B-p150", …], "params_b": 3.0, "needs": "About 3B parameters: …",
 "meanwhile": "…", "available": false, "backend": null, "framework": null, "why_not": "No framework fine-tunes …"}
// finetune --json: exit 7 today {"ok": false, "error": {…}, "job": {finetune job}, "family": Family | null};
// with a backend: {"ok": true, "model", "dataset", "backend", "chips", "state": "done|failed|stopped", "checkpoint", "job", "error", "notes"}
// SimResult of a checkpoint (sim --checkpoint --json; result.json in DATA/sim/<id>/)
{"id": "sim_…", "kind": "checkpoint", "task": "cartpole", "checkpoint": "…/model_99.pt", "run": "tr_…", "trained_on": "…",
 "where": "the CPU: the policy with torch, in tt_rsl_rl's cartpole environment", "episodes": 64, "seed": 0,
 "state": "done", "metrics": {"episodes": 64, "mean_return": 500.0, …}, "check": {"rule": "…", "passed": 64, "of": 64} | null,
 "video": "…/cartpole.mp4" | null, "video_url": "/api/robotics/sim/sim_…/video" | null,          // a path on the box; the URL
 "dir": "…", "log": "…/sim.log", "elapsed_s": 9.1, "error": null}
// SimResult of a served policy (sim MODEL --json; result.json in DATA/sim/<id>/): a smoke test unless --task-check
{"id": "sim_…-reference", "kind": "policy", "model": "reference", "policy": "…", "endpoint": "http://127.0.0.1:21053",
 "device": "cpu", "contract": "full", "program": [{"op": "pick", "object": "bracket"}, …], "where": "…", "smoke_test": true,
 "episodes": 1, "seed": 0, "state": "done|failed",
 "metrics": {"episodes": 1, "steps": 540, "queries": 108, "failed_queries": 0, "holds": 0},   // numbers only, as a checkpoint's
 "runs": [{"seed": 0, "steps": 540, "of": 540, "seconds": 18.0, "wall_s": 3.4, "error": null, "queries": 108,
           "answered": 108, "failed": 0, "holds": 0, "stale": 0, "pipelined": 161,
           "latency_ms": {"client": {"p50": 1.8, "p95": 2.3, "max": 2.7}, "server": {…}, "device": {…}},
           "success": true, "tasks": {"done": 1, "of": 1}}],   // one per episode; success, tasks: with --task-check only
 "check": {"rule": "the program's tasks are done: every object in its target at the end", "passed": 1, "of": 1} | null,
 "video": "…/….mp4" | null, "video_url": "/api/robotics/sim/sim_…/video" | null, "dir": "…", "log": null,
 "elapsed_s": 44.0, "error": null, "notes": ["A smoke test: …"]}
```

## 3. HTTP API for the web UI (prefix `/api/robotics`)

Routers (built, core slice 1): a card puts its endpoints in its own module, `tt_robotics/robotics/<name>_api.py` or
`tt_robotics/robotics/<package>/api.py`, with `router = APIRouter(prefix="/api/robotics")`; `robotics.api.routers()`
finds them and app.py includes them all, so no card edits app.py for its endpoints. (FastAPI 0.165 keeps included
routers as `_IncludedRouter`: test a route through `app.openapi()["paths"]` or a request, not `app.routes`.)

Instant reads return data; actions return `{"job": Job}` with `job.cli` = the exact `tt robotics …` command, its log
streamed through the existing `/api/jobs/{id}/log?after=` and `/ws/jobs/{id}`, and `job.result` = the command's
`--json` output. Owner of the generic runner (`jobs.run_command(argv, kind) -> Job`, built in slice 2: argv as
`commands.render_robotics(..., json=True)` makes it; `job.cli` is it without `--json`; it runs this install's CLI with
`--json`, stderr lines are the job log, stdout JSON the result, a non-zero exit the command's own failure card; cancel
= SIGTERM then SIGKILL to its process group; callable from sync endpoints): core. Owner of each endpoint: the
card that owns the command.

| Method, path | Owner | Body / query → result |
|---|---|---|
| GET `/models?all=&cached=&refresh=` | core | built: `{models: [ModelRow], catalog}` as `list --json`; 502 `catalog_unavailable` (`detail.next_step` = the tt command) when tt fails and no earlier copy exists |
| GET `/status` | core | built: the `status --json` document above (rows carry `bundle`); 502 `status_unavailable` when tt cannot be read |
| POST `/serve` | core | built (slice 2): `{model, yes?, offline?, device_id?, port?, profile?}` → `{job, command}` (kind `serve`; result `{ok, name, model, chips, endpoint, container, ready, command, tt}`); 409 `confirm_required` (`detail.risks`, `detail.next_step` = the `--yes` command); 409 `already_running` (`detail.container`, `detail.chips`); 404 `not_found` (not in `list`); 400 without a model; `{stack, dry_run?}` instead of a model (core slice 4; `dry_run` and 400 for one-model fields with a stack: 7842435) → `{job, command}` running `tt robotics serve --stack NAME --json`; 400 `bad_request` for both, 404 `not_found` for an unknown stack |
| POST `/stop` | core | built: `{name}` → `{job, command}` (kind `stop`, runs `tt robotics stop NAME --json`); 404 `not_found`; 400 `cohost_member` (`detail.group`, `detail.next_step` = stop the co-host); `{stack}` instead (core slice 4) → `{job, command}` running `tt robotics stop --stack NAME --json`; 400 `bad_request` for both, 404 `not_found` for an unknown stack |
| GET `/logs/{name}?tail=200` | core | built: `{name, lines, command, code}` (the container's last lines; a member's are its co-host's; `command` = `tt robotics logs NAME --follow`); 404 `not_found`. No follow job (poll this). |
| POST `/demo/{up,down}`, GET `/demo/status` | core | `{job}` / the `demo status --json` shape |
| GET `/spec?model=` | policy | built (`robotics/policy/api.py`): `Spec` + `command`; 404 `no_policy`, 409 `ambiguous`, 502 `unreachable` / `not_on_contract`, 503 `starting` (`error.detail.next_step`) |
| POST `/check` | policy | built: `{model?, observation?}` → `{job}` running `tt robotics check [MODEL] [--observation FILE] --json` (result `CheckResult`); needs core's `jobs.run_command(argv, kind)` (501 without it) |
| POST `/bench` | policy | built: `{model?, n?, rate_hz?, execute?, control_hz?, load?, observation?}` → `{job}` running `tt robotics bench … --json` (result `BenchResult`) |
| GET `/chips` | train | built (`robotics/chips_api.py`): `{chips: [{id, free, holder: Holder \| null, watchers, card, firmware, temp_c, power_w}]}` |
| GET `/train/tasks`, GET `/train/runs`, GET `/train/runs/{id}/metrics`, POST `/train` | train | built (`robotics/train/api.py`): `{tasks: [Task], tool}`; `{runs: [TrainRun]}`; `{rows: [{iteration (from 1), wall_s, reward, episode_length}]}` from the run's metrics.csv (rows before any episode ended have no reward and are left out; 404 for an unknown run); POST `/train` `{task, backend?, chips?, iterations?, envs?, seed?, env?}` → `{job}` running `tt robotics train TASK … --json` (the planned chips written into it; 400 bad request, 409 `chips_busy`, 501 unsupported, checked before a job) |
| POST `/sim`, GET `/sim/{id}/video` | train | built (`robotics/sim/api.py`): POST `{checkpoint, task?, episodes?, seed?, video?}` → `{job}` running `tt robotics sim --checkpoint REF … --json` (400 for a checkpoint it cannot play), or `{model?, episodes?, seed?, seconds?, task_check?, video?}` (no model: the one policy that runs) → `{job}` running `tt robotics sim MODEL … --json` (the model resolved first: 404 `no_policy`, 409 when several run, 400 with both model and checkpoint); result `SimResult`; GET serves the playback's MP4 (`video/mp4`; `SimResult.video_url`), only from that result's directory under DATA/sim |
| POST `/dataset/validate` | data | built (`robotics/data/api.py`): `{path, model?, spec?, map?: ["FIELD=KEY[a:b]"]}` → `{job, command}` running `tt robotics dataset validate PATH [--model M \| --spec FILE] [--map …] --json` (result `ValidationReport`; a mismatch fails the job with the card whose detail lists every field); 400 `bad_request` (no path, a relative path, model and spec), 404 `not_found`, 404 `no_policy`, 409 `ambiguous`. Paths are on the box, absolute or `~` |
| POST `/dataset/convert` | data | built: `{src, to, dst?, map?, task?, fps?}` → `{job, command}` running `tt robotics dataset convert SRC DST --to lerobot\|lerobot-v21\|mcap … --json` (result `ConvertResult`; `dst` defaults to `SRC-FORMAT` next to SRC); 400 unknown `to`, 404 no src, 409 `exists` |
| GET `/finetune`, POST `/finetune` | data | built: GET → `{families, why_not, command}`; POST `{model, dataset, chips?, steps?}` → `{job, command}` running `tt robotics finetune MODEL --dataset PATH … --json` (today it fails with the exit-7 card: why, what a job would need, what to do meanwhile) |
| GET `/serve/preflight?model=ID[&chips=N[,N]][&port=P][&profile=X]` | core | round 2 (D39, D43; built on v3/core 9bdb2bd, refined from ui's proposal): an instant read, no chip opened (D17) → `{model, ok, picked, chips (null when no chip was found), port, need: {chips, ports}, summary, holders: [{chip, port, name, model, container, kind (model \| claim \| container \| process \| unknown), stop (the freeing command, or null for what TT-Robotics must not stop), pid (process, claim)}], reason (chip_taken \| port_taken \| no_free_chip \| no_such_chip \| null), error ({cause, detail, consequence, actions: [{label, kind (command \| note), command \| null}]} \| null), adds (extra tt serve arguments, e.g. `["--device-id", "1"]`, only when a process outside docker holds tt-model's own pick), command}`; tt serve otherwise gets exactly what was typed (676.5). POST `/serve` runs it first: refused → 409 `{error: {code: "preflight", message: cause, detail: <this document>}}` before any job; a started job's result carries `preflight`; `serve --json` and `--dry-run --json` carry `preflight`. `ServeBody.device_id` takes `3` or `"0,1"` |
| GET `/first` | onboard | round 2 (D40, D43, D45; module `robotics/first_api.py`): the document `tt robotics --json` prints, `{version, commit, running: [{name, models, chips, role, stack}], free_chips, error (string \| null: tt not readable), app: {running, url, version, home (absolute path \| null), command}, ssh (string \| null; the server's own SSH_CONNECTION, so the web UI may ignore it), try: [{command, argv, why}] (three, stage order; from `commands.first_steps(status)`), newcomer (bool: nothing runs, or only the reference stack's models), commands: {status, help}}`. No health in `running` (no probes on the first screen; health comes from GET `/status`). An instant read: what `status` reads, no chip, no network |

Every response that maps to a command carries `command` (or `job.cli`) rendered by `commands.py`.

## 4. Stack files (owner: core)

Built (core slice 4, `v3/core` 2b583a4): tt-model deployment YAML, unchanged (`deployment:` and `instances: [{name,
model, profile, chips, port, args}]`; tt-model rejects unknown keys, and so does `robotics.stacks.load`). Shipped in
`stacks/` (in the wheel as `tt_robotics/_stacks`, `config.STACKS_DIR`): `reference.yaml` (the reference app's
groups: vision chip 0, speech chip 1, llm chip 2) and `policy-perception.yaml` (the vision co-host and X-VLA on
chip 3, no language model; comments show the GR00T swap and how to add a language model). A stack is named by path
or by its name in `stacks/`. `tt-robotics/cohost-vision` names the locally built co-host: tt-model is handed the
manifest `demo vision build` wrote. What cannot be said in a deployment file stays in the recipe (members, health
paths, status port, the vision build, the optional GR00T group).

- `robotics.stacks`: `load(name_or_path) -> Stack`; `plan(stack) -> [InstanceState]` (each instance `running`
  (reused: same model on its chips; `port` is where it answers, and `why` says "reused on port 20000, not 21030"
  when that is not the file's port), `absent`, or `blocked` (its chips held: `container` names the holder));
  `up(stack, keep_going=False)` (one `tt-model deploy up` on a rendered file of only the absent instances; records
  what it started in `run/stacks/<name>.json`; raises `StackError(instance=…)`); `down(stack)` (`tt-model deploy
  down` on what it started; leaves the rest).
- Refusals before anything starts (core 6c93eff): `blocked` also covers a chip `chips.holders()` reports held (a
  TT-Robotics claim, a process; the calling process's own claim excepted, so `train --take-chips` can restore while
  it holds its chips) and an instance whose container name (`tt-model-<name>-<profile>.<instance>`) a running
  instance of another stack has on other chips. One bring-up at a time on the box (`stacks.bring_up_lock`, a lock
  file in `chips.LOCKS`): `up` and `demo up` refuse while another runs, naming it. Tests fake
  `stacks._chip_holders` and `chips.LOCKS`.
- `preview(stack) -> {dry_run, to_start, reused, instances, placement}`: the plan plus `tt-model deploy up --print`
  for what it would start; starts nothing, writes no record (`serve --stack … --dry-run`, POST /serve `dry_run`).
- CLI: `serve --stack FILE [--keep-going] [--json]` (exit 0 only when every endpoint answers; the failure card names
  the instance), `stop --stack FILE`, `status --stack FILE [--json]` → `{stack, path, instances: [InstanceState],
  models: [RunningModel], command}`.
- API: GET `/stacks` → `{stacks: [{name, path, description, instances: [InstanceState], state: up|partial|down,
  commands: {serve, stop, status}}]}`; POST `/serve {stack}` and POST `/stop {stack}` → `{job, command}`. This is
  ui's shape (evidence/ui/ia.md, last table) with more in each instance: ui's `{name, model, chips, port}` plus
  `state` (running|absent|blocked), `container` (what runs there, or the holder of a blocked chip), `why` and
  `started_by_stack`; a test holds the keys ui reads.
- Read by `demo up/down` (core step 5) and by `train --take-chips` to restore what it stopped.

## 5. Policy-server contract (owner: policy)

`docs/POLICY-SERVER.md` and `schemas/policy-server/*.schema.json` (built, policy slice 1; generated from
`robotics/policy/contract.py`, a test fails on drift); responses for each bundle in
`tests/fixtures/policy/<bundle>/{health,info,demo,predict}.json` + `source.json` ("derived" from the bundle's code, or
"recorded" with `tt robotics check URL --record DIR`). Consumers: spec, check, bench (policy), sim (train), dataset
validate (data), the UI. In short: `GET /health {status: ok|starting, model, device}`; `GET /info` with `inputs`
{cameras [names], frames_per_camera, video_delta_indices?, fps?, canonical_image_hw?, image_side_bounds?,
frame_sizes?, state_groups {name: width}, state_steps, state_units?, max_instruction_chars?,
instruction_token_budget?, action_groups {name: width}, action_horizon, action_units?}; `GET /demo {request,
expected?: {actions, gates?: {smoke_pcc_min_actions}}}`; `POST /predict {images: {camera: b64 | [b64]}, state: {group:
[..] | [[..]]}, instruction}` → `{actions: {group: [[..] x horizon]}, action_horizon, timing_ms: {total, device?}}`;
optional `POST /reset`. A server in X-VLA's shape is read through `adapter.py` ("reduced"). Library users (sim,
dataset validate): `client.connect(url)`, then `.info().inputs` and `.predict(body)`.

## 6. Training job file (owner: train)

`{"kind": "train", "inputs": {"task": …, "config": {…}}, "target": "local", "outputs": {"checkpoint": …}}` — what
`train --job FILE` reads and `train --json` echoes (in `TrainRun.job`, and `job.json` in the run directory), so a job can
later be sent elsewhere unchanged. `config` keys (built, train): `backend` (`tt` | `cpu`), `chips` (`[3]` or `"2,3"`),
`iterations`, `envs`, `steps`, `seed`, `save_every`, `threads`, `env` (the remote task's bridge, `tcp://HOST:5555`),
`take_chips` (`true`: stop the models served on `chips`, which must be named, and serve them again after; the API's
POST /train does not take it); an unknown key is a usage error (exit 2) and a `target` other than `local` is exit 7.
Command-line options override the file's.

Fine-tuning jobs (owner: data) have the same shape: `{"kind": "finetune", "inputs": {"model": …, "dataset": …, "config":
{"chips": …, "steps": …}}, "target": "local", "outputs": {"checkpoint": …}}` (`finetune --job FILE`, echoed in its `--json`),
with the same rules (unknown key exit 2, other target exit 7, chips claimed with `chips.claim`).

## 7. Test isolation on the shared box

Unit and integration tests use scratch homes (`TT_ROBOTICS_HOME=$(mktemp -d)`) and fakes (`tests/contract/fakebox.py`,
a fake `tt`, a fake `tt-model`, recorded policy fixtures). Real-stack runs use the default home only by the card that
owns the chips involved. App ports for a card's own scratch app: core 8710 (the demo), policy 8720, train 8730,
ui 8740, data 8750, qa 8760, docs 8770, lead 8780. Policy servers started for tests: 21040-21049 (policy),
21050-21059 (train).
