# The policy-server contract

One HTTP contract for every robot policy TT-Robotics talks to. `tt robotics spec`, `check` and `bench` read only
this contract, so a new policy needs no code in TT-Robotics: it serves these endpoints and every command works.

The shape is the one the GR00T bundles already serve (`changh95/GR00T-N1.5-3B-p150`, `N1.6`, `N1.7`: one server,
`gr00t_p150`). The machine-checkable form is the JSON Schemas in [`schemas/policy-server/`](../schemas/policy-server/),
generated from `backend/tt_robotics/robotics/policy/contract.py`; a test fails when the two drift. A server may send
more fields than this page names; clients ignore them.

| Endpoint | Required | Answer |
|---|---|---|
| `GET /health` | yes | `{"status": "ok" \| "starting", "model", "device"}` |
| `GET /info` | yes | what a request carries and what comes back (`inputs`), how to read the answer (`outputs`) |
| `GET /demo` | recommended | a request that passes, and the output it should give |
| `POST /predict` | yes | one observation in, one chunk of actions out, with `timing_ms` |
| `POST /reset` | optional | clears any state the policy keeps between requests; 404 when it keeps none |

## `GET /health`

```json
{"status": "ok", "model": "GR00T-N1.7-3B-p150", "device": "blackhole:3"}
```

`status` is `"ok"` once `/predict` answers and `"starting"` before (a server may also answer 503 while it starts).
`device` says where the policy runs: `"blackhole:<chip>"` on a Tenstorrent chip, `"cpu"` for a host-only server.

## `GET /info`

```jsonc
{
  "model": "NVIDIA Isaac GR00T N1.7-3B",          // display name (required)
  "name": "GR00T-N1.7-3B-p150",                   // bundle or package name
  "status": "ok",
  "inputs": {                                     // required
    "embodiment": "oxe_droid_relative_eef_relative_joint",
    "cameras": ["exterior_image_1_left", "wrist_image_left"],   // names, model order; [] = no images
    "frames_per_camera": 2,                       // frames per camera, oldest first
    "video_delta_indices": [-15, 0],              // frame offsets in dataset steps (one per frame)
    "fps": 15,                                    // dataset steps per second (optional; gives seconds)
    "canonical_image_hw": [180, 320],             // [height, width] the model was validated at
    "image_side_bounds": [64, 4096],              // [min, max] px for either side
    "frame_sizes": {"accepted_aspect_ratio_w_over_h": [1.686, 1.814], "rule": "..."},
    "state_groups": {"eef_9d": 9, "gripper_position": 1, "joint_position": 7},   // group -> width, model order
    "state_steps": 1,                             // rows per state group
    "state_units": {"joint_position": "rad"},     // optional, group -> units or convention
    "max_instruction_chars": 2000,
    "instruction_token_budget": 51,
    "action_groups": {"eef_9d": 9, "gripper_position": 1, "joint_position": 7},  // required, group -> width
    "action_horizon": 40,                         // required, actions per group in one chunk
    "action_units": {"joint_position": "rad, absolute"}         // optional
  },
  "outputs": {
    "actions": "what the actions mean, in words (units, absolute or relative)",
    "timing_ms": ["decode", "encode", "device", "decode_actions", "total"]
  },
  "notes": ["anything a user must know before trusting the numbers"]
}
```

Required in `inputs`: `cameras`, `state_groups`, `action_groups`, `action_horizon` (`frames_per_camera` defaults to
1, `state_steps` to 1). Everything else is optional; `spec` shows what is there. `fps`, `state_units` and
`action_units` are this contract's additions to the GR00T shape: a server that adds them lets `spec` print frame
spacing in seconds and units per group, and `bench` the chunk's duration.

## `POST /predict`

Request (one observation, batch 1):

```jsonc
{
  "images": {"exterior_image_1_left": ["<base64 PNG/JPEG, t-15>", "<base64, t>"],
             "wrist_image_left":      ["<base64, t-15>", "<base64, t>"]},     // one string when 1 frame
  "state": {"eef_9d": [9 floats], "gripper_position": [1 float], "joint_position": [7 floats]},
  "instruction": "Put the blue block in the green bowl"
}
```

- `images`: exactly the cameras of `inputs.cameras`, each with `frames_per_camera` frames, oldest first.
- `state`: exactly the groups of `inputs.state_groups`, each `width` floats, or `state_steps` rows of them.
- `instruction`: required; a policy that does not use one accepts and ignores it (and says so in `notes`).
- A server may take more fields (`seed`, `noise`, `embodiment`, ...); clients send them only when they come from
  the server's own `/demo`.

Answer:

```jsonc
{
  "actions": {"eef_9d": [[9 floats] x 40], "gripper_position": [[1 float] x 40], "joint_position": [[7 floats] x 40]},
  "action_horizon": 40,
  "timing_ms": {"decode": 10.0, "encode": 28.4, "device": 66.3, "decode_actions": 3.3, "total": 108.1}
}
```

