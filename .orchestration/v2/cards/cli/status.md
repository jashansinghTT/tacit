# Status: cli
State: running
Updated: 2026-11-30T20:09:49+00:00

## Works
- Slice 1 is ready for review: see handoff.md.
- **PR C** `jashan/cohost-bundles` 46f3c5e: 2055 passed, 2 env, 11 skipped, 1 deselected. PR.md written (only H0 pending).
- **PR A** `jashan/tacit-command` 1803759: 2031 passed, 2 env, 11 skipped, 1 deselected. PR.md written.
- **PR B** `jashan/launch-tacit` 16faf47: 2086 passed, 2 env, 11 skipped, 1 deselected. PR.md written.
- **Integration** `jashan/tacit-integration` 213c920 (B+A+C): 2149 passed, 2 env, 11 skipped, 1 deselected. Installed as `tt` in ~/.local/share/tacit-v2/bin.
- **Step 1**: vision, speech and llm up through tt and handed over. GR00T hung on both boots, is stopped, and chip 3 is free (bringup.md). All four chips are the lead's in board.json.
- **Hardware**: H1-H5 and H19 pass (hardware.md); H7/H8 were done in step 1. Tacit 2.0.0b1 (04c9a97) is installed through tt from the local repo.

## Next
- Hardware window granted (lead 18:38Z; board.json: chips 1 and 3 now, 0 and 2 from 19:00Z).
  1. **H0 passed** (18:39-18:44Z, hardware.md): clean stop in 36 s; the watched serve showed the cohost checklist and the per-member ready card; warm boot 3 m 40 s; `tt model ps` healthy and correctly named. Speech serving; chip 1 returned to the lead.
  2. **Placement test (DECISIONS 27) done**: GR00T hangs on chip 0 too (same step, syscall-free spin, 20 min), so it is not #181 or the chip. Vision on chip 3 was ready in 75 s. Restored: vision back on chip 0 (35 s); layout unchanged (vision 0, speech 1, llm 2, chip 3 free); GR00T optional and down. Reported to the lead 19:24Z.
  3. **H6 and H10-H17 all pass** on Tacit bde4172 / integration b153d84 (hardware.md; summary sent to the lead 20:05Z). End state: vision 0, speech 1, llm 2 serving and healthy; app stopped; chips 0-2 back with the lead.
  4. GR00T v1-era try (DECISIONS 31): d173d98ee2 (image 4cfc5e1ffe29) pulled through tt and served on chip 3 at 20:07:56Z. It reached the same last line at 20:08:39 and has been silent since; 20-minute bound at ~20:28Z. Then stop it, re-pull GR00T's current revision (so the installed record matches Tacit's recipe), give chip 3 back free, report.
- **Installer test fix** done: `jashan/update-test-fake-installer` 781b357 (from origin/main e67cf29, `~/tt-cli-wt/update-test`). The test gets `installer_bin`; in fake mode `TT_TOOL_BIN_TT_INSTALLER` defaults to a missing binary (like `TT_UV_BIN`); the installer-backend unit tests opt out explicitly; 2 regression tests. Full suite: 2018 passed, 2 env, 11 skipped, 1 deselected. PR.md written. The fixed test itself is not run on this box (DECISIONS 20).
- Skipped on purpose: the "v1-era GR00T revision" idea (lead 18:32Z). The 18:38Z order replaced it with the chip-0 placement test, which tests the same #181 suspicion directly.
- Done since review: A b00ddac and B 57d61c3 take Tacit's regenerated contract fixtures (optional, degraded, status_degraded); tacit tests 22/22 and 17/17. Integration b153d84: 2149 passed, 2 env, 11 skipped, 1 deselected; installed as `tt`. The local supplement pins Tacit fc51e7e.

## Blockers
- None. In progress: integration 4244fd3 suite; then fresh A and B gate runs (new commits b00ddac, 57d61c3, f658c1d).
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
