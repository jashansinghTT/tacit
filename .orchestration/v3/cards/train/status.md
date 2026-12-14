# Status: train

State: done
Updated: 2026-12-11 00:05 UTC

## Works

- DEVSTACK-680 and DEVSTACK-685: all of train's work is on main and in the release v2.1.0b1 (c0d0eaa, 1e6f6e3, e5af836,
  c0936e5); ui's Sim tab against my CPU reference server PASS (685.UI, main cdbb34e). handoff.md has the summary,
  the ACCEPTANCE rows and the follow-ups.
- The reference server on :21053 (CPU) is stopped: it ran 23:04:41Z-00:04Z; ui was done at 23:24Z, and it stayed up
  idle until its task's time limit (I saw ui's message only then); port free at 00:04:44Z. What ui ran:
  `evidence/train/685-ui-reference-server.log`.

## Next

Nothing. No WIP; v3/train has nothing that main lacks.

## Blockers

None.

## For the lead

- Follow-ups (yours, in handoff.md): take-chips on the Train page; 2/4-chip training (tt-metal: the B850M-C board);
  Isaac Sim on a GPU host; a kill/Ctrl-C during --take-chips on the box.

## Needs the user

- regen-cx's tt-lab opens any free chip on this box (in the lead's STATUS).