- `actions`: every group of `inputs.action_groups`, `action_horizon` rows of `width` values, in the units `/info`
  names. A width-1 group may be a flat list of `action_horizon` values.
- `timing_ms.total` (required): the server's time for the request. `timing_ms.device` (recommended): the part spent
  on the device (upload, run, readback). Other keys are the server's own breakdown.
- A request that does not fit `/info` answers **400** with a JSON body whose `detail` names the field in quotes or
  brackets (`state 'joint_position' must be (1, 7)`, `images[wrist_image_left]: cannot decode`); `check` reports
  the refusal against that field. 422 for a body of the wrong JSON types, 503 while starting.

## `GET /demo`

```jsonc
{"request": { /* a /predict body that passes */ },
 "expected": {"actions": { /* the chunk it should return */ },
              "gates": {"smoke_pcc_min_actions": 0.999}}}         // optional, default 0.999
```

`expected` is optional. When it is there, `check` sends `request` and compares the answer with `expected.actions`:
the Pearson correlation over all values of all groups must reach `gates.smoke_pcc_min_actions`, and the largest
absolute difference is reported. GR00T ships its fp32 reference output and the noise that makes the run
deterministic.

## What the commands print with `--json`

These shapes are stable: fields may be added, none renamed or removed.

`tt robotics spec --json`:

```jsonc
{"model": "NVIDIA Isaac GR00T N1.7-3B", "name": "GR00T-N1.7-3B-p150", "url": "http://127.0.0.1:21030",
 "contract": "full",                               // "full", or "reduced" through an adapter
 "embodiment": "oxe_droid_relative_eef_relative_joint",
 "cameras": [{"name": "exterior_image_1_left", "frames": 2, "offsets_steps": [-15, 0], "spacing_s": null,
              "size": "landscape, width/height 1.686-1.814 (16:9), sides 64-4096 px", "canonical_wh": [320, 180]}],
 "state": [{"name": "eef_9d", "width": 9, "units": null, "steps": 1}],
 "instruction": {"max_chars": 2000, "token_budget": 51},
 "actions": [{"name": "eef_9d", "width": 9, "units": null, "steps": null}],
 "horizon": 40, "fps": null, "chunk_s": null, "notes": ["actions: ..."]}
```

`tt robotics check --json` (exit 0 when `ok`, 1 otherwise):

```jsonc
{"ok": true, "url": "...", "model": "GR00T-N1.7-3B-p150", "contract": "full",
 "request": "demo",                                // "demo" or "observation"
 "sent": true, "shape_ok": true, "finite": true,
 "matches_expected": true, "pcc": 0.99998, "pcc_min": 0.999, "max_abs_err": 0.0124,   // null without expected
 "horizon": 40, "actions": {"eef_9d": [40, 9], "gripper_position": [40, 1], "joint_position": [40, 7]},
 "errors": [{"field": "images.wrist_image_left", "problem": "missing camera", "expected": "2 frame(s)", "got": "nothing"}],
 "timing_ms": {"client": 93.7, "server": 88.2, "device": 52.4},
 "curl": "curl -sS -X POST http://127.0.0.1:21030/predict -H 'Content-Type: application/json' --data-binary @/path/predict-127.0.0.1-21030.json",
 "payload": "/path/predict-127.0.0.1-21030.json", "payload_format": "contract",   // "server" through an adapter
 "off_contract": [],      // what is of another shape: "/info", "/demo", "/predict" (its request), "/predict answer"
 "starting": false,       // true: the server says it is still starting; nothing was checked
 "notes": []}
```

`tt robotics bench --json`:

```jsonc
{"model": "GR00T-N1.6-3B-p150", "url": "...", "contract": "full", "n": 50, "rate_hz": null, "achieved_hz": 20.1,
 "errors": 0,
 "latency_ms": {"client": {"p50": 49.8, "p95": 53.8, "max": 61.0, "mean": 50.2, "n": 50},
                "server": {...}, "device": {...}},                // device: null when the server reports none
 "horizon": 16,
 "control": {"latency_ms": 53.8, "horizon": 16, "execute": 16, "requery_hz": 18.59, "supported_control_hz": 297.4,
             "at_hz": {"control_hz": 20, "chunk_s": 0.8, "stale_actions": 2, "fresh_actions": 14, "keeps_up": true,
                       "blocking_hz": 18.74},                    // null without --control-hz or inputs.fps
             "explain": "One chunk per 54 ms ..."},
 "load": false, "loaded": null,                                  // --load: the same measurement under load (at most
 "notes": []}                                                    // --load-seconds, default 60; "n" = what completed,
                                                                 // "stopped_early"), its control, and what the load was
```

How the control rate is worked out (`robotics/policy/bench.py`): L is the p95 client round trip (what a robot
loop waits for a chunk), H the horizon, K the actions executed per chunk (`--execute`, default H), f the robot's
control rate (`--control-hz`, default `inputs.fps`).

