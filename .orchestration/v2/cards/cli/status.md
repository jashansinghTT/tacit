# Status: cli
State: done
Updated: 2026-11-30T23:13:03+00:00

## Works
- Card complete; see handoff.md (final). Merge gate:
  - `uv run pytest -k "not refreshes_a_stale_cache_once"` green on every branch except the 2 accepted env failures: C 46f3c5e 2055, A b00ddac 2031, B f658c1d 2086, installer-test fix 781b357 2018, integration 4244fd3 2149 passed.
  - Step 1 done; stack handed over.
  - H0-H19 recorded (hardware.md): all pass except H9 (qa's) and H18 (the suite table).
  - PR.md in each worktree root (C, A, B, update-test).
- GR00T: hangs on chip 3 (cold and warm), on chip 0, and with the v1-era revision d173d98ee2. Same step, a syscall-free spin. Stopped; current revision restored; optional and down (bringup.md).
- End state: vision 0, speech 1, llm 2 serving and healthy; app stopped; chip 3 free; all chips the lead's; fw 19.17.1.0 everywhere. `tt` = integration 4244fd3; Tacit bde4172 installed through tt; env.sh's TT_MANIFEST_PATH points at supplement-local.toml (pins bde4172).

## Next
- Done (lead 23:03Z, inside the 30 min box): the "first `tt tacit` after a pin bump fails" race was reproduced and fixed. It is two tt processes reinstalling the same tool at once (3/3 concurrent failures; sequential bumps never fail). Fix: `jashan/tool-install-lock` 465c918 (from main): a per-tool flock in `ToolRegistry.ensure` plus a re-check; fake-mode test; 2024 passed + 2 env. Cherry-picked into integration 366c28f (2150 passed + 2 env), installed as `tt`. After the fix, 3/3 concurrent pairs pass with one install each. PR.md written; PR A's PR.md notes it. Evidence: evidence/cli/hw/install-race/.

## Blockers
- None.

## For the lead
- Findings for app: up prints the co-host runtime row twice; up's failure card says `tacit up` under TACIT_FRONTEND=tt; down prints no "left serving" line for a reused group.
- Speech's "a parked trace may be corrupted" warning after its first request (S2 Pro).
- PR B's pre-check sees tt-model containers and recipe ports; chips held by another runtime are left to `tacit up`.
- `tt serve` shows the pinned tt-model sha in "Resolving tt-model" even when `TT_TOOL_BIN_TT_MODEL` overrides it (existing display quirk, not fixed).

## Needs the user
- Also push `jashan/tool-install-lock` (to main): serialises tool reinstalls across tt processes.
- Push the branches and open the PRs: C (`jashan/cohost-bundles`) and the installer-test fix (`jashan/update-test-fake-installer`) to main; A (`jashan/tacit-command`) to beta/1.3; B (`jashan/launch-tacit`) as a draft on #129. Before A and B: push Tacit and its release tag, then set `[tools.tacit] golden_version` to the pushed commit.
- tt-model-manager #214 merged, then PR C's tt-model pin bump; speech republished (r4) for #214.
- GR00T N1.7 p150 hangs on this box on every chip and revision tried (bringup.md). It needs its author (changh95); the untried lever is the pre-megakernel revision 36a48f0767.
