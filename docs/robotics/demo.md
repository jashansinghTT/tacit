# The reference app: tt robotics demo

The reference app shows what the four chips of a QuietBox 2 do together: it watches an expert do a hands-on task
(hands, gaze, parts, speech), turns it into a lesson and a robot program, and trains and evaluates a policy for that
program in simulation. **It is an example to build from, not a product.** Nine models run at once: the vision
co-host on chip 0 (HaMeR, Gaze-LLE, RF-DETR, VGGT-1B), the speech co-host on chip 1 (Whisper large-v3, S2 Pro,
MiniMax Music 3) and gpt-oss-20b on chip 2; GR00T N1.7 on chip 3 is optional. Back to the [guide](GUIDE.md).

**Licences.** HaMeR's hand model (MANO) and VGGT are licensed for non-commercial use only; S2 Pro is under the Fish
Audio Research Licence; MiniMax Music 3 requires the credit "MiniMax-Music3". `demo up` and `demo status` print this
too.

## Start it

Chips 0, 1 and 2 must be free, or already serving these models (`tt robotics status` ends with `Free chips:`). Then:

```console
$ tt robotics demo up
 ✓ recipe default · 4 groups  vision absent, speech absent, llm absent, gr00t blocked
 ○ gr00t   chip 3  not served (optional): tt-model-xvla-base-p150-default (xvla-base-p150) holds chip 3
 ✓ tt-model with the co-host runtime and deploy  ~/.local/share/tenstorrent/bin/tt-model
 ○ vision group already built: tt-model/cohost-vision:636db399fab6
 ✓ serve vision, speech, llm (tt-model deploy up …/stacks/reference.yaml)  every instance ready  4m 46s
 ✓ llm     chip 2  ready
 ✓ vision  chip 0  ready
 ✓ speech  chip 1  ready
 ✓ app  http://127.0.0.1:8711  7.0s
The reference app is running: http://127.0.0.1:8711
   An example of what the chips do together (teach a robot by showing it), not a product.
   Licences: HaMeR/MANO and VGGT: non-commercial · S2 Pro: Fish Audio Research Licence
```

That was a cold start on a QuietBox 2 with the images and weights already downloaded: 4 minutes 54 seconds, the
language model last. `demo up`:

1. builds the vision co-host image on the box if it is not built yet (`tt robotics demo vision build`, about a
   minute when the member images are present), and fetches the MediaPipe models and sample videos the app needs if
   they are missing (`tt robotics demo setup`);
2. serves the reference stack, [`stacks/reference.yaml`](../../stacks/reference.yaml), with one `tt-model deploy up`
   ([stacks.md](stacks.md)): a group that already runs is reused, a chip someone else holds is refused by name, and if
   a group cannot come up only what this run started is stopped;
3. starts the app and prints its address (port 8710, or the next free one: here 8711).

GR00T N1.7 on chip 3 is optional and only served with `--with-optional`. On a QuietBox 2 it stalls while loading
(December 2026), and here chip 3 served X-VLA, so `demo up` left it out and said why.

Running `demo up` again starts nothing:

```console
$ tt robotics demo up
 ✓ recipe default · 4 groups  vision ready, speech ready, llm ready, gr00t blocked
 ○ gr00t   chip 3  not served (optional): tt-model-xvla-base-p150-default (xvla-base-p150) holds chip 3
The reference app is already running: http://127.0.0.1:8711
   An example of what the chips do together (teach a robot by showing it), not a product.
   Licences: HaMeR/MANO and VGGT: non-commercial · S2 Pro: Fish Audio Research Licence
```

## Open it

```console
$ tt robotics demo open
http://127.0.0.1:8711
   TT-Robotics 2.0.0b2 · home ~/.tt-robotics
   From another machine: ssh -L 8711:127.0.0.1:8711 <this box>, then open http://127.0.0.1:8711
```

The app listens on 127.0.0.1 only. From your laptop, run the `ssh -L` line it prints, then open the address in a
browser. `--browser` also tries to open a browser on the box itself.

`tt robotics ui` gives you the web UI without the reference models: it starts the app in your TT-Robotics home if it
is not running, and prints its address. Its Models, Train and Datasets pages are the robotics commands in a browser.

```console
$ tt robotics ui --port 8770
 ✓ app  http://127.0.0.1:8770 · log ~/.tt-robotics/logs/app.log  1.8s
http://127.0.0.1:8770
   From another machine: ssh -L 8770:127.0.0.1:8770 <this box>, then open http://127.0.0.1:8770
```

