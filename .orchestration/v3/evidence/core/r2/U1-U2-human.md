# core, round 2, slice 1: one home (U1, U2; v3 D38, D44)

Branch `v3/core` at **47825b0** = main 522e241 + `9ff6f1c` (one home, the app of another home, `home`, `home migrate`,
`ui --replace`) + `47825b0` (`home migrate` refuses in a checkout unless `TT_ROBOTICS_HOME` names the target).
Human pass on this box, 2026-12-14, every step from a plain `bash -l` with the team's tt added to PATH and no
`TT_ROBOTICS_*`/`TACIT_*` variable unless the command line sets one (`step.sh`/`box-step.sh` print the count, 0 each
time). `$WT` = v3/core's `tt-robotics` (a checkout); `tt robotics` = the team's tt with the release 2.1.0b1.

Files: `box-move.txt` (step 2, the box: 19:01:42-19:05Z), `counts-and-health.txt` (row counts, model health, 19:15Z),
`u1-checks.txt` (U1 after the move, 19:15:58Z), `suites-47825b0.txt`.

## What happened, in order (UTC)

| Time | Step | Result |
|---|---|---|
| 18:56 | read-only, scratch home, `$WT` status / demo status / home / ui / `home migrate --from ~/.tacit --dry-run` | both apps named (2.0.0b2 from ~/.tacit on :8710, 2.1.0b1 from the demo home on :8711), `ui` started nothing, migrate refused: "~/.tacit is in use: its app (pid 4189498, …:8710)" with the stop command |
| 19:01:42 | before: `tt robotics demo status` (the release, no variable) | home `~/.tacit`, app = the 2.0.0b2 one on :8710, every group "blocked" by its own container (the old home's records): the problem the user reported |
| 19:01:54 | `TT_ROBOTICS_HOME=~/.tacit tt robotics demo down --keep-models` | app stopped; gr00t/llm/speech kept, vision left running |
| 19:01:55 | `TT_ROBOTICS_HOME=…/demo-home tt robotics demo down --keep-models` | app stopped; llm/speech/vision kept |
| 19:01:55 | look | :8710 and :8711 answer nothing; all four model containers up |
| 19:02:02-12 | **slip**: `$WT home migrate --from demo-home` then `$WT home migrate`, no TT_ROBOTICS_HOME | `$WT` is a checkout, whose home is the repository: both copied into ~/tacit-wt/v3-core and ~/.tacit renamed to its backup. The dry run said "into ~/tacit-wt/v3-core"; I ran the real one without reading it |
| 19:03:25 | undone | removed exactly what that run created in the worktree (by birth time 19:02:04-13: `build/`, `logs/`, `tools/` and ten entries in `data/`, `run/`; the worktree's own `data/models`, `run/cache`, `run/health.json` predate it and stayed); the untouched backup renamed back to `~/.tacit`. Nothing was lost: the copy never overwrites and ~/.tacit was only renamed |
| 19:03:58 | `$WT home migrate` (after 47825b0) | refused, exit 2: "This is a source checkout: its home is the repository … TT_ROBOTICS_HOME=~/.tt-robotics tt-robotics home migrate" |
| 19:04:00-09 | `TT_ROBOTICS_HOME=~/.tt-robotics $WT home migrate --from …/demo-home` (--dry-run, then real) | "into ~/.tt-robotics": 39775 files (2.7 GB) copied, `tt_robotics.db` copied; the demo home left in place |
| 19:04:09-20 | `TT_ROBOTICS_HOME=~/.tt-robotics $WT home migrate` (--dry-run, then real, `--json`) | nothing runs from ~/.tacit; 144 files (107.6 MB) copied, 137 already there, 9 kept as the home has them (the demo home's newer vision build, logs, `run/state.json`); database: 9 jobrow, 4 skillrow, 2 user added; ~/.tacit kept as `~/.tacit-backup-20261214T190420Z` |
| 19:04:25 | `tt robotics ui` (the release, no variable) | the app on http://127.0.0.1:8710 from ~/.tt-robotics in 2.3 s (pid 941394) |
| 19:04:37 | `tt robotics demo status`, `tt robotics status` (no variable) | home ~/.tt-robotics, app running at :8710, vision/speech/llm ready, gr00t optional (X-VLA holds chip 3); status: all nine models ready, "Reference app: running at http://127.0.0.1:8710"; no old-home notice |
| 19:15:30 | counts and health | target = the sums: skillrow 9 = 5 + 4, jobrow 31 = 22 + 9, user 9 (7 + 7, 5 shared); skill dirs 9; onboard's run `tr_5112c0eb` and dataset `ds_aead7244` (under its skill) and both its skills identical to the demo home's; the 4 old skills identical to the backup's; 21000/21010/21020/20000 `/health` 200; sizes: ~/.tt-robotics 3.0G, backup 280M, demo home 2.8G |
| 19:15:58 | U1 again (`u1-checks.txt`) | the release names the app on :8710 from ~/.tt-robotics; only :8710 listens (8711 free); from a scratch home `$WT status`, `demo status` and `ui` name it as another home's ("TT-Robotics 2.1.0b1 from ~/.tt-robotics, not this home's …; `tt-robotics ui --replace` replaces it") and `ui` starts none (one listener on 8710-8729); `home`: this home, no old home; `home migrate`: "Nothing to migrate" |

The lead's guards for this step (19:01:36Z) arrived six seconds before I started and I had not read them: (a) the dry
runs ran after the apps stopped, not before, and the per-DB row counts were taken afterwards (`counts-and-health.txt`:
the sources are unchanged, the demo home in place and ~/.tacit as its backup, so the sums are checkable); (b) after
each `demo down` I checked docker (all four containers up) but not the `/health` of 21000/21010/21020/20000 until
19:15Z (200 each). The lead checked (c) and (d) read-only at 19:05Z.

## Definition of done

| # | Point | Result |
|---|---|---|
| U1 | `tt robotics status`, `demo status` and `ui` name the current app with no variable; one app, on :8710; no old-home notice after the migration | **PASS** on this box with the release: 19:04:37Z and 19:15:58Z (home ~/.tt-robotics, the app on :8710, 8711 free, no notice). The branch's detection of an app of another home on the real box: 18:56Z (two apps) and 19:15:58Z (scratch home). Tests: `test_home.py` (a foreign app on 8710 and on 8711, a legacy home, an app running in the legacy home, `ui --replace` stops only a TT-Robotics app: D44), `test_stack.py::test_up_never_starts_a_second_app_beside_another_homes_app` |
| U2 | A legacy ~/.tacit is migrated safely (backup, only when idle) or the CLI prints the one command; nothing deleted | **PASS**: refused while its app ran (18:56Z, the stop command printed), moved when idle (19:04:20Z), kept whole as `~/.tacit-backup-20261214T190420Z`; the state-reading commands name `home migrate` once a day while ~/.tacit exists (`test_legacy.py`, `test_home.py`) |

## VERIFICATION REPORT (ECC verification-loop)

```
Build:     PASS  (Python, nothing to build; every changed module imports and compiles)
Types:     n/a   no Python type checker configured; web untouched
Lint:      PASS* ruff F/E9 on the changed files: 2 unused imports in backend/tests/test_home.py (stack, cli.home),
           test-only, fixed in the next slice; test_robotics_serve.py:127's F541 predates this round
Tests:     PASS  at 47825b0: backend 609 passed / 1 skipped, contract 97 (suites-47825b0.txt); the tree stays clean
Security:  PASS  stops only app processes (the 2.0.0b2 and the release app, `demo down --keep-models`); no model, no
           chip, no docker kill/rm; `ui --replace` signals only a pid that answers as a TT-Robotics app on 8710-8729
           and whose command line is TT-Robotics' (test); migrate never overwrites or deletes; tests fake HOME, the box
           and processes
Diff:      9ff6f1c (one home, apps of other homes, home/home migrate, ui --replace, docs lines D44, LIFECYCLE),
           47825b0 (checkout guard)

Overall:   READY for review
Target:    VERIFIED on the box: U1 (with the release, no variable), U2 (the real ~/.tacit and demo home)
```
