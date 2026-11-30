# Status: robot
State: done
Updated: 2026-11-30T22:12:00+00:00

## Works
- M1, M2 and the bridge merged on main (3bfd8d8).
- M3 ready at v2/robot b330e35 (main 713ef76 merged in): human-demonstration export (LeRobot v3/v2.1, ROS 2 MCAP, no
  video; consent; the real "Place flowers in a vase" skill valid and loaded by LeRobot 0.7), DECISIONS 38 Watch
  (POST /evals/{id}/watch; 60 of 60 episodes of M2's real sort2 eval replay to their CSV rows), the
  external-simulator adapter (bit for bit against MuJoCo) and the Isaac scripts (not run: no GPU), GR00T baseline
  and open-loop check reported not run (DECISIONS 37), docs (API.md, SPEC F5, SIM_CARD, README).
- Tests: sim 168+2s (root env; own project with LeRobot), 164+6s (own project as qa runs it); backend 214+1s,
  210+5s without the optional packages; contract 83 (separate pytest calls).
- Evidence: evidence/robot/m3.md (+ m3/); handoff.md. Disk: data/ 3,235 MB -> 51 MB.

## Next
- After the merge: the --source human (mimic) stretch only if asked; otherwise M3 closes the card.

## Blockers
None.

## For the lead
- Please merge v2/robot b330e35 (M3).
- CONTRACT.md (main checkout, uncommitted): section 3 gains the Watch row and the skill export source; section 4
  names tt tacit sim serve|check and deploy --status|--stop.
- Root pyproject robot extra needs "pyzmq>=25" for tacit sim serve|check (exit 7 without it).

## Needs the user
None.
