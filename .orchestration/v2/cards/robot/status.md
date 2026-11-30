# Status: robot
State: running
Updated: 2026-11-30T22:35:51+00:00

## Works
- M1, M2, M3 merged on main (M3: d817ba0). main f9416c0 merged into v2/robot.
- The card's stretch, --source human (mimic), in progress on v2/robot (6a7afce sim, a98c1c0 backend):
  demonstrations generated from the expert's own motion. On the real "Place flowers in a vase" skill: 98/100
  generate (95% CI 93.0-99.4) under the realistic defaults, after two robot constraints found on it (bin-wall
  clearance: 3% without; a vertical pre-grasp: 79% without). A skill whose steps do not line up with its
  program is refused with the reason (the cup skill: 6 steps, 4 tasks). Tests: sim test_mimic 8, backend 3 new.

## Next
- Running now: the real vase pipeline through the app, human-source vs scripted-source (dataset 1,000,
  train 20k x 3, eval test-id + test-ood 100 each, paired with the scripted expert). Then docs (SIM_CARD,
  README), evidence evidence/robot/stretch.md, full suites, review.

## Blockers
None.

## For the lead
- Root pyproject robot extra still needs "pyzmq>=25" for tacit sim serve|check (exit 7 without it).

## Needs the user
None.
