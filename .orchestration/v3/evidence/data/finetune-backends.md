# Is there a real fine-tuning backend for `tt robotics finetune`? (data, 2026-12-10)

The card: "If a real small-policy backend exists by then (e.g. tt_rsl_rl's on-device distillation for an MLP student),
propose it to the lead before building it; never present a toy as GR00T fine-tuning." Read-only look at tt_rsl_rl at the
commit train pins (69b06dc, checkout in ~/tacit-wt/v3-train/tools/tt_rsl_rl/src); third-party code read as reference.

## What exists

- `rsl_rl_tt/distillation.py: TTDistillation` (its phase 8.4, README: "a student MLP imitates a teacher; behaviour
  cloning on the device", 1 chip, 1x2, 2x4; "1.7-2.4x faster than upstream CPU end to end"). Rollout inference and the
  whole update run on Blackhole. It plugs into the unmodified upstream `DistillationRunner`.
- Its data: the student acts in tt_rsl_rl's own environments, a frozen teacher (an RL checkpoint) labels every step,
  and `TTDistillationStorage` keeps the student's observations and the teacher's actions on the device. The update is
  behaviour cloning on those pairs (mse or huber), in order, one Adam step per window.
- Not supported there: recurrent models, mixed precision, cameras (MLP on vectors).

## Why it is not a backend for `finetune MODEL --dataset PATH`

1. It is not fine-tuning. It trains a new, state-only MLP student; the user named a served VLA (GR00T, X-VLA). Under
   `finetune` it would present a small cloned policy as fine-tuning that model, which the card rules out.
2. Its data is online, not a recorded dataset. Feeding a LeRobot or ROS 2 dataset would mean filling
   `TTDistillationStorage` and calling the update outside the runner, i.e. building on the private internals of a pinned
   third-party tool.
3. It already has a natural home: `train` (the card that owns tt_rsl_rl) could offer `train TASK --distill` (a student
   from a teacher checkpoint, on the chips), which is what the code is for.

## Proposal

- Keep `finetune` as it is: the job shape, the chip rules, and exit 7 for every robot policy, with the reason and the
  hardware estimate (686.2 NOT RUN until a VLA fine-tuning framework exists, Q1 2027).
- If the lead wants on-device behaviour cloning in the product, give it to train as `train TASK --distill` (its tool,
  its tasks, its chip rules). data adds nothing for it.
- A dataset-driven small-policy trainer (an MLP from a LeRobot dataset's state and actions on the chips) would be new
  code on tt_rsl_rl's internals. Not proposed: it fine-tunes nothing a user serves, and it would be a toy next to the
  VLAs `finetune` names.
