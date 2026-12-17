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

That was a cold start on a QuietBox 2 (2026-12-10) with the images and weights already downloaded: 4 minutes 54
seconds, the language model last. `demo up`:

1. builds the vision co-host image on the box if it is not built yet (`tt robotics demo vision build`, about a
   minute when the member images are present), and fetches the MediaPipe models and sample videos the app needs if
   they are missing (`tt robotics demo setup`);
2. asks once, before anything is pulled, built or served, about the bundles it would start that tt's catalog does
   not verify (the speech co-host, `jashansinghTT/cohost-speech-blackhole`), as `tt robotics serve` asks for one;
   `--yes` answers for you, and without a terminal it refuses and says so;
3. serves the reference stack, [`stacks/reference.yaml`](../../stacks/reference.yaml), with one `tt-model deploy up`
   ([stacks.md](stacks.md)): a group that already runs is reused, a chip someone else holds is refused by name, and if
   a group cannot come up only what this run started is stopped;
4. starts the app and prints its address (port 8710, or the next free one: here 8711).

### On a box that does not have the stack yet

The first `demo up` on a box downloads about 98 GB (the images and the Hugging Face weights), and the models write
about 61 GB more on their first start, when they convert their weights for the chip into tt-model's cache. So before it
pulls, builds or serves anything, `demo up` says what each group still needs, refuses when a disk cannot hold it (with
both numbers), and asks. On the reference stack that comes after the question about the unverified speech co-host
(step 2 above):

```console
$ tt robotics demo up
! Not verified by Tenstorrent: speech (jashansinghTT/cohost-speech-blackhole)
   Untested: Tenstorrent has not run it on hardware, so it may not work.
   Unreviewed: Tenstorrent has not checked its code for security issues.
Serve this unverified bundle? [y/N]: y
 ✓ recipe default · 4 groups  vision absent, speech absent, llm absent, gr00t absent
 ○ gr00t   chip 3  not served (optional; tt robotics demo up --with-optional serves it)
 ✓ tt-model with the co-host runtime and deploy  ~/.local/share/tenstorrent/bin/tt-model
This run downloads about 98 GB, and its models write about 61 GB more on their first start:
   vision  4 member images: 32 GB to download, 2.4 GB written on its first start
   speech  jashansinghTT/cohost-speech-blackhole: 47 GB to download, 28 GB written on its first start
   llm     jashansinghTT/gpt-oss-20b-blackhole-fast: 20 GB to download, 30 GB written on its first start
   / has 400 GB free and this needs about 159 GB there (images, weights, converted weights)
Download about 98 GB and serve vision, speech, llm? [y/N]:
```

Yes builds the vision co-host (pulling its member images), pulls the speech and language bundles with their weights
(`tt model pull`, one line each with its size), then serves the stack. No starts nothing and prints the commands that
download each part by hand (`tt robotics demo vision build`, `tt model pull …`). `--yes` skips both questions; without
a terminal (or with `--json`) there is no one to ask, so `demo up` stops at once with exit 2, naming `--yes` and those
commands. Only what is missing is counted: a bundle already pulled, weights already in the Hugging Face cache, or a
model that has already converted its weights cost nothing again; when nothing is missing, nothing is said or asked. The
sizes are the recipe's, measured on a QuietBox 2 (`[groups.disk]` in its recipe).

When a group does not come up, the card quotes the first error tt-model wrote to `~/.tt-robotics/logs/serve.log`, and
its hints are ones that work as typed: the `tt model pull` line for a bundle tt-model says is not pulled, the log to
read, and `tt model logs` only for a model whose container still runs.

Ctrl-C once the models are being served stops what this run started, whatever step `demo up` is in (the models
starting, the setup downloads after them, the app starting): each group it served, ready or not (`tt-model deploy
down`), and its app. The last line says "Stopped. Nothing this run started is left running". A second Ctrl-C leaves
the rest running and the last line names them with `tt robotics demo down`, which stops them later, because `demo up`
records each group before it starts it. Groups that were running before `demo up` are never stopped. Ctrl-C while it
downloads starts nothing; what was downloaded stays, and the next `demo up` goes on from there. Ctrl-C at either question
starts nothing either. Each of these exits 130.

