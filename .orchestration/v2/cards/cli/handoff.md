# Handoff: cli (final: four tt-cli branches, the stack through tt, H0-H19)

Updated 2026-11-30 23:14Z. Nothing is pushed. Evidence: `~/tacit/.orchestration/v2/evidence/cli/`
(`bringup.md`, `hardware.md`, `hw/`, `pulls/`, `serve/`, `pytest-*.txt`).

## The branches (tt-cli, local only; each has PR.md in its worktree root)

| PR | Branch → base | Worktree | Head | `uv run pytest -k "not refreshes_a_stale_cache_once"` |
|---|---|---|---|---|
| C: cohost bundles and local packages in `tt serve` / `tt model ps` | `jashan/cohost-bundles` → `main` (e67cf29) | `~/tt-cli-wt/cohost-bundles` | 46f3c5e (8 commits) | **2055 passed**, 2 failed (env), 11 skipped, 1 deselected; 2069 collected (main 2030) |
| A: `tt tacit` | `jashan/tacit-command` → `beta/1.3` (88f4981) | `~/tt-cli-wt/tacit-command` | b00ddac (3) | **2031 passed**, 2 failed (env), 11 skipped, 1 deselected; 2045 collected |
| B: `tt launch tacit` | `jashan/launch-tacit` → `raahem/launch-deep-research` (#129 e84f020) | `~/tt-cli-wt/launch-tacit` | f658c1d (6) | **2086 passed**, 2 failed (env), 11 skipped, 1 deselected; 2100 collected |
| Fake suite never reaches the real tt-installer | `jashan/update-test-fake-installer` → `main` (e67cf29) | `~/tt-cli-wt/update-test` | 781b357 (1) | **2018 passed**, 2 failed (env), 11 skipped, 1 deselected |
| Serialise tool reinstalls across tt processes (found 23:03Z) | `jashan/tool-install-lock` → `main` (bb86edf) | `~/tt-cli-wt/tool-install-lock` | 465c918 (1) | **2024 passed**, 2 failed (env), 11 skipped, 1 deselected |
| integration (B + A + C) | `jashan/tacit-integration` (local) | `~/tt-cli-wt/integration` | 366c28f (4244fd3 + the reinstall lock, cherry-picked) | **2150 passed**, 2 failed (env), 11 skipped, 1 deselected; installed as `tt` in ~/.local/share/tacit-v2/bin (the H-steps ran on b153d84; 4244fd3 adds only the "Tacit" wording fix) |

The 2 failures (accepted as environmental, lead 17:05Z) fail the same way on untouched `main`:
`tests/cli/test_serve_cmd.py::test_a_foreground_workflow_skips_start_instead_of_holding_it_open` and
`::test_launch_releases_the_ui_before_the_child_takes_the_terminal`. They hard-code `cwd="/tmp"`, and `/tmp/.env`
here belongs to another user. Without them every branch passes all of its tests.

Deselected everywhere (DECISIONS 20): `tests/cli/test_self_update_cmd.py::test_update_refreshes_a_stale_cache_once`.
The branch `jashan/update-test-fake-installer` fixes it, but the fixed test is not run on this box.

## Step 1 and the hardware plan (`bringup.md`, `hardware.md`)

- The stack was brought up through tt: vision (local cohost build, by manifest path) on chip 0, speech chip 1, llm
  chip 2.
- **H0-H8, H10-H17 and H19 pass** on this box; H9 is the qa card's; H18 is the table above.
- Every H-step from H6 on ran on Tacit bde4172 (local release) installed through tt with `TT_MANIFEST_PATH`, and
  the integration tt b153d84.
- Highlights:
  - Cold `tt launch tacit`: 4 m 26 s (warm kernel caches), GR00T reported booting (optional) while the app started.
  - A re-run says "already running" in 0.6 s and restarts nothing.
  - Both refusals (chip, port) work, and so does the failure path.
  - `tt launch stop tacit` leaves a group it did not start serving.
  - The whole robot pipeline ran through `tt tacit … --json` with JSON-only stdout.
- H14 used a labelled stand-in holder. The real foreign bundle (`tt-hous/gpt-oss-20b-p150`) exits off chip 0: tt-model
  #181 in that bundle.

## GR00T (`bringup.md`)

- Hung at the same step, a syscall-free spin in `Gr00tTT.from_pretrained` right after the vision tower converts, on:
  - chip 3, cold and warm;
  - chip 0 (DECISIONS 27/31: not the device path).
- The v1-era revision d173d98ee2 (2026-09-28, image `4cfc5e1ffe29`) on chip 3: the same hang, 20 min. The
  current revision is restored in tt-model's record. The untried lever is the pre-megakernel 36a48f0767.
- It stays optional and down; it needs its author or a debug session.

## State left

Vision chip 0, speech chip 1, llm chip 2 serving and healthy; the app stopped; chip 3 free; all chips the lead's in
board.json; every chip firmware 19.17.1.0.

## Findings for other cards

- **app:**
  - `tacit up` prints the "tt-model with the co-host runtime" row twice.
  - Its failure card says `tacit up` under `TACIT_FRONTEND=tt`; it should say `tt launch tacit`.
  - `tacit down` prints no "left serving" line for a reused group.
- **speech:** logged "s2pro compiled 1 program(s) after trace capture; a parked trace may be corrupted" after its first
  request; worth a sanity check of S2 Pro output.
- **lead:** PR B's pre-check sees tt-model containers and the recipe's ports. A chip held by another runtime's
  container is left to `tacit up`'s own board check.

## Needs the user

- Push the branches and open the PRs: C and the installer-test fix to `main`, A to `beta/1.3`, B as a draft on #129.
- Before A and B: push Tacit and its release tag, and set `[tools.tacit] golden_version` to the pushed commit
  (A and B still pin cbc18b4; the final sha comes in Phase 4).
- Get tt-model-manager #214 merged and speech republished (r4); then bump PR C's tt-model pin.
- GR00T N1.7 p150 hangs on this box on every chip and revision tried. It needs the bundle's author.

## Addendum 23:03-23:14Z: the first `tt tacit` after a pin bump failed once (lead)

- Reproduced in an isolated `TT_DATA_DIR`: sequential pin bumps (8174a34 ↔ 3bdf2bc) never fail. Two `tt tacit exec
  --version` started together after a bump fail every time (3/3: `ModuleNotFoundError`, uv "failed to remove
  directory … Directory not empty"). Both find Tacit stale and run `uv tool install --force` into the same venv. The
  lead's "can't open file …/bin/tacit" is the same race. Not PR A's code: `ToolRegistry.ensure`.
- Fixed on `jashan/tool-install-lock` (from main): a per-tool flock around the reinstall, re-checked once held. Fake-mode
  test (fails without the lock). With the fix, 3/3 concurrent pairs pass, with exactly one install per pair.
- Cherry-picked into integration (366c28f), which is installed as the shared `tt`. Evidence: `hw/install-race/`.
