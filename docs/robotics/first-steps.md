# First steps: list, serve, spec, check, bench

From a box with nothing of yours running to a policy you have served, understood, checked and measured. About ten
minutes, most of it the first download. Every output below is real, from a QuietBox 2 (2026-12-10 and 2026-12-14).
Back to the [guide](GUIDE.md).

You need Tenstorrent's `tt` with the `robotics` command. Until a tt-cli release includes it (it is ready but not
released yet), install TT-Robotics from a checkout of this repository ([CONTRIBUTING.md](../../CONTRIBUTING.md)) and
type `.venv/bin/tt-robotics` there for `tt robotics`; it then keeps its state in the checkout, not in
`~/.tt-robotics`.

## 0. What does this box run?

Start with `tt robotics` alone. It lists what each chip runs, the web app's address (and the `ssh -L` line for your
laptop when you are logged in over SSH), and three commands to try:

```console
$ tt robotics
TT-Robotics 2.1.0b1 (15b5f50) · robot policies on Tenstorrent

Running on this box
  chip 0  vision          HaMeR, Gaze-LLE, RF-DETR, VGGT-1B          reference app
  chip 1  speech          Whisper large-v3, S2 Pro, MiniMax Music 3  reference app
  chip 2  llm             jashansinghTT/gpt-oss-20b-blackhole-fast   reference app
  chip 3  xvla-base-p150  changh95/xvla-base-p150                    policy
  Free chips: none · health and endpoints: tt robotics status
  …
Try
  tt robotics spec xvla-base-p150   what the policy takes and returns
  tt robotics check xvla-base-p150  send it its demo request and check the answer
  tt robotics bench xvla-base-p150  measure its latency
```

On this box every chip is busy: the reference app's models on chips 0-2 and X-VLA on chip 3. If a policy already
serves, you can go straight to step 3; this walkthrough starts from the catalog.

## 1. See what you can serve

```console
$ tt robotics list
 ✓ tt's model catalog  17 robotics models for p300x2  2.5s
MODEL                                  NAME                               ROLE        HARDWARE     CACHED  VERIFIED       CONTRACT
changh95/diffusion-planner-p150        diffusion planner                  policy      p150         no      unverified     unknown
changh95/GR00T-N1.5-3B-p150            GR00T N1.5 3B                      policy      p150         yes     ! never ready  yes
changh95/GR00T-N1.6-3B-p150            GR00T N1.6 3B                      policy      p150         yes     ! never ready  yes
changh95/GR00T-N1.7-3B-p150            GR00T N1.7 3B                      policy      p150         yes     ! never ready  yes
changh95/meteor-p150                   meteor                             policy      p150         no      unverified     unknown
changh95/pi05-base-p150                pi05 base                          policy      p150         no      unverified     unknown
changh95/pi05-base-p300x2              pi05 base                          policy      p300,p300x2  no      unverified     unknown
changh95/rdt2-base-p150                rdt2 base                          policy      p150         no      unverified     unknown
changh95/RLDX-1-PT-IMG-p150            RLDX 1 PT IMG                      policy      p150         no      ✓ verified     no
changh95/RLDX-1-PT-p150                RLDX 1 PT                          policy      p150         no      ✓ verified     no
changh95/vla-jepa-base-p150            vla jepa base                      policy      p150         no      unverified     unknown
changh95/xvla-base-p150                xvla base                          policy      p150         yes     ✓ verified     adapter
changh95/hamer-p150                    HaMeR                              perception  p150         yes     ✓ verified     -
changh95/gaze-lle-p150                 Gaze-LLE                           perception  p150         yes     ✓ verified     -
changh95/rf-detr-p150                  RF-DETR                            perception  p150         yes     ✓ verified     -
changh95/vggt-1b-p150                  VGGT-1B                            perception  p150         yes     ✓ verified     -
jashansinghTT/cohost-speech-blackhole  Whisper large-v3 (Speech co-host)  perception  p150         yes     unverified     -
! never ready: GR00T N1.5 3B, GR00T N1.6 3B and GR00T N1.7 3B are verified, but on this box (p300x2) they stall while loading and
  never report ready. A policy that does: tt robotics serve changh95/xvla-base-p150
   An unverified bundle asks for confirmation before it serves (--yes skips it).
   CONTRACT: can spec, check and bench test it (adapter: through an adapter; unknown: not checked yet).
   From tt model list --include-unverified --json --hw p300x2, read just now (--refresh reads it again).
→ Serve one: tt robotics serve MODEL
```

