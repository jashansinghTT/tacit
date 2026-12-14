# Handoff: cli (tt-cli `jashan/tt-robotics`)

Reviewed by the lead 19:31 UTC: READY. Nothing pushed, no PR opened (v3 D12).

## What is on the branch

`~/tt-cli-wt/robotics`, branch `jashan/tt-robotics`, on tt-cli `origin/main` 4ce8aaf (tt 1.3.1). Base choice:
CONTRIBUTING.md and `.claude/skills/feature-branch-pr` both say branch from and target `main` (releases are tags on
`main`; `beta/1.3`, which #140 used, is behind it).

| Commit | What | Why |
|---|---|---|
| `d5100e4` | Add `tt robotics`, a pass-through to TT-Robotics | v3 D1, D16: one `Verbatim` command (nothing parsed: `--help`, `--` reach TT-Robotics), `exec_tty`, lazy uv tool `tt-robotics[robot]` at a release commit, environment `TT_ROBOTICS_TT_MODEL` (ensured), `TT_ROBOTICS_TT`, `TT_ROBOTICS_FRONTEND=tt`, `HF_HOME`, `HF_TOKEN`; Workloads; README row |
| `f052c77` | Carry the Hub's pipeline_tag in `tt model list --json` | v3 D18: #149's field; the six curated robotics bundles tagged in `community_catalog.toml` (generated JSON rebuilt; the build validates the field) |
| `0a811a1` | Say what the first `tt robotics` is waiting for | v3 D23: one line before the ~2 GB first install, then tt's uv progress row |
| `a0ab6f1` | Link TT-Robotics' contribution guide from the README | 687.3: the `tt robotics` row also links TT-Robotics' CONTRIBUTING.md (where each command's code lives, adding a robot policy); suite 2100 passed, 11 skipped, 1 deselected (`suite-a0ab6f1.txt`) |
| `17a08de` | Let a waiting `tt robotics` run the install it waited for | qa F14: two calls during a (re)install from two tt builds with different pins forced a second `uv tool install --force` ("Directory not empty", exit 5) and reinstalled the old pin; registry `reuse_concurrent` (forwarder only) reuses any install another tt finished meanwhile; test with two real `tt` processes and a gated fake uv, mutation-checked |
| `3deb3b0` | Pin TT-Robotics to its v2.1.0b1 release | `[tools.tt-robotics]` golden_version = 1e4a07f (tag v2.1.0b1, version 2.1.0b1, built from TT-Robotics main 2e3d9d5, UI in the tree; dependencies unchanged so the 2 GB first-use line holds); README guide link → docs/robotics/GUIDE.md; suite 2102 passed, 11 skipped, 1 deselected (`suite-3deb3b0.txt`) |

15 files (README.md touched by two commits) (the JSON is generated: one field on 69 rows). `PR.md` (untracked) in the worktree has the title,
body, how to test, and the notes for whoever pushes.

## Merge gate

| Gate | Evidence (`.orchestration/v3/evidence/cli/`) | Result |
|---|---|---|
| tt-cli suite green on the branch | `suite-0a811a1.txt`: 2100 passed, 11 skipped (hardware-only), 1 deselected (`tests/unit/test_launchers.py::test_openwebui_plans_a_pull_and_a_run_and_asks_first`: TT Studio holds :3080 here; fails on `main` too, `baseline-main.txt`). No test reaches the network | PASS |
| Integration build suite | `suite-integration-cfa6795.txt`: 2143 passed, 11 skipped, 1 deselected | PASS |
| Diff small and in scope | `verification.md` (Diff); one test was moved by autosquash only so #139 and this branch merge cleanly in either order | PASS |
| Human pass | `human.md` (+ transcripts): fresh `bash -l`, integration tt, `tt --help`, first-use install, `tt robotics --help/--version/list/list --json/serve --help`, exit codes 0 and 2, D18 check | PASS |
| PR.md | `~/tt-cli-wt/robotics/PR.md` | done |
| ECC verification-loop | `verification.md`: READY, target VERIFIED | PASS |

Mutation checks (each reverted): no `Verbatim` → 3 tests fail; `resolve` for tt-model → 1; JSON without the tags → 1;
curated field not read → 1.

## The team's tt (live)

`~/.local/share/tt-robotics-v3/bin/tt` (first on PATH via `env.sh`) = tt-cli `jashan/tt-robotics-integration`
`a538da2` = this branch `0a811a1` + #139 + a local supplement pinning TT-Robotics release commit `8f43824`
(`integration-4b94092`, main `4b94092`: core slice 3 + the quieter notice), refreshed 19:32 UTC on the lead's
request. Proven in staging first (`staging-3.txt`); checked live from fresh login shells
(`live-refresh-4b94092.txt`): `tt robotics status` (9 rows, each co-host member its own) and `--json` answer, exit 0.
Earlier builds: `staging.txt`, `staging-2.txt`. From now on the lead refreshes it:

```bash
TT_ROBOTICS_REF=<commit> ~/.local/share/tt-robotics-v3/build-integration.sh staging
TT_DATA_DIR=$(mktemp -d) ~/.local/share/tt-robotics-v3/staging/bin/tt robotics --help   # prove with a scratch data dir (D33)
TT_ROBOTICS_REF=<commit> ~/.local/share/tt-robotics-v3/build-integration.sh live      # switch every session
```

It makes the release commit with TT-Robotics' `deploy/release.sh` in the cli card's own clone
(`~/.local/share/tt-robotics-v3/src/tt-robotics`, tag `integration-<sha>`), so nothing in `~/tacit` is touched, and
merges #139 and this branch in a temporary worktree it removes again. A new pin makes the next `tt robotics …`
reinstall TT-Robotics once (from the uv cache: seconds, unless its dependencies change).

## Open, and whose

- **Needs the user:** push TT-Robotics `main` and its tag `v2.1.0b1` (the branch already pins its commit, 1e4a07f), then push this
  branch and open its PR; close
  #140, #141, #149 in its favour. File the tt-cli issue drafted in `.orchestration/v3/tickets/tt-cli-smi-timeout.md`
  if wanted.
- Pin bumped to the final release (v2.1.0b1 = 1e4a07f) in `3deb3b0`. If the tag is remade before it is pushed, one
  commit sets `golden_version` to its new commit.
- **core (TT-Robotics), found in the human pass:** bare `tt robotics` exits 2 where tt's bare groups exit 0; the
  legacy-home notice still shows on `status` here (less often since 4b94092). (`status` landed in core slice 3.)
- **Not done, not requested:** `tt model check` handing over to `tt robotics check` (683.4); only if core asks.
- README links `https://github.com/jashansinghTT/tacit/tree/main/docs/robotics`: confirm the path when docs lands.
