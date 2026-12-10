# Status: cli

State: review
Updated: 2026-12-10 19:16 UTC

## Works

- Branch `jashan/tt-robotics` on tt-cli `origin/main` 4ce8aaf (CONTRIBUTING.md and feature-branch-pr: branch from and target `main`): `d5100e4` Add `tt robotics`, a pass-through to TT-Robotics (v3 D1, D16); `f052c77` Carry the Hub's pipeline_tag in `tt model list --json` (D18); `0a811a1` Say what the first `tt robotics` is waiting for (D23). 15 files, +615 −74. PR.md in the worktree. Nothing pushed.
- Suites (`.venv/bin/python -m pytest`): branch head 0a811a1 2100 passed, 11 skipped, 1 deselected; integration cfa6795 2143 passed, 11 skipped, 1 deselected; baseline main 2080 passed, 11 skipped, 1 failed. The deselected/failing test is `tests/unit/test_launchers.py::test_openwebui_plans_a_pull_and_a_run_and_asks_first` (TT Studio holds :3080 here).
- The team's tt is live: ~/.local/share/tt-robotics-v3/bin/tt = integration c915da0 (branch + #139 + local supplement, TT-Robotics release 1053624 = integration-22bdfb6). Proven in staging first (staging.txt, staging-2.txt).
- Human pass PASS (evidence/cli/human.md); ECC verification-loop READY, target VERIFIED (evidence/cli/verification.md); handoff.md written.
- Issue draft for the user: tickets/tt-cli-smi-timeout.md.

## Next

- Waiting for the lead's review. Afterwards: bump the pin to the final TT-Robotics release tag when the lead cuts it; refresh the team's tt when asked (TT_ROBOTICS_REF=<sha> build-integration.sh staging, then live).

## Blockers

None.

## For the lead

- Findings for core from the human pass: `tt robotics status` not merged yet (exit 2); bare `tt robotics` exits 2 while tt's bare groups exit 0; TT-Robotics prints its legacy-home notice ("reading the old state directory ~/.tacit") on every command on this box.
- README links https://github.com/jashansinghTT/tacit/tree/main/docs/robotics (docs card's path; confirm when docs lands).
- 683.4 (`tt model check` → `tt robotics check`) not done: not requested.

## Needs the user

- Push TT-Robotics main + its release tag, then set the branch's tt-robotics pin to that tag's commit (current pin 53dc37e is a local test release), then push jashan/tt-robotics and open its PR (PR.md); close #140, #141, #149 in its favour.
- File the tt-cli issue drafted in tickets/tt-cli-smi-timeout.md if wanted.
