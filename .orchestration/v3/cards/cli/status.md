# Status: cli

State: done
Updated: 2026-12-10 21:13 UTC

## Works

- Branch `jashan/tt-robotics` (tt-cli, on `origin/main` 4ce8aaf), reviewed by the lead 19:31 UTC: READY. `d5100e4` Add `tt robotics`, a pass-through to TT-Robotics (v3 D1, D16); `f052c77` Carry the Hub's pipeline_tag in `tt model list --json` (D18); `0a811a1` Say what the first `tt robotics` is waiting for (D23). 15 files, +615 −74. PR.md in ~/tt-cli-wt/robotics. Nothing pushed.
- Suites (`.venv/bin/python -m pytest`): 0a811a1 2100 passed, 11 skipped, 1 deselected (port-3080 test, TT Studio holds :3080 here); integration cfa6795 2143 passed, 11 skipped, 1 deselected.
- The team's tt, live and refreshed at 19:32 UTC: ~/.local/share/tt-robotics-v3/bin/tt = integration a538da2 (branch 0a811a1 + #139 + local supplement), TT-Robotics release 8f43824 = integration-4b94092 (main 4b94092, core slice 3). Staging-proven (evidence/cli/staging-3.txt); live check from fresh login shells (evidence/cli/live-refresh-4b94092.txt): `tt robotics status` and `status --json` answer (9 rows, exit 0).
- Human pass PASS (evidence/cli/human.md); verification-loop READY, target VERIFIED (evidence/cli/verification.md); handoff.md current.

## Next

- train's --take-chips window on chips 0-3 (v3 D30), from 21:05 UTC: cycles 1 (21:08) and 2 (21:13) done, vision and speech restored on chips 0, 1 each time (train reports both 2-chip training runs failed in tt-metal 0.81.1's fabric placement, which does not know this box's motherboard). Cycle 3 started 21:13: chips 0-3 taken (vision, speech, gpt-oss 21020, X-VLA 20000 on chip 3), ~3-6 min down, then back on the same chips and ports. cli uses, serves and stops nothing on chips 0-3 until train says 'window over'; cli has no jobs running. (Earlier, 21:01 UTC: core's cold cycle ended, demo stack back, app :8711, home ~/.local/share/tt-robotics-v3/demo-home.)
- Nothing until the lead says the final TT-Robotics release tag exists: then a one-line commit bumping the `[tools.tt-robotics]` pin (and `repo` if the org move happened), suite again. Later refreshes of the team's tt are the lead's (`TT_ROBOTICS_REF=<sha> ~/.local/share/tt-robotics-v3/build-integration.sh staging|live`). Reachable by message.

## Blockers

None.

## For the lead

- For core: bare `tt robotics` exits 2 (tt's bare groups exit 0); the legacy-home notice still prints on `status` on this box.
- README links https://github.com/jashansinghTT/tacit/tree/main/docs/robotics (docs card's path; confirm when docs lands).
- 683.4 (`tt model check` → `tt robotics check`) not done: not requested.

## Needs the user

- Push TT-Robotics main + its release tag, then set the branch's tt-robotics pin to that tag's commit (current pin 53dc37e is a local test release), then push jashan/tt-robotics and open its PR (PR.md); close #140, #141, #149 in its favour.
- File the tt-cli issue drafted in tickets/tt-cli-smi-timeout.md if wanted.
