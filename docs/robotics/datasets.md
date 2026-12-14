# Datasets: does my data fit this policy? dataset validate, dataset convert

Before you fine-tune a policy on your recordings, or feed it your robot's streams, check that your data has what the
policy takes: the cameras it names, enough frames per camera at sizes it accepts, the state and action groups at
their widths, an instruction. `dataset validate` reads a LeRobot dataset or a ROS 2 bag and the policy's spec, and
names every field that does not fit. `dataset convert` turns one format into the other. Both run on the CPU. Back to
the [guide](GUIDE.md).

The output below is real, from a QuietBox 2 on 2026-12-10, with two public datasets: `lerobot/svla_so101_pickplace`
(Hugging Face Hub, LeRobot v3.0, a 6-joint SO-101 arm, two AV1 video cameras) and `droid_sample` (in NVIDIA's
Isaac-GR00T repository under `demo_data/`, LeRobot v2.1 with GR00T's `meta/modality.json`).

## Against the policy that is running

With one policy served (X-VLA here), `validate` checks against it:

```console
$ tt robotics dataset validate svla_so101_pickplace
Dataset  svla_so101_pickplace
         LeRobot v3.0: 50 episodes, 11,939 frames, 30 fps; names from feature names
Policy   xvla-base-p150  http://127.0.0.1:20000  (contract reduced)
         takes 3 cameras (sides 8-4096 px), 1 state group and an instruction; returns 1 action group x 30 steps

   FIELD            DATASET HAS
✗  images.image     nothing  missing camera
✗  images.image2    nothing  missing camera
✗  images.image3    nothing  missing camera
✗  state.state      observation.state: 6 values  wrong state width
✓  instruction      1 task string, the longest 40 characters
✗  actions.actions  action: 6 values  (only one)  wrong action width
Not used: observation.images.up, observation.images.side
╭─ ✗ 5 fields of the dataset do not fit xvla-base-p150 ─────────────────────────────────────────────────────────────────╮
│                                                                                                                      │
│  images.image: missing camera; expected 1 frame(s); got nothing named image (the dataset's cameras:                  │
│  observation.images.up, observation.images.side)                                                                     │
│  …                                                                                                                   │
│  state.state: wrong state width; expected 8; got 6                                                                   │
│  actions.actions: wrong action width; expected 20; got 6                                                             │
│  → A field named differently in the dataset: tt robotics dataset validate svla_so101_pickplace --map                 │
│  images.image=KEY                                                                                                    │
│  → What the policy takes: tt robotics spec                                                                           │
│                                                                                                                      │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
```

Exit 1. This is a true misfit, not a naming problem: a 6-joint arm with two cameras against a policy that takes three
cameras and 8 state values and returns 20 action values. Every row says what the policy expects and what the dataset
has. Name the policy with `--model` (a URL or a name from `tt robotics status`) when several run.

## Against a policy's spec on disk

No policy needs to run: `--spec` takes a recording made with `tt robotics check MODEL --record DIR`, a policy's
`/info` saved as JSON, or `tt robotics spec --json` output. Save one while a policy serves, and check your data
against it later, anywhere:

```console
$ tt robotics spec xvla-base-p150 --json > xvla-spec.json
$ tt robotics dataset validate svla_so101_pickplace --spec xvla-spec.json
Dataset  svla_so101_pickplace
         LeRobot v3.0: 50 episodes, 11,939 frames, 30 fps; names from feature names
Policy   xvla-base-p150  file:xvla-spec.json  (contract reduced)
         takes 3 cameras (any size), 1 state group and an instruction; returns 1 action group x 30 steps
   …
   Frame sizes are not checked: this spec file gives them in words only. Pass the policy's /info or a recording (tt robotics check MODEL --record DIR) to check them.
```

A `spec --json` file is enough for cameras, state, actions and the instruction; when frame sizes matter, save a
recording instead (`tt robotics check MODEL --record DIR`, then `--spec DIR`).

For a policy that does not serve on your box, use a recording. The TT-Robotics repository keeps one for every catalog
bundle in `tests/fixtures/policy/` (a checkout of the repository has them; an installed `tt robotics` does not). Here
is GR00T N1.7, which does not serve on a QuietBox 2 today, run from a checkout:

```console
$ tt robotics dataset validate droid_sample --spec tests/fixtures/policy/GR00T-N1.7-3B-p150
Dataset  droid_sample
         LeRobot v2.1: 3 episodes, 844 frames, 15 fps; names from meta/modality.json
Policy   GR00T-N1.7-3B-p150  recorded:tests/fixtures/policy/GR00T-N1.7-3B-p150
         takes 2 cameras (2 frames each at steps [-15, 0]; width/height 1.686-1.814, sides 64-4096 px), 3 state groups
and an instruction; returns 3 action groups x 40 steps

   FIELD                         DATASET HAS
✗  images.exterior_image_1_left  nothing  missing camera
✗  images.wrist_image_left       nothing  missing camera
✓  state.eef_9d                  observation.state[0:9]: 9 values
✓  state.gripper_position        observation.state[9:10]: 1 value
✓  state.joint_position          observation.state[10:17]: 7 values
✓  instruction                   3 task strings, the longest 50 characters
✓  actions.eef_9d                action[0:9]: 9 values
✓  actions.gripper_position      action[9:10]: 1 value
✓  actions.joint_position        action[10:17]: 7 values
Not used: observation.images.exterior_1_left, observation.images.wrist_left
   1 of 3 task strings are empty: those episodes carry no instruction, and the policy learns them without one.
   Not needed to fit the policy: LeRobot's own loader would also want more in meta/info.json, meta/episodes_stats.jsonl, meta/stats.json (statistics and totals; dataset.bookkeeping lists them).
   The policy takes 2 frames per camera: a request at step t carries steps t-15, t (1 s apart at the dataset's 15 fps).
╭─ ✗ 2 fields of the dataset do not fit GR00T-N1.7-3B-p150 ─────────────────────────────────────────────────────────────╮
│                                                                                                                      │
│  images.exterior_image_1_left: missing camera; expected 2 frame(s); got nothing named exterior_image_1_left (the     │
│  dataset's cameras: observation.images.exterior_1_left, observation.images.wrist_left)                               │
│  images.wrist_image_left: missing camera; expected 2 frame(s); got nothing named wrist_image_left (the dataset's     │
│  cameras: observation.images.exterior_1_left, observation.images.wrist_left)                                         │
│  → Pair the fields named differently (check the pairs): tt robotics dataset validate droid_sample --spec             │
│  tests/fixtures/policy/GR00T-N1.7-3B-p150 --map                                                                      │
│  images.exterior_image_1_left=observation.images.exterior_1_left,images.wrist_image_left=observation.images.wrist_l  │
│  eft                                                                                                                 │
│  → What the policy takes: tt robotics spec --recorded tests/fixtures/policy/GR00T-N1.7-3B-p150                       │
│                                                                                                                      │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
```

The state and actions fit through `meta/modality.json`'s slices of the flat vectors. The two cameras are there under
other names, and the card suggests the pairs. Nothing is ever paired silently: you check the suggestion and pass it
with `--map FIELD=KEY` (or `FIELD=KEY[START:END]` for part of a vector; repeat it or separate pairs with commas):

```console
$ tt robotics dataset validate droid_sample --spec tests/fixtures/policy/GR00T-N1.7-3B-p150 \
    --map images.exterior_image_1_left=observation.images.exterior_1_left,images.wrist_image_left=observation.images.wrist_left
   …
✓  images.exterior_image_1_left  observation.images.exterior_1_left: 320x180 video  (--map)
✓  images.wrist_image_left       observation.images.wrist_left: 320x180 video  (--map)
   …
✓ The dataset fits GR00T-N1.7-3B-p150: every camera, state group, action group and the instruction.
```

Exit 0. Video cameras are decoded to check a real frame's size. What LeRobot's own loader would also want
(statistics, totals) is a note, not a misfit. `--json` gives the whole report (every field with `expected`, `found`
and `source`, the `errors`, the `suggest`ed pairs) as one document.

## Convert a dataset

LeRobot to a ROS 2 bag (MCAP, one file per episode):

```console
$ tt robotics dataset convert droid_sample droid-bag --to mcap
   episode 1: 167 frames
   episode 2: 266 frames
   episode 3: 411 frames
 ✓ Converting droid_sample to mcap  3 episodes, 844 frames  1.4s
✓ droid-bag  ROS 2 bag (MCAP): 3 episodes, 844 frames, 15 fps
  observation.images.exterior_1_left → /observation/images/exterior_1_left/compressed
  observation.images.wrist_left → /observation/images/wrist_left/compressed
  observation.state[0:9] → /observation/state/eef_9d
  observation.state[9:10] → /observation/state/gripper_position
  observation.state[10:17] → /observation/state/joint_position
  action[0:9] → /action/eef_9d
  action[9:10] → /action/gripper_position
  action[10:17] → /action/joint_position
Next: tt robotics dataset validate droid-bag --model MODEL
```

Cameras become `sensor_msgs/CompressedImage` topics (JPEG), state and action groups their own topics. The bag
validates the same way, with topic names in `--map`:

```console
$ tt robotics dataset validate droid-bag --spec tests/fixtures/policy/GR00T-N1.7-3B-p150 \
    --map images.exterior_image_1_left=/observation/images/exterior_1_left/compressed,images.wrist_image_left=/observation/images/wrist_left/compressed
Dataset  droid-bag
         ROS 2 bag (MCAP): 3 episodes, 844 frames, 15 fps; names from topic names
   …
✓ The dataset fits GR00T-N1.7-3B-p150: every camera, state group, action group and the instruction.
```

And back, to LeRobot v2.1 (the layout GR00T reads) or v3.0 (`--to lerobot`):

```console
$ tt robotics dataset convert droid-bag droid-v21 --to lerobot-v21
 ✓ Converting droid-bag to lerobot-v21  3 episodes, 844 frames  1.2s
✓ droid-v21  LeRobot v2.1: 3 episodes, 844 frames, 15 fps
  /observation/images/exterior_1_left/compressed → observation.images.exterior_1_left
  …
Next: tt robotics dataset validate droid-v21 --model MODEL
```

Without DST, the output goes next to the source, named `SRC-FORMAT`: `tt robotics dataset convert
svla_so101_pickplace --to mcap` wrote `svla_so101_pickplace-mcap` (50 episodes, 11,939 frames from two 640x480 AV1
cameras, in 16 s). A bag's topics are sampled at its first state topic's messages; `--fps` sets the
LeRobot frame rate written from a bag, and `--task` gives every episode an instruction when the bag has no task topic.
A half-written destination is removed if a conversion fails.

## From data to a served policy

1. Record your robot (LeRobot or a ROS 2 bag) and `validate` it against the policy you will serve, with `--map` for
   fields named differently, until it fits.
2. Fine-tune the policy on it: not on Tenstorrent hardware yet ([finetune.md](finetune.md) says what exists).
3. Serve the policy ([first-steps.md](first-steps.md)) and `check` it with an observation from your data
   (`tt robotics check MODEL --observation obs.json`).

## Reference

### `tt robotics dataset validate`

Check a dataset against a policy's spec, every mismatch named by field.

`tt robotics dataset validate [OPTIONS] PATH`. PATH is a LeRobot dataset (its directory) or a ROS 2 bag (an `.mcap`
file, a rosbag2 directory, or a directory of episodes). Exit 0 when it fits, 1 when a field does not.

| Option | What it does |
|---|---|
| `--model MODEL`, `-m` | The served policy to check against: its URL or a name from `tt robotics status` (default: the one that runs). |
| `--spec PATH` | A policy's spec on disk instead: a recording directory (`check --record`), its `/info` as JSON, or `spec --json` output. |
| `--map FIELD=KEY` | Pair a policy field (`images.CAMERA`, `state.GROUP`, `actions.GROUP`) with a dataset key named differently; `KEY[START:END]` for part of a vector. |
| `--json` | Print the report as JSON on stdout. |

### `tt robotics dataset convert`

Convert a dataset between LeRobot and ROS 2 MCAP, then check what was written.

`tt robotics dataset convert [OPTIONS] SRC [DST]`. DST defaults to `SRC-FORMAT` next to SRC.

| Option | What it does |
|---|---|
| `--to FORMAT` | Required: `lerobot` (LeRobot v3.0), `lerobot-v21` (v2.1, the layout GR00T reads) or `mcap` (ROS 2 MCAP, one file per episode). |
| `--map FIELD=KEY` | Name or slice a field on the way, as in `validate`. |
| `--task TEXT` | The instruction of every episode, when the source has none (a bag without a task topic). |
| `--fps N` | Frames per second of a LeRobot dataset written from a bag (default: the rate of its first state topic). |
| `--json` | Print the result as JSON on stdout. |
