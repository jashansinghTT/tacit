# Card: data — the Adapt stage (dataset, finetune)

Ticket: DEVSTACK-686. Worktree `~/tacit-wt/v3-data`, branch `v3/data` (staged: the lead enables it when `cli` is done).
Read first: `~/tacit/CLAUDE.md`, `.orchestration/v3/{PLAN,DECISIONS,CONTRACT,ACCEPTANCE}.md` (v3 D10 matters most).

## Scope

`backend/tt_robotics/robotics/data/` (new: `validate.py`, `convert.py`, `finetune.py`, `api.py`),
`backend/tt_robotics/cli/adapt.py` (`dataset validate|convert` added to the existing `dataset` group's new home, and
`finetune`; panel "Adapt"), one line in `app.py`, `sim/tt_robotics_sim/datasets/` where readers are reused,
`tests/fixtures/datasets/` (small), `backend/tests/`, `sim/tests/`.

## What exists

LeRobot writers and a structural validator (`sim/tt_robotics_sim/datasets/lerobot.py`: `write_v3`, `write_v21`,
`validate(root)`), ROS 2 MCAP writer and reader (`datasets/ros2.py`: `write_episode`, `write_dataset`,
`read_back(path, topics)`), human-demonstration export (`datasets/human.py`), exports in `exports.py` (lerobot,
lerobot-v21, npz, mcap, onnx; GR00T format unsupported). Nothing checks a dataset against a model's spec yet. The
policy card's `Spec` (CONTRACT 2) is what you validate against (`tt robotics spec --json`, or a recorded `/info`).

## Do

1. `dataset validate PATH (--model MODEL | --spec FILE)`: LeRobot (v2.1 and v3) and ROS bags (ROS 2 MCAP at minimum;
   ROS 1 `.bag` if a maintained reader makes it cheap) checked against the spec: cameras present and named, frame
   sizes, frames per camera and spacing (fps), state groups and widths, action groups and widths, instruction field;
   every mismatch reported by field, with expected and found. `--json`. Fixtures: a matching and a mismatching dataset
   of each kind, small enough for the repository.
2. `dataset convert SRC DST --to lerobot|mcap` reusing the writers, validated after writing.
3. `finetune`: the job shape (dataset in, checkpoint out, target `local`, the same chip rules as `train` via
   `chips.claim`), a backend registry, and an honest answer for GR00T-class models: no VLA fine-tuning framework exists
   yet (exit 7, the reason, what it would need: Hyunggi Chang's planned framework, Q1 2027). If a real small-policy
   backend exists by then (e.g. tt_rsl_rl's on-device distillation for an MLP student), propose it to the lead before
   building it; never present a toy as GR00T fine-tuning.
4. API endpoints per CONTRACT 3 (jobs running the same commands).

## Merge gate

Suites green with the worktree's interpreter; ACCEPTANCE 686 rows PASS or NOT RUN with the reason; the human pass
(`686-human.md`, fresh `bash -l`); ECC `verification-loop`; CONTRACT updated. Then State: review, message the lead.

## Rules

Commits: small, imperative, body says why, no AI attribution, never push. Only the files the change needs.
`source ~/tacit/.orchestration/v3/env.sh`. Read `inbox.md` between steps; keep `status.md` true.
