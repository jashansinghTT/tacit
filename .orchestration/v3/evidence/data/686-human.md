# DEVSTACK-686 human pass: `tt robotics dataset validate|convert`, `finetune`

Card `data`, 2026-12-10, 20:26-20:30 UTC (times from `date -u`, each command's in the raw log). A fresh `bash -l`, only
the commands `--help` documents (no walkthrough exists yet; docs owns them). The build under test is this branch's own
`tt-robotics` (`~/tacit-wt/v3-data/.venv/bin`, v3/data dd8914c, and the fixes below made during the pass, committed as cd51e42 and 9caf8fb); the team's integration tt installs
main, which does not have it yet. Scratch dir `/tmp/claude-1002/hp`: copies of the dataset fixtures, of policy's
reference checkpoint and of the LeRobot dataset it was trained on. Everything read-only toward the box: the served
policies were only asked their `/info` (no `/predict`, no chip touched). Raw output: `686-human-raw.txt`.

What served at the time: X-VLA (`changh95/xvla-base-p150`) on chip 3, `http://127.0.0.1:20000`, ready (policy's);
the CPU reference policy server on 127.0.0.1:8751, started by me for this pass (`python -m tt_robotics_sim.serve
--policy best.pt`, as docs/POLICY-SERVER.md says) and stopped after. GR00T N1.5-1.7 do not start on this box (policy,
`bundles-on-qb2.md`), so GR00T N1.7's recorded `/info` (a recording, as `check --record` writes) stood in for it.

| # | Done means | What I did | Result |
|---|---|---|---|
| 686.1 | Validates a LeRobot dataset and a ROS bag against a served model's spec, mismatches by field | **Served X-VLA**: `dataset validate fixtures/lerobot-v3-xvla --model xvla-base-p150` -> 6 fields ✓, "The dataset fits xvla-base-p150", exit 0. Converted it to a ROS 2 bag (`dataset convert … xvla-bag --to mcap`) and validated the bag against the same served model -> fits, exit 0. **Mismatches by field**, exit 1, each with expected and found: the DROID-shaped LeRobot dataset vs X-VLA (`images.image: missing camera … the dataset's cameras: observation.images.exterior_image_1_left, …`, `state.state: missing state group`, `actions.actions: missing action group`); `ros2-mismatch.mcap` with no `--model` (the one policy that runs) -> `state.state: wrong state width; expected 8; got 9`, `instruction: missing instruction`, `actions.actions: wrong action width; expected 20; got 7`; with `--map state.state=/joint_states[0:8],images.image=/camera/color/image_raw,…` the paired fields turn ✓ and the rest stay named. **Served reference policy** (8751) against its own training data (35 episodes, 24,213 frames): `state.obs: wrong state width; expected 25; got 13` (it takes engineered features, the dataset stores raw state: a true finding), actions ✓ through `--map actions.tcp_delta=action.ee[0:3],…`, fps 30 = 30 ✓, and the dataset's own layout problem named (`meta/episodes_stats.jsonl is missing`, which LeRobot v2.1 requires). **GR00T N1.7 (recorded)**: `lerobot-v3-droid` and the rosbag2 `ros2-droid` fit (9 fields ✓ each); `lerobot-v21-mismatch` -> 6 fields named (missing wrist camera, 96x72 refused as not 16:9, `joint_position` 6 vs 7, …); a bag converted to `lerobot-v21` (the layout GR00T reads) fits. A ROS 1 bag -> exit 7, "Convert it first: rosbags-convert …". | PASS (live X-VLA and live reference server; GR00T through its recording: GR00T does not start here) |
| 686.2 | `finetune` runs end to end and the checkpoint is servable | `finetune xvla-base-p150 --dataset fixtures/lerobot-v3-xvla` (an instance name, resolved through status) and `finetune changh95/GR00T-N1.6-3B-p150 --dataset … --chips 2,3 --json` -> exit 7: "Fine-tuning X-VLA / GR00T N1.x is not available on Tenstorrent hardware yet", why (no framework fine-tunes a VLA on these chips; Hyunggi Chang's planned for Q1 2027), what a job would need, what to do meanwhile, "Nothing was started"; `--json` carries the job (`{"kind": "finetune", "inputs": {model, dataset, config}, "target": "local", …}`). The job shape, plan and `chips.claim`/release are tested with a fake backend. | NOT RUN: no VLA fine-tuning framework exists (Q1 2027); the job shape, chip rules and the exit-7 answer are built |
| 686.3 | The hardware a fine-tuning job needs is documented | `finetune --list`: per family, an estimate with its method: GR00T N1.x about 3B parameters, about 48 GB for a full AdamW fine-tune before activations, so at least 2 Blackhole chips (32 GB each), far less for the action head alone; X-VLA about 0.9B, about 14 GB, one chip; RLDX-1 not estimated. "An estimate, not a measurement." | In the command: PASS; the guide page is docs' |
| 686.4 | A walkthrough from data preparation to serving | the commands it needs exist and were used in that order (validate, convert, validate, finetune) | docs (687) |
| 686.UI | Datasets page: validate, convert, field errors | The API the page calls, through a real app (`tt-robotics ui --port 8750`, scratch home) and core's job runner: POST `/dataset/validate` (X-VLA, fits) -> job done, result `ok: true`, 6 fields ✓; a mismatch -> job failed, its card's detail lists the six fields one per line; a relative path -> 400 `bad_request`; POST `/dataset/convert` -> job done (`dst` defaulted to `…/ros2-droid-lerobot`), again -> 409 `exists`; POST `/finetune` -> job failed with the exit-7 card; GET `/finetune` -> three families, none available. App and reference server stopped (SIGTERM, mine). | API: PASS; the page is ui's |

## Found by using it, fixed and re-run (same session)

1. A camera named `image` (LeRobot's usual single-camera name) came back from `convert --to mcap` as `images`: the
   reader took `/observation/images/image/compressed`'s `image` for a topic tail. Now the segment after `images` is the
   camera. Re-run: the X-VLA bag fits the served X-VLA. Regression test added.
2. The 35-episode dataset buried its fields under one layout line per episode, and the simulator's LeRobot validator
   checked a `bool` feature (`next.done`) as a float. Now repeated problems are one line ("and more like it"), flags are
   not checked as numbers, and the card counts fields and layout problems apart.
3. `--help`: the `dataset` group said only "check", and rich kept the docstrings' mid-sentence line breaks. Each Adapt
   command now has a one-line summary.
