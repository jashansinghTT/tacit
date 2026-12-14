# DEVSTACK-686: `tt robotics dataset` and `finetune`

Status on 2026-12-10 23:55 UTC: Done except 686.2: no framework fine-tunes a VLA policy on Tenstorrent hardware yet
(planned Q1 2027 by the bundles' author).

## What was done

`tt robotics dataset validate` checks a LeRobot dataset or a ROS 2 recording against what a served policy (or a spec
on disk) expects and names every mismatch by field: a missing camera, a wrong state or action width, a missing
instruction. `dataset convert` turns one format into the other. It was used on test fixtures and on real public data:
NVIDIA's GR00T `droid_sample` fits GR00T N1.7 once the suggested `--map` pairs its two cameras, a 6-DoF SO-101
dataset is reported as a misfit field by field against X-VLA, and Hub datasets whose cameras are AV1 video are
decoded. `tt robotics finetune` has the job shape and chip rules but exits 7 with the reason and what to do
meanwhile; `finetune --list` states what hardware a job would need per model family. The web UI has a Datasets page
for validate and convert; a dataset that does not fit reads "Does not fit <policy>" with its fields and the
suggested `--map`, on the real API. `docs/robotics/datasets.md` and `finetune.md` walk from a served policy's spec
through validate and convert to fine-tuning's honest answer.

## Definition of done

| # | Point | Result | Evidence |
|---|---|---|---|
| 686.1 | Validates a LeRobot dataset and a ROS bag against a served model's spec, mismatches by field | PASS: a LeRobot dataset and a ROS 2 recording validated against the served X-VLA's spec: the matching one fits, the mismatching ones name each field (missing camera, wrong state width 9 vs 8, missing instruction, wrong action width 7 vs 20), exit 1 (`evidence/data/686-human.md`, lead `evidence/lead/data-pass.txt`); real data (slice 2, main f4f3f6f): NVIDIA's GR00T droid_sample fits N1.7 once the suggested `--map` pairs its two cameras, a 6-DoF SO-101 dataset is a misfit by field against X-VLA, and Hub AV1 video cameras are decoded (pusht, 25,650 frames to MCAP in about 6 s; `evidence/data/686-slice2-human.md`, lead `evidence/lead/data2-pass.txt`) | `.orchestration/v3/evidence/data/686-human.md`, `.orchestration/v3/evidence/lead/data-pass.txt`, `.orchestration/v3/evidence/data/686-slice2-human.md`, `.orchestration/v3/evidence/lead/data2-pass.txt` |
| 686.2 | `finetune` runs end to end and the checkpoint is servable | NOT RUN: no framework fine-tunes a VLA policy on Tenstorrent hardware yet (planned Q1 2027 by the bundles' author); `finetune` has the job shape, chip claims, and exits 7 with the reason and what to do meanwhile (`evidence/data/686-human.md`, lead `evidence/lead/data-pass.txt`) | `.orchestration/v3/evidence/data/686-human.md`, `.orchestration/v3/evidence/lead/data-pass.txt` |
| 686.3 | The hardware a fine-tuning job needs is documented | PASS in the command: `finetune --list` states per model family what a job needs (an estimate with its method, e.g. GR00T N1.x about 48 GB for a full AdamW fine-tune: 2+ chips); the guide: docs (`evidence/data/686-human.md`, lead `evidence/lead/data-pass.txt`) | `.orchestration/v3/evidence/data/686-human.md`, `.orchestration/v3/evidence/lead/data-pass.txt` |
| 686.4 | A walkthrough from data preparation to serving | PASS as far as it runs (main 8136eed): `docs/robotics/datasets.md` and `finetune.md`: validate against a served policy, convert, validate the copy, and fine-tuning's honest answer (not available on these chips yet, what a job would need) | `docs/robotics/datasets.md`, `finetune.md` |
| 686.UI | Datasets page: validate, convert, field errors | PASS (main 89bec1f): validate against the served X-VLA and a spec on disk, field errors named, convert, validate the copy, fine-tuning not available with why (`evidence/ui/686-ui-human.md`); the lead's pass: NVIDIA's droid_sample against N1.7 names both cameras and the `--map` to pair them. With core's 23e769f merged, a dataset that does not fit keeps its result and shows the fields table (qa's 78e5b99 tests it); qa confirmed on main 2edb86c (field errors against a spec on disk, a fitting dataset, fine-tuning's why-not; `evidence/qa/ui-step2.md`) | `.orchestration/v3/evidence/ui/686-ui-human.md`, `.orchestration/v3/evidence/qa/ui-step2.md`, `.orchestration/v3/evidence/lead/ui-does-not-fit-mock-light.png` |

## Where

TT-Robotics `main`, local, not pushed:

- `ca88326` Merge data slice 1: dataset validate and convert, finetune's job shape (`backend/tt_robotics/cli/adapt.py`,
  `backend/tt_robotics/robotics/data/` incl. `validate.py`, `convert.py`, `read.py`, `finetune.py`, `api.py`;
  `sim/tt_robotics_sim/datasets/`; `tests/fixtures/datasets/`; `backend/tests/test_robotics_dataset.py`).
- `f4f3f6f` Merge data slice 2: real LeRobot and GR00T datasets (`backend/tt_robotics/robotics/data/video.py`, reader
  and validator changes).
- `89bec1f` Merge ui step 2: Train, Datasets and a running model's tools (`web/src/pages/Datasets.tsx`,
  `web/src/lib/datasets.ts`).
- `2edb86c` Merge qa slice 1 (`tests/e2e/v3/test_686_dataset_finetune.py`).
- `f697b1b` Merge ui: a dataset that does not fit reads as an answer (`web/src/pages/Datasets.tsx`,
  `web/src/components/robotics/JobView.tsx`; on top of core's 23e769f in `ea23c0b`; ui's pass on the real API in
  `.orchestration/v3/evidence/ui/686-ui-does-not-fit.md`).
- `8136eed` Merge docs: the tt robotics guide, walkthroughs and contribution guide (`docs/robotics/datasets.md`,
  `docs/robotics/finetune.md`).
- `adba841` Merge docs: examples a tt-installed reader can follow (qa F13; `datasets.md` saves a spec from a served
  policy first).
- `3477da5` Merge docs: a saved spec cannot check frame sizes (`datasets.md`).

The release tag `v2.1.0b1` (`1e4a07f`: main 2e3d9d5 plus the built web UI) contains them; local, not pushed.

## Left, and whose

- Nothing for the team.
- Not ours: fine-tuning a VLA policy on Tenstorrent hardware (686.2) waits for a framework; Hyunggi Chang plans one for
  Q1 2027.
- Needs the user: push TT-Robotics `main` and the tag `v2.1.0b1`.