GR00T N1.7 on chip 3 is optional and only served with `--with-optional`. On a QuietBox 2 it stalls while loading
(December 2026), and here chip 3 served X-VLA, so `demo up` left it out and said why.

Running `demo up` again starts nothing. It also ends, as every `demo up` now does, with the `ssh -L` line when you are
logged in over SSH and the first thing to try (this run is from 2026-12-14, with the app on port 8710):

```console
$ tt robotics demo up
 ✓ recipe default · 4 groups  vision ready, speech ready, llm ready, gr00t blocked
 ○ gr00t   chip 3  not served (optional): tt-model-xvla-base-p150-default (xvla-base-p150) holds chip 3
The reference app is already running: http://127.0.0.1:8710
   An example of what the chips do together (teach a robot by showing it), not a product.
   Licences: HaMeR/MANO and VGGT: non-commercial · S2 Pro: Fish Audio Research Licence
   From your laptop: ssh -L 8710:127.0.0.1:8710 you@192.0.2.10, then open http://127.0.0.1:8710
Next: tt robotics demo ingest /home/you/.tt-robotics/data/samples/vase.mp4
```

The `Next:` line turns the sample video that `demo setup` fetched into a skill, the app's first step ([What the app
does](#what-the-app-does)); without a sample it reads `tt robotics demo ingest VIDEO`.

## Open it

```console
$ tt robotics demo open
http://127.0.0.1:8710
   TT-Robotics 2.1.0b1 · home /home/you/.tt-robotics
   From your laptop: ssh -L 8710:127.0.0.1:8710 you@192.0.2.10, then open http://127.0.0.1:8710
```

The app listens on 127.0.0.1 only. When you are logged in over SSH, `demo open`, `demo up`, `ui` and `tt robotics`
alone print the `ssh -L` line with your user and the box's address in it: run it on your laptop, then open the address
in a browser there. On the box itself the line is left out; open the address there. `--browser` also tries to open a
browser on the box.

`tt robotics ui` gives you the web UI without the reference models: it starts the app in your home if no app answers,
on port 8710 or the next free one (`--port` pins it), and prints its address. Its Models, Train and Datasets pages are
the robotics commands in a browser. Here the app was already running:

```console
$ tt robotics ui
 ○ app     http://127.0.0.1:8710  already running
http://127.0.0.1:8710
   From your laptop: ssh -L 8710:127.0.0.1:8710 you@192.0.2.10, then open http://127.0.0.1:8710
```

When it starts the app, its log is `~/.tt-robotics/logs/app.log`; `tt robotics ui --stop` stops that app again (and
only the app). A plain `demo down` leaves it running, since `demo up` did not start it, and says so. Started from a checkout where the web app was never built (`cd web && npm run build`), `ui`
and `demo up` say so, because the pages would only show "web not built yet":

```
This install has no web build (~/tt-robotics/web/dist): the app answers its API, but its pages only say "web not built yet". Build it (cd web && npm run build, in a checkout), or start the app from an installed tt robotics.
```

An installed `tt robotics` ships the built web app.

## See what it runs

```console
$ tt robotics demo status
 tt-robotics 2.1.0b1 (15b5f50)
 home       ~/.tt-robotics
 app        running at http://127.0.0.1:8710 (pid 941394)
 recipe     default · 8 of 9 models answering · optional not served: gr00t
 chip 0     vision   HaMeR, Gaze-LLE, RF-DETR, VGGT-1B          ready
 chip 1     speech   Whisper large-v3, S2 Pro, MiniMax Music 3  ready
 chip 2     llm      gpt-oss-20b                                ready
 chip 3     gr00t    GR00T N1.7                                 blocked: tt-model-xvla-base-p150-default (xvla-base-p150) holds chip 3  (optional)  (not started by tt-robotics)
 about      the reference app: an example of what the chips do together (teach a robot by showing it), not a product
 licences   HaMeR/MANO and VGGT: non-commercial · S2 Pro: Fish Audio Research Licence
```

`optional not served: gr00t` only means the optional GR00T group is not serving: chip 3 holds X-VLA here.
`tt robotics status` shows the same models one row per model, with endpoints ([run.md](run.md)). `demo status --json`
keeps the shape documented in [LIFECYCLE.md](../LIFECYCLE.md), which tools that read it rely on.

## Stop it

```console
$ tt robotics demo down
 ✓ app  stopped
 ✓ llm     stop  tt-model deploy down (llm)  3.0s
 ✓ speech  stop  tt-model deploy down (speech)  4.2s
 ✓ vision  stop  tt-model deploy down (vision)  3.3s
```

`demo down` stops the app and the groups `demo up` started (11 seconds here), and frees chips 0-2; a group that was
already running before `demo up` (reused) keeps running, and so does anything else on the box, the web app that
`tt robotics ui` started included (`ui --stop` stops it). `--keep-models` stops only the app, whichever command
started it.

## The home: which one, which app

Everything the app and the commands write (skills, jobs, training runs, logs, the app's database) lives in one home,
`~/.tt-robotics`. `tt robotics home` says which home this TT-Robotics uses and which app answers on the app's ports
(8710 to 8729):

```console
$ tt robotics home
 home      ~/.tt-robotics
 app       http://127.0.0.1:8710 · 2.1.0b1 · this home
```

One app serves the box. If the one that answers belongs to another home, every command that would use it says so and
none starts a second one. A checkout of this repository keeps its state in the checkout, so here `tt robotics` ran a
checkout's TT-Robotics while the installed one's app was running:

```console
$ tt robotics ui
 ! app     http://127.0.0.1:8710  answers: TT-Robotics 2.1.0b1 from ~/.tt-robotics, not this home's (~/tt-robotics); `tt robotics ui --replace` replaces it
http://127.0.0.1:8710
   From your laptop: ssh -L 8710:127.0.0.1:8710 you@192.0.2.10, then open http://127.0.0.1:8710
```

`tt robotics` alone, `home`, `status` and `demo status` print the same `ui --replace` line. `tt robotics ui --replace`
stops that other app (the app process only, never a model) and starts this home's.

A TT-Robotics from before December 2026 kept its state in `~/.tacit`. Nothing reads it any more; `tt robotics home`
says when one is still there, and `tt robotics home migrate` moves it in: only while nothing runs from it (otherwise it
names what does, with the command that stops it), copying every file the home does not have yet and merging the old
database into the new one, then renaming `~/.tacit` to `~/.tacit-backup-<time>`. Nothing is deleted. `--dry-run` says
what it would copy and merge; `--from DIR` copies another old home in and leaves it where it is. On this box there was
nothing left to move:

```console
$ tt robotics home migrate --dry-run
Nothing to migrate: there is no ~/.tacit here.
```

## What the app does

Once it runs, everything is in the web app, and every step there shows the `tt robotics demo …` command that does the
same from a terminal. The two you start with are short: `tt robotics demo ingest VIDEO` turns a video into a skill
(the same as `demo skill ingest`), and when the skill is ready its last line says what to run next,
`tt robotics demo run SKILL --preset quick` (every later stage, on a small budget). These are the app's own commands;
`tt robotics demo VERB --help` has their options.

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
| `tt robotics demo skill ingest` | The long form of `demo ingest`. Upload a video and turn it into a skill: hands, gaze and parts, the steps and the why, a 3D check. |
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
| `--with-optional` | Also serve the recipe's optional groups (GR00T N1.7 on chip 3, which stalls while loading on a QuietBox 2 today), not waited for. |
| `--yes`, `-y` | Serve without asking first: the stack's unverified bundles, and what it downloads (the sizes are still printed, and a disk too small still refuses). |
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
| `--stop` | Stop this home's app (never a model), then exit. |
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
