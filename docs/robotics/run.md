# What runs, its log, and stopping it: status, logs, stop

Back to the [guide](GUIDE.md). The output below is real, from a QuietBox 2 on 2026-12-10, with X-VLA on chip 3 and
the reference app's models on chips 0-2.

## What runs on the box

```console
$ tt robotics status
NAME            MODEL                                     ROLE        CHIPS  HEALTH  ENDPOINT                   UPTIME   GROUP
xvla-base-p150  changh95/xvla-base-p150                   policy      3      ready   http://127.0.0.1:20000     16m 33s  -
hamer           HaMeR                                     perception  0      ready   http://127.0.0.1:21000     6m 17s   vision
gaze            Gaze-LLE                                  perception  0      ready   http://127.0.0.1:21001     6m 17s   vision
rfdetr          RF-DETR                                   perception  0      ready   http://127.0.0.1:21002     6m 17s   vision
vggt            VGGT-1B                                   perception  0      ready   http://127.0.0.1:21003     6m 17s   vision
whisper         Whisper large-v3                          perception  1      ready   http://127.0.0.1:21010     15m 44s  speech
s2pro           S2 Pro                                    -           1      ready   http://127.0.0.1:21011     15m 44s  speech
music3          MiniMax Music 3                           -           1      ready   http://127.0.0.1:21012     15m 44s  speech
llm             jashansinghTT/gpt-oss-20b-blackhole-fast  -           2      ready   http://127.0.0.1:21020/v1  6m 17s   -
   Started by the reference stack: vision, speech, llm
   Reference app: not running (tt robotics ui starts it)
   Free chips: none
```

