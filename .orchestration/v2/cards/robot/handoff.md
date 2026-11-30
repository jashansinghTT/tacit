# Handoff: robot, the stretch (DECISIONS 39): `--source human`

Branch `v2/robot` at `77d4d70` (clean worktree; main 1376045 merged in). Evidence:
`~/tacit/.orchestration/v2/evidence/robot/stretch.md` (+ `stretch/`). M1, M2, M3 are merged (M3: d817ba0).
Scripted stays the default source.

## Gate (DECISIONS 39)

| Item | Result |
|---|---|
| A `source=human` dataset with its generation success | the real vase skill through the app: 960/1000 generated, 96.0% (94.6-97.0); scripted with DART keeps 91.1% (89.2-92.7) |
| Human-source vs scripted-source policy, same size, training and eval, paired | test_id 96/100 vs 96/100: +0 points (-6.4 to +6.4, p 1.0); test_ood 62/100 vs 57/100: +5 points (-8.4 to +18.2, p 0.56). No measurable difference; both vs the expert's 99/100 |
| How many failed to generate and why | 40/1000: 30 missed the grasp, 10 lost the part while carrying (regenerated from their seeds; deterministic) |
| A skill whose steps do not line up is refused with the reason | the cup skill (6 steps, 4 tasks): 409 / NoSource "the skill's 6 steps do not line up with its 4 pick-and-place tasks" |
| tests | sim 176+2s (root env), 172+6s (own project as qa runs it); backend 218+1s, 214+5s without extras; contract 83; after the dart fix the dataset suites again (details in stretch.md) |

## What landed

- sim: `tacit_sim/mimic.py` (source_from_skill, warp, clearance_floor, pregrasp, resample, generate_episode);
  `dataset.build(source=human|mix, human=...)` with `by_source`, `human.by_cycle`, `human_source.json`, per-episode
  source in meta.json, LeRobot notes by source; `tacit-sim dataset build --source human --skill-dir DIR`.
- backend: `POST /api/v2/robot/{skill}/datasets {source: human|mix}` (409 with the next step for no twin or
  mismatched steps), the job's command says `--source human`, `tacit dataset build --source` help and output.
- docs: API.md, SIM_CARD.md (what comes from the person and what the generator adds, the numbers), README, SPEC F5.

## For the lead

- The generator adds three robot rules on top of the expert's path (grasp yaw from the part, a vertical last 4 cm,
  2.5 cm clearance over parts and walls); each was found on the real skill and is measured in stretch.md (3% ->
  79% -> 98%). The expert contributes the cycles and the reach and carry shapes.
- Only one-task programs (one cycle per step) or one step per task in order are supported; anything else is
  refused with the reason.