The rows are tt's own catalog (`tt model list`), filtered to the bundles the Hugging Face Hub tags `robotics`, so
`tt robotics list` and `tt model list` never disagree. **ROLE** `policy` is a robot policy (observations in, actions
out); `perception` is a model the reference app uses to see and hear. **HARDWARE** `p150` is one Blackhole chip, so
it runs on any one chip of a QuietBox 2's two p300c cards. **CACHED** `yes` means the weights are already on this box.
**VERIFIED** comes from tt's catalog; an unverified bundle asks before it serves. **! never ready** marks a verified
bundle that does not become ready on this kind of box today, and the line under the table says what happens and which
policy to serve instead; `--json` has it as `known_issue`. **CONTRACT** says whether `spec`, `check` and `bench` can
test the policy: `yes` it follows the [policy-server contract](../POLICY-SERVER.md), `adapter` it is read through
TT-Robotics' adapter (X-VLA), `no` they cannot (RLDX-1 today: its server names the request's fields its own way),
`unknown` TT-Robotics has not looked at it.

`--cached` shows only what is on the box, `--all` adds bundles built for other devices, `--refresh` reads tt's catalog
again (a copy is kept for ten minutes, and read again sooner after a serve or a `tt model pull`, so CACHED is current),
and `--json` gives the same rows to a script:

```console
$ tt robotics list --json
{"models": [{"id": "changh95/diffusion-planner-p150", "name": "diffusion planner", "role": "policy",
  "hardware": ["p150"], "runs_here": true, "cached": false, "verified": false, "source": "HuggingFace",
  "size_gb": null, "command": "tt robotics serve changh95/diffusion-planner-p150", "known_issue": null,
  "contract": "unknown"}, …],
 "catalog": {"device": "p300x2", "command": "tt model list --include-unverified --json --hw p300x2",
  "fetched_at": 1796938665.29, "age_s": 0.7, "stale": false, "error": null, "filter": "pipeline_tag"}}
```

(Wrapped here; the real output is one document.)