One row per model. Several models that share one process on one chip (a **co-host**, such as the vision co-host on
chip 0) each get their own row with their own endpoint, and GROUP names the co-host. A bundle that runs more than once
(tt-model's `serve --name NAME`) has a row for each, and each goes by its own NAME: the instance name, or for the
unnamed one the bundle's; no two containers share a NAME, so `logs` and `stop` always know which one you mean. A line under the table names the
stack that started a model (`Started by the reference stack: vision, speech, llm`): the reference app's `demo up`, or
`serve --stack`, in this TT-Robotics home, for that very container. A model served on its own belongs to no stack, even
when its container has the name a stack would give it. On a terminal narrower than the table, MODEL and then GROUP give
up width (cut with …, a bundle id first without its owner) so that no row wraps; in a file or a pipe every cell is
whole. **HEALTH** is probed as you run the command:

| Health | Means |
|---|---|
| `ready` | It answers. |
| `busy` | It is running a request: a co-host member holding the chip, or a model that answered in the last 120 s and now timed out. |
| `starting` | Its container started and it has not answered yet (up to an hour; a cold language model takes about 4 minutes). |
| `down` | Anything else. |

A row that is not ready gets one more line saying why (`llm: starting, not answering yet (no answer)`). The last lines
say whether the reference app runs (and, when the app that answers belongs to another home, how to replace it:
[the home](demo.md#the-home-which-one-which-app)) and which chips are free. A chip held by something that is not a
served model (a training run, another container, a process with the chip open) is not free either: a line names what
holds it (`Chip 2: held by tt-robotics train g1-walk (…) (a TT-Robotics run, pid 4242)`), the same holder `serve`'s
preflight names. `status` starts and stops nothing and exits 0 even when nothing runs. With `--json`, the same as one document, the shape that the web UI reads too:

```console
$ tt robotics status --json
{"models": [{"name": "xvla-base-p150", "model": "changh95/xvla-base-p150", "role": "policy", "group": null,
             "chips": [3], "endpoint": "http://127.0.0.1:20000", "health": "ready", "why": "answers",
             "uptime_s": 995, "container": "tt-model-xvla-base-p150-default", "stack": null, "started_by": "tt",
             "owner": "maria", "bundle": "changh95/xvla-base-p150", "instance": null, "also_stops": [],
             "commands": {"logs": "tt robotics logs xvla-base-p150", "stop": "tt robotics stop xvla-base-p150"}}, …],
 "app": {"running": false, "url": null, "version": null, "command": "tt robotics ui"},
 "free_chips": [], "held": [], "command": "tt robotics status"}
```

(Wrapped here.) `--stack FILE` shows only one stack's instances ([stacks.md](stacks.md)).

## A model's log

```console
$ tt robotics logs xvla-base-p150 --tail 8
   Running: docker logs --tail 8 tt-model-xvla-base-p150-default
INFO:     172.17.0.1:60202 - "GET /health HTTP/1.1" 200 OK
INFO:     172.17.0.1:60206 - "GET /health HTTP/1.1" 200 OK
…
```

Without `--tail` it prints the whole log through `tt model logs` (the boot first: weights, device open, warm-up);
`--follow` keeps printing until Ctrl-C. An instance served with `--name` is read with `docker logs` for its own
container, since `tt model logs` takes no `--name` and would show the unnamed instance's. The log goes to stdout, so
`> file` keeps it. A co-host member's log is its
co-host's, every member's lines together, and `logs` says so:

```console
$ tt robotics logs whisper --tail 5
   whisper runs in the co-host speech: this is the co-host's log, every member's lines
   Running: docker logs --tail 5 tt-model-cohost-speech-blackhole-p150.speech
INFO:     172.17.0.1:46938 - "GET /v1/models HTTP/1.1" 200 OK
…
```

`logs` also reads a job's log (`job_…`, from the web UI or `tt robotics demo jobs`); `--after N` skips a job's first
N lines. With `--json`, the lines come as one document (`{"name", "lines", "command"}`). A name that runs nothing ends
in a card that says what to do:

```console
$ tt robotics logs nothing-by-this-name --tail 3
╭─ ✗ Nothing called nothing-by-this-name is running ─╮
│                                                    │
│  Logs are read from a running model or a job.      │
│  → See what runs: tt robotics status               │
│  → List the jobs: tt robotics demo jobs            │
│                                                    │
╰────────────────────────────────────────────────────╯
```

## Stopping a model

`stop` runs `tt model stop` for the model's container and frees its chip:

```console
$ tt robotics stop xvla-base-p150
   Running: tt model stop changh95/xvla-base-p150
Stopping changh95/xvla-base-p150 via tt-model …
stopping tt-model-xvla-base-p150-default…
✓ stopping tt-model-xvla-base-p150-default  clean shutdown  2.3s
  ✓ stopped 1 container(s)
$ tt robotics status
NAME     MODEL                                     ROLE        CHIPS  HEALTH  ENDPOINT                   UPTIME   GROUP
hamer    HaMeR                                     perception  0      ready   http://127.0.0.1:21000     39m 55s  vision
…
llm      jashansinghTT/gpt-oss-20b-blackhole-fast  -           2      ready   http://127.0.0.1:21020/v1  39m 55s  -
   Started by the reference stack: vision, speech, llm
   Reference app: not running (tt robotics ui starts it)
   Free chips: 3
```

`stop` stops at once what this TT-Robotics home started: a `serve` (from the moment docker shows its container, so
also while it still boots, and one you stopped watching with Ctrl-C, or that was not ready in time, while its
container keeps starting), a `serve --stack`, the reference app's `demo up`. Anything else (a model served with
`tt serve`, another user's model, a container outside tt) it stops only after a yes, and it says whose it is first;
tt-model runs a model as the user who served it, which is how `stop` knows:

```console
$ tt robotics stop xvla-base-p150
TT-Robotics did not start xvla-base-p150. It was started by alice, with tt serve, 2h 10m ago; it runs on chip 3.
Stop it anyway? [y/N]: n
Nothing was stopped.
```

A no is exit 0, as at every question `tt robotics` and tt ask: declining is not a failure. Without a terminal (a
script, a job) it refuses with that card and exits 1; `--yes` stops it without asking. `status --json` has each
model's `started_by` (`tt-robotics`, `tt`, `other`) and `owner` (the login its container runs as). The web UI's Stop
dialog says the same before you confirm.

A bundle served more than once is stopped one instance at a time where tt-model can: an instance served with
`--name` stops alone (`tt-model stop BUNDLE --name NAME`, with tt's tt-model, as `tt model stop` takes no `--name`).
The unnamed instance cannot: tt-model stops it only together with the bundle's other instances, so `stop` names
each one it would take along, and whose it is, and asks first, even when TT-Robotics started them all (`status
--json` lists them in each model's `also_stops`):

```console
$ tt robotics stop xvla-base-p150
Stopping xvla-base-p150 also stops rf-e2e-other. xvla-base-p150 is the unnamed instance of changh95/xvla-base-p150:
  tt model stop changh95/xvla-base-p150 stops every instance of it, and tt-model cannot stop that one alone.
rf-e2e-other: started by alice, with tt serve, 26.0s ago, not by TT-Robotics; it runs on chip 1.
Stop both? [y/N]: n
Nothing was stopped.
```

Naming a co-host stops all its members in one go:

```console
$ tt robotics stop speech
   Running: tt model stop jashansinghTT/cohost-speech-blackhole  (whisper, s2pro, music3)
Stopping jashansinghTT/cohost-speech-blackhole via tt-model …
stopping tt-model-cohost-speech-blackhole-p150…
✓ stopping tt-model-cohost-speech-blackhole-p150  clean shutdown  4.9s
  ✓ stopped 1 container(s)
```

Naming one member of a co-host stops nothing and tells you the co-host's name:

```console
$ tt robotics stop whisper
╭─ ✗ whisper runs in the co-host speech with s2pro, music3 ──────╮
│                                                                │
│  A co-host's members share one container: they stop together.  │
│  Nothing was stopped.                                          │
│  → Stop all of them: tt robotics stop speech                   │
│                                                                │
╰────────────────────────────────────────────────────────────────╯
$ echo $?
2
```

NAME can be a name from `status`, a bundle id or an endpoint URL. A bundle id that runs more than once stops nothing:
the card names each instance, where it runs, and the command that stops it (`tt robotics stop rf-e2e-other`). `--stack FILE` stops what `serve --stack FILE`
started and nothing that ran before it ([stacks.md](stacks.md)). Stopping is through tt, never `docker kill`: tt-model
asks the server to shut down cleanly and, if it does not, kills it and resets the chip.

## Reference

### `tt robotics status`

Every model this box serves: one row per model (each co-host member too), its chips, endpoint and health.

`tt robotics status [OPTIONS]`

| Option | What it does |
|---|---|
| `--stack NAME` | Only this stack's instances (a built-in stack's name, or a deployment file). |
| `--json` | Print the status as JSON on stdout. |

### `tt robotics logs`

A served model's log (`tt model logs` for its container), or a job's log, on stdout (`> file` keeps it).

`tt robotics logs [OPTIONS] NAME|JOB`. NAME is a name from `status`; JOB a job id (`job_…`).

| Option | What it does |
|---|---|
| `--follow`, `-f` | Keep printing until Ctrl-C (a job: until it ends). |
| `--tail N` | A model: only the last N lines (read with `docker logs`). |
| `--after N` | A job: only lines after this line number. |
| `--json` | Print the lines as JSON on stdout. |

### `tt robotics stop`

Stop a served model: `tt model stop` for its container. A co-host stops with all its members.

`tt robotics stop [OPTIONS] [NAME]`

| Option | What it does |
|---|---|
| `--stack NAME` | Stop what this stack started (a built-in stack's name, or a deployment file). |
| `--yes`, `-y` | Stop it without asking, also when TT-Robotics did not start it or when its stop takes other instances of its bundle along. |
| `--json` | Print the result as JSON on stdout. |
