# Status: data

State: running
Updated: 2026-12-10 21:08 UTC

## Works

- Slice 1 merged into main (ca88326): `dataset validate`, `dataset convert`, `finetune` (job shape, exit 7 with the
  reason and the hardware estimate), API POST /dataset/validate, /dataset/convert, GET+POST /finetune. Evidence:
  evidence/data/686-human.md, verification-loop.md. Worktree fast-forwarded to main ca88326.

## Next (slice 2)

1. Real data, not only my synthetic fixtures: public LeRobot datasets from the Hub (download only; video features,
   real metadata) and a real ROS 2 bag, validated against the recorded specs (X-VLA, GR00T N1.x) and, after train's
   window, the served X-VLA; fix what they expose.
2. LeRobot video features in `convert` (decode with the OpenCV already installed, if it reads LeRobot's codec);
   today they are refused with exit 7.
3. The card's question: is there a real small-policy fine-tuning backend (tt_rsl_rl distillation)? Investigate and
   propose to the lead before building anything.

## Blockers

None. Train's --take-chips window (since ~21:05Z) covers chips 0-3: nothing on chips 0-3 until train says "window
over"; everything meanwhile goes through recordings.

## For the lead

- Asks still open: core's run_command keeping a failed command's JSON as job.result (on core's list now); policy's
  numeric frame-size bounds in Spec.cameras (additive).

## Needs the user

Nothing (686.2: a VLA fine-tuning framework is Hyunggi Chang's, Q1 2027).