`tt robotics demo down --keep-models` stops that app again (and only the app). Started from a checkout where the web
app was never built (`cd web && npm run build`), `ui` and `demo up` say so, because the pages would only show "web not
built yet":

```console
$ .venv/bin/tt-robotics ui --port 8770
 ✓ app  http://127.0.0.1:8770 · log ~/.tt-robotics/logs/app.log  1.5s
This install has no web build (~/tacit-wt/v3-docs/web/dist): the app answers its API, but its pages only say "web not built yet". Build it (cd web && npm run build, in a checkout), or start the app from an installed tt robotics.
http://127.0.0.1:8770
```

An installed `tt robotics` ships the built web app.

## See what it runs

```console
$ tt robotics demo status
 tt-robotics 2.0.0b2 (2c3f153)
 home       ~/.tt-robotics
 app        running at http://127.0.0.1:8711 (pid 2188587)
 recipe     default · 8 of 9 models answering · degraded: an optional group is not ready
 chip 0     vision   HaMeR, Gaze-LLE, RF-DETR, VGGT-1B          ready
 chip 1     speech   Whisper large-v3, S2 Pro, MiniMax Music 3  ready
 chip 2     llm      gpt-oss-20b                                ready
 chip 3     gr00t    GR00T N1.7                                 blocked: tt-model-xvla-base-p150-default (xvla-base-p150) holds chip 3  (optional)  (not started by tt-robotics)
 licences   HaMeR/MANO and VGGT: non-commercial · S2 Pro: Fish Audio Research Licence
```

`degraded` only means the optional GR00T group is not serving. `tt robotics status` shows the same models one row per
model, with endpoints ([run.md](run.md)). `demo status --json` keeps the shape documented in
[LIFECYCLE.md](../LIFECYCLE.md), which tools that read it rely on.

## Stop it

```console
$ tt robotics demo down
 ✓ app  stopped
 ✓ llm     stop  tt-model deploy down (llm)  3.0s
 ✓ speech  stop  tt-model deploy down (speech)  4.2s
 ✓ vision  stop  tt-model deploy down (vision)  3.3s
```

`demo down` stops the app and the groups `demo up` started (11 seconds here), and frees chips 0-2; a group that was
already running before `demo up` (reused) keeps running, and so does anything else on the box. `--keep-models` stops
only the app.

## What the app does

Once it runs, everything is in the web app, and every step there shows the `tt robotics demo …` command that does the
same from a terminal. These are the app's own commands; `tt robotics demo VERB --help` has their options.

| Command | What it does |
|---|---|
| `tt robotics demo ingest` | Upload a video and turn it into a skill: hands, gaze and parts, the steps and the why, a 3D check. |
| `tt robotics demo run` | Run every stage: the skill (from a video), the task check, a dataset, training and evaluation. |
| `tt robotics demo jobs` | TT-Robotics' jobs, newest first: the same jobs the web UI's step panels show. |
| `tt robotics demo cancel` | Stop a running job (it ends as cancelled; work in progress is dropped). |
| `tt robotics demo train` | Train a policy on a dataset: episode-level validation, checkpoints chosen in simulation. |
| `tt robotics demo eval` | Evaluate on fixed test seeds: success with Wilson 95% intervals, paired against a baseline. |
| `tt robotics demo export` | Write a dataset, a policy or the expert's demonstration in a format other tools load, validated. |
| `tt robotics demo deploy` | Serve a policy on the CPU: health, parity with training, latency; optionally a soak test. |
| `tt robotics demo skill ingest` | Upload a video and turn it into a skill: hands, gaze and parts, the steps and the why, a 3D check. |
| `tt robotics demo skill list` | The skills in this TT-Robotics, newest first. |
| `tt robotics demo skill show` | One skill: its steps, why, 3D check and where to open it. |
| `tt robotics demo skill consent` | Record the expert's consent to use their motion data (exports need it), or withdraw it. |
| `tt robotics demo skill process` | Process a skill's video again (every stage). |
| `tt robotics demo skill verify` | Run the 3D check (VGGT-1B) on a skill's video alone. |
| `tt robotics demo audit run` | Check a worker's run against the skill: missing and out-of-order steps, where they looked. |
| `tt robotics demo audit show` | The audits of a skill, or one audit's report. |
| `tt robotics demo lesson list` | The lessons (every ready skill is one). |
| `tt robotics demo lesson show` | A lesson's steps and quiz, translated by gpt-oss-20b when --lang is not en. |
| `tt robotics demo task init` | Save the skill's task spec (the defaults for its program) and print it. |
| `tt robotics demo task check` | Run the scripted expert on every split: the ceiling a policy can learn (exits 1 below 50% on train). |
| `tt robotics demo dataset build` | Generate demonstrations of the task's train split and write a validated LeRobot v3 dataset. |
| `tt robotics demo dataset inspect` | A dataset's manifest: episodes, generator success, frames, formats, validation. |
| `tt robotics demo sim serve` | Serve a skill's simulated episodes over ZeroMQ for a trainer or evaluator on another host. |
| `tt robotics demo sim check` | Check an environment bridge: protocol, shapes, finiteness, round trip, bytes per step. |

