# Status: cli

State: done
Updated: 2026-12-14 20:28 UTC

## Works

- Round 1 (2026-12-10), as reviewed then (branch on tt-cli `origin/main` 4ce8aaf; now rebased onto c48cbf4, see Next and handoff.md 'Round 2'): `d5100e4` Add `tt robotics`, a pass-through to TT-Robotics (v3 D1, D16); `f052c77` Carry the Hub's pipeline_tag in `tt model list --json` (D18); `0a811a1` Say what the first `tt robotics` is waiting for (D23); `a0ab6f1` Link TT-Robotics' contribution guide from the README (687.3, 22:54 UTC; suite 2100 passed, 11 skipped, 1 deselected, evidence/cli/suite-a0ab6f1.txt); `17a08de` Let a waiting `tt robotics` run the install it waited for (qa F14, 23:09 UTC; suite 2102 passed, 11 skipped, 1 deselected, the new concurrency test 10/10 repeats, evidence/cli/suite-17a08de.txt); accepted by the lead at 23:14 UTC (18/18 robotics tests on its side); `3deb3b0` Pin TT-Robotics to its v2.1.0b1 release (1e4a07f, tag v2.1.0b1 from TT-Robotics main 2e3d9d5; README guide link → docs/robotics/GUIDE.md; 23:39 UTC, suite 2102 passed, 11 skipped, 1 deselected, evidence/cli/suite-3deb3b0.txt); accepted by the lead at 23:40 UTC, card closed. 15 files, +615 −74. PR.md in ~/tt-cli-wt/robotics. Nothing pushed by this card (the user pushed 22afce2 as #163).
- Suites (`.venv/bin/python -m pytest`): 0a811a1 2100 passed, 11 skipped, 1 deselected (port-3080 test, TT Studio holds :3080 here); integration cfa6795 2143 passed, 11 skipped, 1 deselected.
- Round 2 done (D46), 20:26 UTC: branch head `09a2782` Pin TT-Robotics to its v2.1.0b2 release (89faaab), on 22afce2 (#163, pushed by the user) on tt-cli main c48cbf4. Suite 2265 passed, 11 skipped, 1 failed (main's port-3080 test, as on main c48cbf4). The team's live tt (~/.local/share/tt-robotics-v3/bin/tt, tt 1.3.1) = integration `8f67ccb`, rebuilt 20:25 UTC with `TT_ROBOTICS_TAG=v2.1.0b2` after staging `95bda8b` was proven with a scratch TT_DATA_DIR; the reference app on :8710 restarted from ~/.tt-robotics as the lead specified: /api/health version 2.1.0b2 (pid 1996096), model /health 200 on :20000 :21000 :21010 :21020, docker unchanged (11 ids), no model stopped. handoff.md 'Round 2'.
- Human pass PASS (evidence/cli/human.md); verification-loop READY, target VERIFIED (evidence/cli/verification.md); handoff.md current.

## Next

- Round 2 (D46) steps 1-2 done at 19:32 UTC: `jashan/tt-robotics` rebased onto tt-cli main c48cbf4 (#139 in main): ca50d2a 14b7270 6df3945 6c57165 3ae8ba1 22afce2 (old head = `jashan/tt-robotics-r1` 3deb3b0); suite 2265 passed, 11 skipped, 1 failed, and that one failure is main's (main c48cbf4 alone: 2243 passed, 11 skipped, the same port-3080 test failed); ruff no new findings; PR.md updated. build-integration.sh: no #139 merge, `TT_ROBOTICS_TAG` for an existing release tag; staging build f436d8c at v2.1.0b1 proven with a scratch TT_DATA_DIR (evidence/cli/r2-staging.txt). Live team tt not rebuilt.
- Step 3 done (lead 20:21 UTC window): (1) pin `09a2782` + suite (evidence/cli/r2-suite-09a2782.txt); (2) staging 95bda8b, scratch TT_DATA_DIR, `tt robotics --version` = 2.1.0b2 (89faaab) (r2b2-staging*.txt); (3) live 8f67ccb (r2b2-live.txt); (4) `demo down --keep-models` then `ui` from an env -i login shell + env.sh, no TT_ROBOTICS_* (r2b2-restart.txt, before and after). Accepted by the lead at 20:28 UTC (its own pass from a fresh bash -l: `tt robotics --version` 2.1.0b2 (89faaab), :8710 2.1.0b2 from ~/.tt-robotics, four models 200, 11 containers); card done. The planning session pushes 09a2782 to #163; nothing left for this card.
- D48 (lead 20:17 UTC): TT-Robotics main's unpushed history was rewritten; v2.1.0b1 now = b203bcb (was 1e4a07f); the v2.1.0b2 pin replaces 22afce2's.

## Blockers

- None.

## For the lead

- For core: bare `tt robotics` exits 2 (tt's bare groups exit 0); the legacy-home notice still prints on `status` on this box.
- README links https://github.com/jashansinghTT/tacit/tree/main/docs/robotics (docs card's path; confirm when docs lands).
- 683.4 (`tt model check` → `tt robotics check`) not done: not requested.

## Needs the user

- Push TT-Robotics main and its tag v2.1.0b2 (89faaab, which the branch pins since 09a2782; v2.1.0b1 is now b203bcb, D48); the planning session pushes 09a2782 to #163 (lead 20:28 UTC); close #140, #141, #149 in its favour.
- File the tt-cli issue drafted in tickets/tt-cli-smi-timeout.md if wanted.