- `requery_hz` = 1000 / L: fresh chunks per second, one request at a time.
- `supported_control_hz` = K x `requery_hz`: asking for the next chunk while executing the current one
  (pipelined), the loop never runs out of actions up to this many actions per second.
- `stale_actions` = ceil(L x f / 1000): pipelined at f, the actions of a new chunk that are already in the past
  when it arrives (the loop skips them); `fresh_actions` = H - `stale_actions`.
- `blocking_hz` = K / (K / f + L / 1000): asking, waiting, then executing K actions, the robot averages this
  rate, pausing L every K / f seconds.

`errors[].field` names the request field (`images.<camera>`, `images.<camera>[i]`, `state.<group>`,
`instruction`), the answer (`actions.<group>`, `response.<field>`) or the endpoint (`/health`, `info.<field>`,
`demo.<field>`). The problems a wrong observation gives: `missing camera`, `unexpected camera`, `wrong number of
frames`, `wrong frame size`, `frames differ in size`, `not a base64 PNG or JPEG image`, `missing state group`,
`unexpected state group`, `wrong state width`, `wrong number of state steps`, `non-finite value`, `missing
instruction`, `instruction too long`; a refusal: `refused by the server (HTTP 400)`.

## Checking a server

```bash
tt robotics check http://127.0.0.1:21030              # its /demo request, compared with its expected output
tt robotics check URL --observation obs.json          # your own request, checked against /info before it is sent
tt robotics check URL --print                         # also print a curl that sends the same bytes
tt robotics check URL --record DIR                    # save health/info/demo/predict.json ...
tt robotics check --recorded DIR                      # ... and check them later, without the server or a chip
tt robotics spec --recorded DIR                       # the spec of a recording
```

`tests/fixtures/policy/<bundle>/` holds such a recording for each Hub bundle, with `source.json` saying whether it
was recorded from a running server or derived from the bundle's code. `backend/tests/test_policy.py` runs the
device-free check on every one of them.

## Servers that do not follow it yet: X-VLA

`changh95/xvla-base-p150` answers `/info` in prose, takes a list of 1 or 3 images and a flat state list, returns a
`[30 x 20]` array in raw model space, has `/reset` but no `/demo`, and reports `timing_ms.inference` instead of
`device`. TT-Robotics reads it through one documented adapter (`robotics/policy/adapter.py`), recognised by the
shape of its `/info`, never by name. Everything it prints says `contract: reduced`, and:

- cameras `image`, `image2`, `image3` (one frame each, any size), state `state` (8 of up to 20 values), actions
  `actions` (20 wide, ee6d raw model space, not robot units), horizon 30;
- the demo request is made by the adapter (a grey frame in every view, zero state, "push the T"); there is no
  expected output to compare with;
- `device` time is X-VLA's `inference`: the policy call, including the vision encoder that runs on the host CPU.
- `check --print` writes the request as X-VLA receives it (its own format, `payload_format: "server"`), so that
  payload works with curl but not with `--observation`, which takes the contract's format.

A patch that brings the bundle onto the contract is prepared for its author; once a bundle serves `inputs` in
`/info`, the adapter steps aside by itself.

## Servers that do not follow it: what the commands say

A server can follow part of the contract and not the rest. `changh95/RLDX-1-PT-p150` and `RLDX-1-PT-IMG-p150` serve a
structured `/info`, so `spec` reads them, but their `/demo` and `/predict` name the request's fields `video` and
`language` where the contract has `images` and `instruction`. `check` and `bench` then end in one card that says the
server does not follow the contract, which of its answers do not (field by field, or the field names its `/predict`
wants and refuses), what that means for the commands, and where to go next: this page, and the bundle's model card for
its own request format. Exit 1. `tt robotics list` says the same per policy before anything is served, in its
**CONTRACT** column: `yes`, `adapter` (read through the adapter above), `no`, or `unknown` for a policy TT-Robotics has
not looked at (serve it and run `tt robotics check`).

Only a server of another shape gets that card: no `/info`, an `/info` or `/demo` the schemas reject, a `/predict` that
refuses the contract's field names, or an answer the schema rejects (then the card says the request was taken, so
`bench` still times it). Another HTTP error is a failing server, and the commands say which endpoint failed. A server
that says it is still starting (`"starting"` in `/health` or `/info`, or 503 from any endpoint) gets "NAME is still
starting" from `spec`, `check` and `bench`, with when to try again. An answer in the contract's shape that disagrees
with `/info` (another horizon, a missing group, the wrong width) is what `check` is for: its usual report, field by
field.

## The reference server

`python -m tt_robotics_sim.serve --policy best.pt` (and `tt-robotics deploy`) serves a policy trained in the Robot
Lab on this contract: no cameras, one state group `obs`, actions `tcp_delta` (3), `yaw_delta` (1), `gripper` (1),
a 30 Hz chunk, a `/demo` with the training framework's own output. It runs on the host CPU, says `device: "cpu"`, and
is TT-Robotics' always-available target for the contract's tests; it is not a Tenstorrent bundle.
