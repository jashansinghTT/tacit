# Status: cli

State: done
Updated: 2026-12-10 23:50 UTC

## Works

- Branch `jashan/tt-robotics` (tt-cli, on `origin/main` 4ce8aaf), reviewed by the lead 19:31 UTC: READY. `d5100e4` Add `tt robotics`, a pass-through to TT-Robotics (v3 D1, D16); `f052c77` Carry the Hub's pipeline_tag in `tt model list --json` (D18); `0a811a1` Say what the first `tt robotics` is waiting for (D23); `a0ab6f1` Link TT-Robotics' contribution guide from the README (687.3, 22:54 UTC; suite 2100 passed, 11 skipped, 1 deselected, evidence/cli/suite-a0ab6f1.txt); `17a08de` Let a waiting `tt robotics` run the install it waited for (qa F14, 23:09 UTC; suite 2102 passed, 11 skipped, 1 deselected, the new concurrency test 10/10 repeats, evidence/cli/suite-17a08de.txt); accepted by the lead at 23:14 UTC (18/18 robotics tests on its side); `3deb3b0` Pin TT-Robotics to its v2.1.0b1 release (1e4a07f, tag v2.1.0b1 from TT-Robotics main 2e3d9d5; README guide link → docs/robotics/GUIDE.md; 23:39 UTC, suite 2102 passed, 11 skipped, 1 deselected, evidence/cli/suite-3deb3b0.txt); accepted by the lead at 23:40 UTC, card closed. 15 files, +615 −74. PR.md in ~/tt-cli-wt/robotics. Nothing pushed.
- Suites (`.venv/bin/python -m pytest`): 0a811a1 2100 passed, 11 skipped, 1 deselected (port-3080 test, TT Studio holds :3080 here); integration cfa6795 2143 passed, 11 skipped, 1 deselected.
- The team's tt, live and refreshed at 19:32 UTC: ~/.local/share/tt-robotics-v3/bin/tt = integration a538da2 (branch 0a811a1 + #139 + local supplement), TT-Robotics release 8f43824 = integration-4b94092 (main 4b94092, core slice 3). Staging-proven (evidence/cli/staging-3.txt); live check from fresh login shells (evidence/cli/live-refresh-4b94092.txt): `tt robotics status` and `status --json` answer (9 rows, exit 0).
- Human pass PASS (evidence/cli/human.md); verification-loop READY, target VERIFIED (evidence/cli/verification.md); handoff.md current.

## Next

- 23:50 UTC, qa: final-pass window on chips 0-2 over (23:41-23:50). Demo stack back from the demo home with release 2.1.0b1: vision chip 0 :21000-21003, speech chip 1 :21010-21012, gpt-oss chip 2 :21020/v1, all ready; app :8711; X-VLA on chip 3 untouched. No chip holds are active; cli held off for the window and has nothing scheduled on any chip.
- Nothing left on the branch: the final pin (v2.1.0b1 = 1e4a07f) is in `3deb3b0`. If the tag is remade before it is pushed, one commit updates `golden_version`. Refreshes of the team's tt are the lead's (`TT_ROBOTICS_REF=<sha> ~/.local/share/tt-robotics-v3/build-integration.sh staging|live`, staging proven with a scratch TT_DATA_DIR, D33). Reachable by message.

## Blockers

None.

## For the lead

- For core: bare `tt robotics` exits 2 (tt's bare groups exit 0); the legacy-home notice still prints on `status` on this box.
- README links https://github.com/jashansinghTT/tacit/tree/main/docs/robotics (docs card's path; confirm when docs lands).
- 683.4 (`tt model check` → `tt robotics check`) not done: not requested.

## Needs the user

- Push TT-Robotics main and its tag v2.1.0b1 (release commit 1e4a07f, which the branch pins), then push jashan/tt-robotics and open its PR (PR.md); close #140, #141, #149 in its favour.
- File the tt-cli issue drafted in tickets/tt-cli-smi-timeout.md if wanted.
