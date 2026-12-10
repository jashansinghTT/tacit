# DEVSTACK-675 — core slice 1: the command layout and `tt robotics list`

Branch `v3/core` at **563b34f** (two commits on 33b1ec4: `0abcbcf` layout, `563b34f` list). Human pass run
2026-12-10 18:16:32Z from a fresh `bash -l` (`675-human.sh` → `675-human.txt`, full output). `tt-robotics` is the
branch's (worktree venv): the forwarder installs TT-Robotics from main, so `tt robotics --help` through the forwarder
build is for after the merge (675.1 below). `TT_ROBOTICS_FRONTEND=tt TT_ROBOTICS_TT=$(command -v tt)` in the script is
what the forwarder sets (CONTRACT 1), to show the wording a `tt robotics` user sees. tt is the team's 1.3.0b1.

## Definition of done

| # | Point | Result | Where (675-human.txt) |
|---|---|---|---|
| 675.1 | `--help` shows the group in developer order | **PASS on the branch**: panels Run (`list`, `logs`), Reference app (`demo`, `ui`); Train/Integrate/Simulate/Adapt appear as those cards' modules land (order is core's: `OrderedGroup`, tested with a group registered before commands). Old names hidden. Under tt the usage line is `Usage: tt robotics [OPTIONS] COMMAND`. Through the forwarder build: after merge (lead). | lines 15-89 |
| 675.2 | `list` shows GR00T and X-VLA, nothing non-robotics, perception marked | **PASS**: 11 rows on this box — policies GR00T N1.5/N1.6/N1.7, RLDX-1-PT-IMG, RLDX-1-PT, X-VLA (the six of v3 D18); perception HaMeR, Gaze-LLE, RF-DETR, VGGT-1B, Whisper (speech co-host). tt's catalog has 176 rows for p300x2; gpt-oss, the LLM co-host and tt's own Whisper are not listed. This tt reports no `pipeline_tag` yet, so policies were matched by the six known ids and the listing says so in one line (D18); with tags the filter is strict (tested). | lines 91-114 |
| 675.3 | verified and unverified differ visibly, table and `--json` | **PASS**: table column `✓ verified` (green) vs `unverified` (yellow) — the speech co-host is unverified here; `--json` `"verified": true/false`; a note says an unverified bundle asks before it serves. Test with an unverified row: `test_list_table_marks_verified_and_unverified_differently…`. | lines 94-109, 182-196 |
| 675.4 | `list` and `tt model list` give the same data for the same model | **PASS**: on this box, `tt model list --hw p300x2 --include-unverified --json` vs `tt-robotics list --json`: 11 models compared, 0 different (verified, cached, hardware). tt lists an installed bundle once per source (HuggingFace + local); list shows one row, cached/verified if either copy is (lead's note 2). Also tested on the recorded catalog (`test_an_installed_bundle_is_one_row_with_tt_s_data`). | lines 199-225 |
| 675.5 | tests cover the filter and the JSON shape | **PASS**: `backend/tests/test_robotics_list.py` (21 tests: sysfs device config, `--hw`/`--all` argv, strict tag filter, id fallback only without the key, perception rows, merge of sources, `--cached`, `--all` runs_here, 10-minute copy and `--refresh`, stale copy on failure, failure card, exact JSON row, table, API = CLI, 502 card). | suites below |
| 675.UI | Models page | ui card (GET /api/robotics/models is built and answers with the same rows: `ui` step, "11 models from the API"). | lines 258-274 |

Also checked in the pass: `list` takes 3.2-3.4 s cold, then reads the 10-minute copy; `--cached` 7 rows, `--all` 11
with RUNS HERE; the old top-level `recipes` runs and prints one stderr line, none with `--json`; `logs gr00t` is a
card with exit 2 (model logs come with step 4); `ui` finds the running reference app in `~/.tacit` without starting
anything, starts one in a fresh home (127.0.0.1:8711, `/api/health` and `/api/robotics/models` answer), says
"already running" the second time, and `demo down` stops it.

Why `--hw`: tt's device detection runs `tt-smi -s`, which hangs in the driver on this box (four tt-smi in D state
since ~17:14Z; `tt model list --json` gave no output in 10 min: `tt-model-list.{time,err}`), while
`tt model list --hw p300x2 …` answers in 3.2 s (`tt-model-list-p300x2.*`). The device config comes from sysfs
(`tt_card_type` p300c ×4, two `tt_serial`s = two boards = `p300x2`, tt's own name), v3 D17.

## Suites (worktree venv, `.venv/bin/python -m pytest`, separate calls)

| | baseline 33b1ec4 (`baseline.txt`) | commit 0abcbcf alone | HEAD 563b34f |
|---|---|---|---|
| backend/tests | 243 passed, 1 skipped | 254 passed, 1 skipped | **272 passed, 1 skipped** |
| tests/contract | 90 passed | 91 passed | **91 passed** |
| web (`tsc -b --noEmit`, eslint on commands.ts, `vitest run src/lib`) | | | 0 errors, 0 warnings, 42/42 |

Not run: the sim suite (no sim file changed and nothing there imports the CLI or the renderer); Playwright mock e2e
(ui's: four assertions read the rendered command and need `tt robotics demo …`: runs.spec.ts:16, :58,
skill-tabs.spec.ts:97, :103 — told ui at 18:17Z).

## VERIFICATION REPORT (ECC verification-loop)

```
Build:     PASS  (package imports; `tt-robotics --version` 0.17-0.22 s, same as baseline; packaging tests pass)
Types:     NOT PERFORMED for Python (no type checker configured in this repository); web tsc -b: PASS (0 errors)
Lint:      PASS for new issues: ruff on the changed files flags only import-order (I001) from an external config that
           treats tt_robotics as third-party (the repository's own convention and the baseline separate first-party
           imports); the real findings (combined import, unused noqa, subprocess check=) were fixed. eslint: 0.
Tests:     PASS  backend 272 passed / 1 skipped (+29), contract 91 passed (+1); each commit green on its own.
           Coverage not measured (not configured).
Security:  PASS  no secrets; subprocess with argv lists only (no shell); the only external input to a command is
           the `tt` path from TT_ROBOTICS_TT (set by tt) and booleans; cache file names are sanitised; never opens
           /dev/tenstorrent or runs tt-smi (sysfs reads only).
Diff:      35 files (+1926/-262, of which 719 lines are the recorded catalog fixture); all inside core's scope
           (backend/tt_robotics/{cli,robotics,commands,stack,app,_legacy}, backend/tests, tests/contract,
           docs/LIFECYCLE.md, web/src/lib/mock/commands.ts).

Overall:   READY for review
Target:    VERIFIED on this QuietBox 2 for the branch (`tt-robotics list` against tt 1.3.0b1's live catalog, 18:16Z);
           NOT PERFORMED through the forwarder build (it installs TT-Robotics from main)
Next permitted step: after merge, the lead's pass with `tt robotics --help` and `tt robotics list` through the
           integration tt; once cli ships pipeline_tag (D18), the "matched by known ids" line disappears.
```
