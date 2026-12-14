# Handoff: cli (tt-cli `jashan/tt-robotics`)

Reviewed by the lead 19:31 UTC: READY. Round 2 accepted by the lead 20:28 UTC; card done. The user pushed 22afce2 as #163; the planning session pushes 09a2782 to it. Nothing pushed by this card (v3 D12).

## Round 2 (D46), 2026-12-14 19:32 UTC: rebased onto tt-cli main with #139

- `jashan/tt-robotics` rebased onto tt-cli `origin/main` c48cbf4 (#139 and `tt secrets` in main): `ca50d2a` `14b7270`
  `6df3945` `6c57165` `3ae8ba1` `22afce2` (same six changes; 16 files, +701 −81 against main). Old head kept as
  `jashan/tt-robotics-r1` = 3deb3b0. Conflicts were only with `tt secrets` (README row, cli.py import, supplement's
  `[images.openbao]`): both sides kept. The pipeline_tag commit regenerates `community_catalog.json` over main's newer
  catalog (one more entry; `--check` green).
- Suites (`.venv/bin/python -m pytest`, fake mode): branch 2265 passed, 11 skipped, 1 failed; main c48cbf4 alone 2243
  passed, 11 skipped, 1 failed. The one failure is main's, not the branch's: `test_openwebui_plans_a_pull_and_a_run_and_asks_first`
  fails on this box on main too (TT Studio's open-webui holds :3080). `evidence/cli/r2-suite-branch.txt`, `r2-suite-main-c48cbf4.txt`.
  ruff: no new finding in any changed file.
- `build-integration.sh`: no #139 merge any more; `TT_ROBOTICS_TAG=<tag>` installs an existing ~/tacit release tag
  (the exact commit the branch pins) instead of making a release commit. Staging build `f436d8c` with v2.1.0b1, proven
  with a scratch TT_DATA_DIR: `evidence/cli/r2-staging.txt`. Live team tt not rebuilt (D46).
- **v2.1.0b2 (D46 step 3, lead 20:21 UTC), done 20:26 UTC.** Head `09a2782` Pin TT-Robotics to its v2.1.0b2 release:
  `[tools.tt-robotics] golden_version` = 89faaab35692f84ac8874e42bd8e374de25b9ed5 (one line). It is one fast-forward
  commit on `22afce2`, which the user pushed (#163); not pushed by me. Release checked first: version 2.1.0b2
  (`backend/tt_robotics/__init__.py`), web/dist in the tree (90 files), docs/robotics/GUIDE.md and CONTRIBUTING.md
  present, dependency list identical to v2.1.0b1 (b203bcb) and the old 1e4a07f, so the "about 2 GB" line holds.
  - Suite on `09a2782`: 2265 passed, 11 skipped, 1 failed in 168 s, the same counts as `22afce2`; the failure is main's
    port-3080 test again (`evidence/cli/r2-suite-09a2782.txt`). A background socketserver thread printed a two-frame
    traceback at ~70 % that failed no test. The change is one TOML line, so ruff has nothing to check.
  - Staging: `TT_ROBOTICS_TAG=v2.1.0b2 build-integration.sh staging` → integration `95bda8b`; with a scratch
    TT_DATA_DIR the first `tt robotics --version` installs it and prints `tt-robotics 2.1.0b2 (89faaab)`, exit 0;
    `status` 9 ready rows; unknown verb exit 2 (`r2b2-staging-build.txt`, `r2b2-staging.txt`).
  - Live: same command with `live` at 20:25 UTC → `8f67ccb` (same tree as `95bda8b`); fresh shell: `tt robotics
    --version` = 2.1.0b2 (89faaab), `status` 9 ready rows, exit 0 (`r2b2-live.txt`).
  - App restart as the lead specified (`r2b2-restart.txt`, before and after): `env -i` login shell + env.sh (team's
    tt 1.3.1, no `TT_ROBOTICS_*`); `tt robotics demo down --keep-models` (this call also installed 89faaab into the
    live data dir; "app stopped", llm/speech/vision kept, exit 0; old pid 941394 gone) then `tt robotics ui` (app
    started in 3.1 s, exit 0). After: :8710 /api/health `version 2.1.0b2`, home ~/.tt-robotics, pid 1996096 (in
    state.json); `/` serves the UI (200, `<title>TT-Robotics</title>`); /health 200 on :20000 :21000 :21010 :21020
    (and :21001-21003; s2pro :21011 and music3 :21012 have no /health, 404 before and after); `docker ps` the same 11
    container ids and names. No model stopped or started.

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
`8f67ccb` = this branch `09a2782` + a local supplement pointing `repo` at the cli card's clone of ~/tacit (the pin,
89faaab = tag v2.1.0b2, unchanged), rebuilt 2026-12-14 20:25 UTC in the lead's window (`r2b2-live.txt`). Earlier builds: `staging.txt`, `staging-2.txt`. From now on the lead refreshes it:

```bash
TT_ROBOTICS_TAG=<tag> ~/.local/share/tt-robotics-v3/build-integration.sh staging    # an existing ~/tacit release tag
TT_DATA_DIR=$(mktemp -d) ~/.local/share/tt-robotics-v3/staging/bin/tt robotics --version   # prove with a scratch data dir (D33)
TT_ROBOTICS_TAG=<tag> ~/.local/share/tt-robotics-v3/build-integration.sh live       # switch every session
```

It fetches the tag into the cli card's own clone (`~/.local/share/tt-robotics-v3/src/tt-robotics`; with
`TT_ROBOTICS_REF=<commit>` instead it makes a release commit there with TT-Robotics' `deploy/release.sh`, tag
`integration-<sha>`), so nothing in `~/tacit` is touched, and builds this branch in a temporary worktree it removes
again. A tag that moved (like v2.1.0b1 after D48) needs `git -C <clone> tag -d <tag>` first. A new pin makes the next
`tt robotics …` reinstall TT-Robotics once (from the uv cache: seconds, unless its dependencies change); restart the
app afterwards as in Round 2 above.

## Open, and whose

- **Needs the user:** push TT-Robotics `main` (4182d1a) and its tag `v2.1.0b2` (89faaab, which the branch pins), then
  push this branch: `09a2782` is one fast-forward commit on #163's `22afce2`; close #140, #141, #149 in its favour. File the tt-cli issue drafted in `.orchestration/v3/tickets/tt-cli-smi-timeout.md`
  if wanted.
- Pin: v2.1.0b2 = 89faaab in `09a2782` (v2.1.0b1 was remade by D48, so `22afce2`'s 1e4a07f is superseded). If the tag
  is remade again before it is pushed, one commit sets `golden_version` to its new commit.
- **core (TT-Robotics), found in the human pass:** bare `tt robotics` exits 2 where tt's bare groups exit 0; the
  legacy-home notice still shows on `status` here (less often since 4b94092). (`status` landed in core slice 3.)
- **Not done, not requested:** `tt model check` handing over to `tt robotics check` (683.4); only if core asks.
- README links `https://github.com/jashansinghTT/tacit/tree/main/docs/robotics`: confirm the path when docs lands.
