# Status: cli
State: running
Updated: 2026-11-30T18:32:20+00:00

## Works
- Slice 1 is ready for review: see handoff.md.
- **PR C** `jashan/cohost-bundles` 46f3c5e: 2055 passed, 2 env, 11 skipped, 1 deselected. PR.md written (only H0 pending).
- **PR A** `jashan/tacit-command` 1803759: 2031 passed, 2 env, 11 skipped, 1 deselected. PR.md written.
- **PR B** `jashan/launch-tacit` 16faf47: 2086 passed, 2 env, 11 skipped, 1 deselected. PR.md written.
- **Integration** `jashan/tacit-integration` 213c920 (B+A+C): 2149 passed, 2 env, 11 skipped, 1 deselected. Installed as `tt` in ~/.local/share/tacit-v2/bin.
- **Step 1**: vision, speech and llm up through tt and handed over. GR00T hung on both boots, is stopped, and chip 3 is free (bringup.md). All four chips are the lead's in board.json.
- **Hardware**: H1-H5 and H19 pass (hardware.md); H7/H8 were done in step 1. Tacit 2.0.0b1 (04c9a97) is installed through tt from the local repo.

## Next (needs the lead)
- A hardware window for H0 (chip 1, speech restart) and H6, H10-H17 (`tt launch tacit` cold/warm/partial, refusals, failure path, stop). Any `tt launch tacit` will also try GR00T on chip 3 (optional groups are served without waiting).
- H11 needs the next release with Tacit's app verbs (04c9a97 has no `skill`).
- When the app regenerates tests/contract/*.json with optional/degraded: copy them into A and B, rerun the suites.

## Blockers
- Hardware steps wait on a window from the lead (all chips are the lead's).

## For the lead
- Please review the three branches (handoff.md has the commands), and grant the hardware window above. Tell me the release sha to pin for H11.
- GR00T N1.7 p150 hangs deterministically on chip 3 in `Gr00tTT.from_pretrained` (megakernel DiT backend). Leads are in bringup.md: ttnn backend, firmware/tt-metal mismatch, chip 0 swap, the bundle's author.
- `tacit vision build` must pin member revisions (vggt 5904b641, hamer 843986ed, gaze-lle d833eaf3, rf-detr 4d1ac7a8).
- Speech logged `s2pro compiled 1 program(s) after trace capture; a parked trace may be corrupted` after its first request.
- PR B limit: tt's pre-check sees tt-model containers and the recipe's ports. A chip held by another runtime's container is left to `tacit up`'s own board check.

## Needs the user
- Push the tt-cli branches and open the PRs (C to main, A to beta/1.3, B as a draft on #129). First push Tacit and its release tag, and set `[tools.tacit] golden_version` in A and B to the pushed commit.
- tt-model-manager #214 merged, then PR C's tt-model pin bump; speech republished (r4) for #214.
- A separate fix for tt-cli's `test_update_refreshes_a_stale_cache_once`, which runs the real tt-installer with firmware update on.
- GR00T N1.7 p150 on this box: it hangs in model loading on both boots (bringup.md). It needs the bundle author or a debug session with chip time.