The app's own design, API and test plan: [OVERVIEW.md](../OVERVIEW.md), [API.md](../API.md), [TESTING.md](../TESTING.md).

## Reference

### `tt robotics demo up`

Serve the reference stack (stacks/reference.yaml; reusing what runs) and start the app.

| Option | What it does |
|---|---|
| `--recipe NAME` | Recipe name or path (default: `default`). |
| `--port N` | Pin the app's port (default: 8710, or the next free one). |
| `--wait SECONDS` | Seconds to wait for the models to be ready (default 1800). |
| `--with-optional` | Also serve the recipe's optional groups (GR00T on chip 3), not waited for. |
| `--json` | Print the result as JSON on stdout. |

### `tt robotics demo down`

Stop what demo up started (the app, and the model groups it served). Reused groups keep running.

| Option | What it does |
|---|---|
| `--keep-models` | Stop only the app; leave the models serving. |
| `--json` | Print the result as JSON on stdout. |

### `tt robotics demo status`

Is TT-Robotics running, and what each chip is serving. Exits 0 even when nothing runs.

| Option | What it does |
|---|---|
| `--recipe NAME` | Recipe name or path (default: the one `demo up` runs, else `default`). |
| `--json` | Print the status as JSON on stdout ([LIFECYCLE.md](../LIFECYCLE.md)). |

### `tt robotics demo open`

Print the web app's address (and open it with --browser).

| Option | What it does |
|---|---|
| `--browser` | Also try to open a browser on this machine. |

### `tt robotics demo setup`

Fetch the MediaPipe models and the sample videos, checked against their sha256 (resumes).

| Option | What it does |
|---|---|
| `--no-samples` | Only the MediaPipe models. |
| `--json` | Print the result as JSON on stdout. |

### `tt robotics demo serve`

Run the app (API and web UI) in the foreground on 127.0.0.1. `demo up` and `ui` run this detached.

| Option | What it does |
|---|---|
| `--port N`, `-p` | Port to listen on (default: `TT_ROBOTICS_PORT` or 8710). |

### `tt robotics demo recipes`

The model recipes this TT-Robotics can run (which group on which chip). No network, no probes.

| Option | What it does |
|---|---|
| `--json` | Print the recipes as JSON on stdout. |

### `tt robotics demo vision build`

Build the vision co-host image from pinned member images and render its manifest.

| Option | What it does |
|---|---|
| `--force` | Rebuild even when the image is up to date. |
| `--recipe NAME` | Recipe name or path. |
| `--json` | Print the result as JSON on stdout. |

### `tt robotics ui`

The web UI: start the app (in this home) if no app answers, then print its address.

If the app of another home answers (an older TT-Robotics, another `TT_ROBOTICS_HOME`), its address is printed with its
version and home, and no second app is started: `--replace` stops it and starts this home's.

| Option | What it does |
|---|---|
| `--port N` | Pin the app's port if it has to start (default: 8710, or the next free one). |
| `--replace` | Stop the app of another home that answers on the app's ports (the app process only, never a model), then start this home's. |
| `--browser` | Also try to open a browser on this machine. |
| `--json` | Print the result as JSON on stdout. |

### The home: `tt robotics home`

The state directory in use (`~/.tt-robotics`, or `TT_ROBOTICS_HOME`), the TT-Robotics app that answers, and an old
`~/.tacit` if one is here. `--json` prints it as JSON.

### `tt robotics home migrate`

Move an old ~/.tacit into this home: only when nothing runs from it, then kept as ~/.tacit-backup-<time>.

| Option | What it does |
|---|---|
| `--from DIR` | Copy this state directory in and leave it in place (default: move `~/.tacit` in and keep it as a backup). |
| `--dry-run` | Say what would be copied and merged; write nothing. |
| `--json` | Print the result as JSON on stdout. |
