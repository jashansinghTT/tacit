# Status: cli
State: running
Updated: 2026-11-30T18:17:11+00:00

## Works
- **Step 1, the stack through tt** (evidence/cli/bringup.md): vision chip 0, speech chip 1, llm chip 2 ready and handed to the lead (board.json). GR00T chip 3 restarted per DECISIONS 23: the stop needed a reset, scoped to chip 3; tt-flash 2215352 is gone; chips 0-2 were unaffected. The second boot is stuck at the same step as the first; it gets the 20-minute bound to 18:28Z.
- **PR C** `jashan/cohost-bundles` (base main e67cf29), 8 commits, head 46f3c5e: 2055 passed, 11 skipped, 1 deselected, 2 env failures (2069 collected; main collects 2030). PR.md written; only H0 pending.
- **PR A** `jashan/tacit-command` (base beta/1.3 88f4981): d1d7f68 `tt tacit`, 1803759 optional groups and degraded in `tt tacit status`. Fixtures are Tacit's contract files (fcd3a14). 21 new test functions (22 cases). Gate at 1803759: **2031 passed, 2 failed (env), 11 skipped, 1 deselected** (2045 collected). PR.md written.
- **PR B** `jashan/launch-tacit` (base #129 e84f020): 2e5d60a RecipeApp lift (deep-research's 153 tests pass unchanged), b6fcf44 launch.py recipe-generic, bfa24ed `tt launch tacit`, 16faf47 optional groups (DECISIONS 22). 22 new test functions. Gate at 16faf47: **2086 passed, 2 failed (env), 11 skipped, 1 deselected** (2100 collected). PR.md written.
- **Integration** `jashan/tacit-integration` (`~/tt-cli-wt/integration`): B + A + C merged. Conflicts in supplement.toml and prerequisites.md were append-only and resolved by keeping both sides.

## Next
- 18:28Z: if GR00T is still silent, stop it, leave chip 3 free, write it up (DECISIONS 22/23).
- Integration gate run in progress.
- Install the integration build as `tt` in ~/.local/share/tacit-v2/bin; run the read-only H-steps (H1-H4, H7, H8, H19).
- Ask the lead for a hardware window: H0 (speech restart on chip 1), then H5-H17 (install Tacit through tt from the local release, cold and warm `tt launch tacit`, the stops and refusals). That needs the new Tacit release sha.

## Blockers
- None for code. Hardware steps wait on a window from the lead.

## For the lead
- `tacit vision build` must pin member revisions (vggt 5904b641, hamer 843986ed, gaze-lle d833eaf3, rf-detr 4d1ac7a8).
- Speech logged `s2pro compiled 1 program(s) after trace capture; a parked trace may be corrupted` after its first request. Worth a sanity check of S2 Pro output.
- Known limit of PR B: tt's pre-check sees tt-model containers and the recipe's ports. A chip held by another runtime's container is left to `tacit up`'s own board check.

## Needs the user
- Push the tt-cli branches and open the PRs when ready (C to main, A to beta/1.3, B as a draft on #129). Before opening A and B: push Tacit and its release tag, and set `[tools.tacit] golden_version` to the pushed commit.
- tt-model-manager #214 merged before PR C's tt-model pin bump; speech republished (r4) for #214.
- A separate fix for tt-cli's `test_update_refreshes_a_stale_cache_once`, which runs the real tt-installer with firmware update on.
- GR00T on chip 3 hangs in `Gr00tTT.from_pretrained` on both boots (see bringup.md), if the second boot fails too.
