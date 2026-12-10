# cli: ECC verification-loop report (tt-cli `jashan/tt-robotics`)

Worktree `~/tt-cli-wt/robotics`, branch `jashan/tt-robotics` on `origin/main` 4ce8aaf. Commits:
`d5100e4` Add `tt robotics`, a pass-through to TT-Robotics; `f052c77` Carry the Hub's pipeline_tag in
`tt model list --json`; `0a811a1` Say what the first `tt robotics` is waiting for. Nothing pushed.

## Phases

| Phase | Result | What was run |
|---|---|---|
| Build | PASS | `uv build --wheel`: `tenstorrent-1.3.1-py3-none-any.whl`; it contains `tenstorrent/commands/robotics.py` and the supplement with `[tools.tt-robotics]` |
| Types | NOT CONFIGURED | tt-cli has no type checker in its project or CI; `py_compile` of the new module and fake: ok |
| Lint | PASS (new code) | tt-cli has no linter in CI. `ruff check` (the box's config, extended rules) on the new files: all checks passed after fixing two findings in the new test (`re.S`, `subprocess.run` without `check`). `src/tenstorrent/cli.py` has 7 findings on `origin/main` and the same 7 on the branch (all pre-existing lines) |
| Tests | PASS | see below |
| Security | PASS | diff grep for tokens, keys, `api_key`, private-key markers: none. No secrets in fakes. HF token is passed in the environment, never printed (as tt serve does) |
| Diff | PASS | see below |

### Tests (`.venv/bin/python -m pytest -q -p no:cacheprovider`, uv-synced worktree venv)

| Tree | Result | Evidence |
|---|---|---|
| origin/main 4ce8aaf (baseline) | 2080 passed, 11 skipped, 1 failed | baseline-main.txt |
| b6a6cd8 (forwarder; = d5100e4 before a 2-line test lint fix) | 2096 passed, 11 skipped, 1 deselected | suite-b6a6cd8.txt |
| integration 02ae7e5 (forwarder + #139 + local supplement) | 2139 passed, 11 skipped, 1 deselected | suite-integration.txt |
| 3e4f64c | 2100 passed, 11 skipped, 1 deselected | suite-3e4f64c.txt |
| a2f43e0 (= 0a811a1 before one test moved) | 2100 passed, 11 skipped, 1 deselected | suite-a2f43e0.txt |
| **0a811a1 (branch head)** | **2100 passed, 11 skipped, 1 deselected** | suite-0a811a1.txt |
| integration cfa6795 (0a811a1 + #139 + local supplement; live c915da0 has the same tree) | 2143 passed, 11 skipped, 1 deselected | suite-integration-cfa6795.txt |

The one failing/deselected test, on main and branch alike, is
`tests/unit/test_launchers.py::test_openwebui_plans_a_pull_and_a_run_and_asks_first`: it expects port 3080 free, and
TT Studio's open-webui (not ours, v3 D2) listens on 0.0.0.0:3080 here, so the launcher rightly picks 3081. The 11
skips are the hardware-only smoke tests (no `--hardware`). No test reaches the network.

New tests: `tests/cli/test_robotics_cmd.py` (16), `tests/cli/test_model_cmd.py` (+1), `tests/unit/test_bundles.py`
(+1), `tests/unit/test_community_catalog_build.py` (+2, one updated). Mutation checks (each reverted after):
forwarding with plain `ignore_unknown_options` instead of `Verbatim` fails 3 tests (`--help`, `check --help`, `--`);
`resolve` instead of `ensure` for tt-model fails 1; the shipped JSON without the tags fails the CLI test; dropping the
curated field read fails the bundles test.

### Diff (`git diff --stat origin/main..HEAD`, 15 files, +615 -74)

Product code: `commands/robotics.py` (new, 107 lines incl. docstrings), `cli.py` (+3: import, register, comment),
`tools/supplement.toml` (+20: `[tools.tt-robotics]`), `modelhub/bundles.py` (+13, #149's lines),
`community_catalog.toml` (+8: the field's doc and six tags), `community_catalog.json` (generated: `pipeline_tag` on
each of 69 rows, two lines each), `scripts/build_community_catalog.py` (+10: validate and emit the field), README (+1
row). Tests: the rest. No refactors, renames or reformatting; every file is needed by one of the two commits.
Reviewed per file for unintended changes, error handling and edge cases:
- `robotics.py`: a failed install (TT-Robotics, or tt's tt-model through the same `registry.ensure`) is a TTError
  rendered as a card by `handle_tt_errors` (tested for TT-Robotics); `exec_tty` failures (binary vanished between ensure and exec) surface as tt's crash card,
  the same as every other `exec_tty` caller.
- `_tt_binary()` falls back to `shutil.which("tt")` and leaves `TT_ROBOTICS_TT` unset when neither exists.
- An exported `TT_ROBOTICS_TT_MODEL` both wins and stops tt installing its own (tested).

## Target acceptance

VERIFIED on this box (QuietBox 2, four Blackhole p300c): the integration tt (`c915da0`, tt 1.3.1, TT-Robotics release
`1053624`) in staging (`staging.txt`, `staging-2.txt`), then installed live at `~/.local/share/tt-robotics-v3/bin/tt`,
then the human pass from fresh login shells (`human.md`): `tt --help` lists robotics; first use announces and
installs TT-Robotics; `tt robotics --help`/`--version`/`list`/`list --json`/`serve --help` are TT-Robotics' own;
exit codes 0 and 2 pass through; `tt model list --json` tags the six robotics bundles. The first-use render on a
terminal is in `first-use-render.txt`.

NOT PERFORMED: an upstream CI run (nothing is pushed, v3 D12) and the hardware suite (`pytest --hardware`; the
change has no hardware path of its own, and the chips belong to other cards, v3 D2).

```
VERIFICATION REPORT
==================
Build:     PASS
Types:     NOT CONFIGURED in tt-cli (py_compile ok)
Lint:      PASS (new code clean; 7 pre-existing findings in cli.py unchanged)
Tests:     PASS (2100/2100 run passed on 0a811a1; 11 hardware-only skipped; 1 deselected: port 3080 held by TT Studio)
Security:  PASS (0 issues)
Diff:      15 files changed (+615 -74)
Overall:   READY for PR (not pushed; PR.md in the worktree)
Target:    VERIFIED (this box, integration tt c915da0; human.md)
Next permitted step: the user pushes TT-Robotics main + its release tag, then this branch (Needs the user)
```