**Which policy to pick on a QuietBox 2 today.** The three GR00T bundles are verified, but on this box they stall
while loading (the bundles' author has the details): `list` marks them "never ready", `serve` says so before it
starts one, and the hints name X-VLA instead. This walkthrough uses X-VLA (`changh95/xvla-base-p150`), which serves
on one chip in about a minute.

## 2. Serve it

`tt robotics serve MODEL` looks before it starts anything. A name that is neither in tt's catalog nor on the Hugging
Face Hub is refused with the closest one tt lists (`No bundle named changh95/xvla-base-p15O … Did you mean
changh95/xvla-base-p150?`). A model that already serves is not started twice: serve says where it answers and how it
is, and exits 0. On this box X-VLA was already on chip 3:

```console
$ tt robotics serve changh95/xvla-base-p150
 ○ xvla-base-p150 is already serving on chip 3: http://127.0.0.1:20000 (ready)
   Nothing was started: it serves already.
→ See what runs: tt robotics status
→ Its log: tt robotics logs xvla-base-p150 --follow
→ What it takes and returns: tt robotics spec xvla-base-p150
→ Send it its demo request: tt robotics check xvla-base-p150
→ Measure it: tt robotics bench xvla-base-p150
→ Stop it: tt robotics stop xvla-base-p150
$ echo $?
0
```

Then the chips: without `--device-id` it picks the first free chip and port and says which; with `--device-id N` it
refuses a chip another model holds, names that model and how to free the chip, and starts nothing. Without
`--device-id` and with no chip free, it lists every chip's model with the command that frees it, and starts nothing
either. If the policy you want is already in `tt robotics status`, it is served: go on to step 3. Otherwise
free a chip you are allowed to use with `tt robotics stop NAME` ([run.md](run.md#stopping-a-model)). Here X-VLA was
stopped and served again, and serve picked the chip that had just been freed:

```console
$ tt robotics stop xvla-base-p150
   Running: tt model stop changh95/xvla-base-p150
Stopping changh95/xvla-base-p150 via tt-model …
stopping tt-model-xvla-base-p150-default…
✓ stopping tt-model-xvla-base-p150-default  clean shutdown  2.8s
  ✓ stopped 1 container(s)
$ tt robotics serve changh95/xvla-base-p150 --yes
 ✓ preflight  tt serves it on chip 3, port 20000 (picked: the first free chip and port)
   Running: tt serve changh95/xvla-base-p150 --yes
  ○ changh95/xvla-base-p150 is in the community catalog — serving it with tt-model
✓ Container runtime  docker
✓ Resolving tt-model  d121c50
  ○ Raw output: tt model logs changh95/xvla-base-p150 --follow
  ✓ weights lerobot/xvla-base@cdb7964e  /home/you/.cache/huggingface/hub/models--lerobot--xvla-base/snapshots/cdb7964e…
  ✓ host ready  docker 29.8.0 · tt devices · hugepages
  ✓ image tt-model/xvla-base-p150:7861d179766c
  ✓ container started
  ✓ server started
  ✓ Tenstorrent device opened
  ✓ endpoint answering
╭─ changh95/xvla-base-p150 ready ────────────────────────────────────────────╮
│                                                                            │
│  endpoint  http://127.0.0.1:20000                                          │
│  health    curl http://127.0.0.1:20000/health                              │
│                                                                            │
│  Ready in 22.3s · via tt-model                                             │
│  Logs · tt model logs changh95/xvla-base-p150 --follow                     │
│  Stop · tt model stop changh95/xvla-base-p150                              │
│                                                                            │
╰────────────────────────────────────────────────────────────────────────────╯
→ See what runs: tt robotics status
→ Its log: tt robotics logs changh95/xvla-base-p150 --follow
→ What it takes and returns: tt robotics spec changh95/xvla-base-p150
→ Send it its demo request: tt robotics check changh95/xvla-base-p150
→ Measure it: tt robotics bench changh95/xvla-base-p150
→ Stop it: tt robotics stop changh95/xvla-base-p150
```

(`--yes` changes nothing for X-VLA, a verified bundle; this run passed it because it had no terminal to answer a
question.) Ready in 22 seconds from the cache; the first serve on this box took 66 seconds, compiling the model's
kernels. The lines after the ready card are the next steps, which are the rest of this walkthrough.

After the chip check, `tt robotics serve` runs `tt serve` with the same flags, so the boot checklist, the confirmation
for an unverified bundle and the ready card are tt's own; then it prints the next steps for a robot policy. The first
serve downloads the bundle's image and weights (3.5 GB of weights for X-VLA); later ones start from the cache. Useful
flags:

- `--dry-run` makes the same chip check, then shows tt's plan and the command, and runs nothing.
- `--yes` serves an unverified bundle without asking (without a terminal, or with `--json`, an unverified bundle is
  refused unless you pass it).
- `--detach` returns once the container is up, without following the boot.
- `--offline` uses only what is cached here.
- `--profile` picks a bundle profile other than its default; anything else after MODEL goes to `tt serve` as typed.

## 3. What it takes and what it returns

```console
$ tt robotics spec
xvla-base-p150  http://127.0.0.1:20000  (contract: reduced)
  X-VLA (lerobot/xvla-base): Florence-2 + SoftPromptedTransformer VLA, base checkpoint

Cameras (3)
  image   1 frame · any size, sides 8-4096 px
  image2  1 frame · any size, sides 8-4096 px
  image3  1 frame · any size, sides 8-4096 px

State (8 values)
  state    8  robot proprio state, 8 values (the server takes 1 to 20)

Instruction
  free text

Actions (30 per chunk)
  actions   20  raw model space (ee6d: two slots of xyz 3, rotation 6, gripper 1), not robot units

Notes
  · Base (non-fine-tuned) checkpoint: no dataset stats ship, so actions are raw model-space ee6d values (xyz, 6-D
    rotation, gripper, padding) and are not directly usable on a robot.
  · num_denoising_steps=1 costs <0.05% open-loop PCC vs 10 steps; closed-loop use usually wants 4-10.
  · X-VLA through TT-Robotics' adapter (reduced contract): its server does not publish structured inputs or a demo.
  · timing_ms.device is X-VLA's timing_ms.inference: the policy call, including the vision encoder on the host CPU.
  · The demo request is made by the adapter (a grey frame in every view, zero state); there is no expected output.

→ tt robotics check http://127.0.0.1:20000
```

This is what your robot has to send and what it gets back, read from the policy's own `/info`: the cameras by name
with how many frames each and what sizes it accepts, the state groups and their widths, and the action groups with
the chunk length (the horizon). A GR00T N1.7 server, for comparison, asks for 2 cameras with 2 frames each (15 steps
apart) and returns 40 actions per chunk; N1.5 and N1.6 take 1 camera and return 16. Read the notes before you trust
a number: here they say the actions are not robot units and that part of the "device" time is the host CPU.

`contract: reduced` means the server does not follow the [policy-server contract](../POLICY-SERVER.md) yet and
TT-Robotics reads it through its one adapter; a server on the contract shows `contract: full`.

With one policy running, MODEL can be left out. Otherwise name it as `tt robotics status` does (`xvla-base-p150`),
by its bundle id, or by URL (`tt robotics spec http://127.0.0.1:20000`). With none running, `spec` says so and
points to `tt robotics serve`. `--json` prints the same as one document (its shape is in
[POLICY-SERVER.md](../POLICY-SERVER.md#what-the-commands-print-with---json)).

## 4. Send it one request

```console
$ tt robotics check
✓ xvla-base-p150  http://127.0.0.1:20000  (contract: reduced)
  request   the server's demo request
  actions   actions 30x20
  finite    yes
  expected  none shipped by the server
  timing    client 226.28 ms · server 222.22 ms · device 218.31 ms
  · X-VLA through TT-Robotics' adapter (reduced contract): its server does not publish structured inputs or a demo.
  · timing_ms.device is X-VLA's timing_ms.inference: the policy call, including the vision encoder on the host CPU.
  · The demo request is made by the adapter (a grey frame in every view, zero state); there is no expected output.
  payload   ~/.tt-robotics/data/policy/predict-127.0.0.1-20000.json
```

`check` sends the server's demo request and checks the answer: every action group is there with the right width,
the chunk has the horizon's length, every value is finite. When the server ships an expected output (GR00T does), it
also compares the two. `timing` splits the time three ways: **client** is the whole round trip your code sees,
**server** is the server's own time for the request, **device** the part it reports for the model itself.

Now send your own observation, in the contract's format ([`POST /predict`](../POLICY-SERVER.md#post-predict)):
every camera `spec` lists as a base64 PNG or JPEG, every state group as a list of floats of its width, and an
instruction. For X-VLA:

```json
{"images": {"image": "<base64 PNG>", "image2": "<base64 PNG>", "image3": "<base64 PNG>"},
 "state": {"state": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]},
 "instruction": "push the T into the target"}
```

On a robot the images are your cameras' frames (`base64 -w0 frame.png`). To try it without one, this writes
`obs.json` with grey frames, and `obs-wrong.json` with one camera missing and 7 state values instead of 8:

```console
$ python3 - <<'PY'
import base64, json, struct, zlib
def png(w=224, h=224):  # a grey frame; send your cameras' frames instead
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    rows = (b'\x00' + b'\x80\x80\x80' * w) * h
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))
img = base64.b64encode(png()).decode()
obs = {'images': {'image': img, 'image2': img, 'image3': img},
       'state': {'state': [0.0] * 8}, 'instruction': 'push the T into the target'}
json.dump(obs, open('obs.json', 'w'))
del obs['images']['image3']; obs['state']['state'] = [0.0] * 7      # one camera missing, 7 state values
json.dump(obs, open('obs-wrong.json', 'w'))
PY
```

Then send it:

```console
$ tt robotics check xvla-base-p150 --observation obs.json
✓ xvla-base-p150  http://127.0.0.1:20000  (contract: reduced)
  request   your observation
  actions   actions 30x20
  finite    yes
  timing    client 535.87 ms · server 530.14 ms · device 527.7 ms
  …
```

A wrong observation fails before anything is sent, naming each field. `obs-wrong.json` has one camera missing and 7
state values instead of 8:

```console
$ tt robotics check xvla-base-p150 --observation obs-wrong.json
✗ xvla-base-p150  http://127.0.0.1:20000  (contract: reduced)
  request   your observation (not sent)
  ✗ images.image3  missing camera; expected 1 frame(s); got nothing
  ✗ state.state  wrong state width; expected 8; got 7
  …
  · the observation does not fit /info; nothing was sent
$ echo $?
1
```

`--print` adds a curl command that sends the same bytes, to paste into a shell or a bug report:

```console
$ tt robotics check xvla-base-p150 --print
…
curl -sS -X POST http://127.0.0.1:20000/predict -H 'Content-Type: application/json' --data-binary @/home/you/.tt-robotics/data/policy/predict-127.0.0.1-20000.json
(The payload is this server's own request format, through the adapter: --observation takes the contract's format.)
```

`--record DIR` saves the server's answers (`health.json`, `info.json`, `predict.json`, and `demo.json` when it has
one); `--recorded DIR` checks them later without the server or a chip, and `tt robotics spec --recorded DIR` reads
the spec from them. That is how this repository tests every bundle without hardware.

## 5. Measure it

```console
$ tt robotics bench
 ✓ 50 queries back to back to http://127.0.0.1:20000  6.2s
✓ xvla-base-p150  http://127.0.0.1:20000  (contract: reduced)
  50 queries back to back (8.58/s), 0 error(s)
  latency ms        p50      p95      max
  client          113.2    146.0    182.9
  server          110.9    143.2    181.1
  device          108.6    138.1    179.0
  control     6.85 fresh chunks/s of 30 actions; executing 30 per chunk keeps up with 206 actions/s (pipelined)
  · X-VLA through TT-Robotics' adapter (reduced contract): its server does not publish structured inputs or a demo.
  · timing_ms.device is X-VLA's timing_ms.inference: the policy call, including the vision encoder on the host CPU.
  · The demo request is made by the adapter (a grey frame in every view, zero state); there is no expected output.
```

50 requests back to back after 3 warm-ups: a median round trip of 113 ms, of which 109 ms is the policy call. With 30
actions per chunk, one chunk every 146 ms (the p95) feeds a robot at up to 206 actions per second if it asks for the
next chunk while executing the current one. Give it your robot's control rate (`--control-hz 10`) and it also says
how many actions of each chunk arrive too late at that rate and what the robot averages if it waits for each chunk.

[Reading `bench`](bench.md) explains every line, the options, and `--load` (the same measurement while the
perception models and the host CPU are busy).

## Next

- See what runs, read a model's log, stop it: [run.md](run.md).
- Drive a simulated arm with a served policy, or see why one is refused (X-VLA is): [sim.md](sim.md). Check your
  recordings against it: [datasets.md](datasets.md).
- Serve a policy and the perception models together from one file: [stacks.md](stacks.md).

## Reference

### `tt robotics list`

Robotics models you can serve on this box, from tt's catalog.

`tt robotics list [OPTIONS]`

| Option | What it does |
|---|---|
| `--all` | Every robotics model on every device, not just this box's. |
| `--cached` | Only models whose weights are on this box. |
| `--refresh` | Read tt's catalog again now (a copy is kept for 10 minutes). |
| `--json` | Print the list as JSON on stdout. |

### `tt robotics serve`

Serve a model on this box's chips: `tt serve MODEL` with the same flags.

`tt robotics serve [OPTIONS] [MODEL]`. MODEL is a model from `list` (a bundle id), a tt catalog name, or a local
package's `tt_kernel_manifest.json`. Any other `tt serve` or tt-model flag after MODEL is passed on as typed.

| Option | What it does |
|---|---|
| `--device-id N`, `--chips N` | The chip(s) to serve it on: 3, or 0,1 for a two-chip bundle (default: the first free ones). `--chips` is the same, as `train` names it. |
| `--port N` | Host port for its API (default: the first free one from 20000). |
| `--profile NAME` | A bundle profile other than its default. |
| `--yes`, `-y` | Serve an unverified bundle without asking (tt asks otherwise); with `--stack`, the stack's unverified bundles. |
| `--dry-run` | Show tt's plan and the command, run nothing. |
| `--detach` | Return once the container is up, without following the boot. |
| `--offline` | Use only what is cached here; never download. |
| `--json` | Print the result as JSON on stdout. |
| `--stack NAME` | Serve a stack instead: a built-in one by name (`reference`, `policy-perception`), or a tt-model deployment file ([stacks.md](stacks.md)). |
| `--keep-going` | With `--stack`: keep the instances that came up when another fails. |

### `tt robotics spec`

What a served policy expects and returns: cameras, frames, sizes, state, instruction, actions, horizon.

`tt robotics spec [OPTIONS] [MODEL]`. MODEL is a policy's URL or a name from `tt robotics status`; by default the one
that runs.

| Option | What it does |
|---|---|
| `--recorded DIR` | Read a recording's `info.json` (`check --record`) instead of a server. |
| `--json` | Print the spec as JSON on stdout. |

### `tt robotics check`

Send one observation and check the answer: action groups, widths, horizon, finite values, timing.

`tt robotics check [OPTIONS] [MODEL]`. Exit 1 when the check fails.

| Option | What it does |
|---|---|
| `--observation FILE`, `-o` | Send this `/predict` body (JSON, the contract's format) instead of the server's demo request. |
| `--print` | Print a curl command that sends the same request. |
| `--record DIR` | Save the server's responses to this directory (for `--recorded`). |
| `--recorded DIR` | Check recorded responses (`health/info/demo/predict.json`) instead of a server. |
| `--json` | Print the result as JSON on stdout. |
