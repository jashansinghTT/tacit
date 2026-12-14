# DEVSTACK-677: `tt robotics status`, `stop`, `logs`

Status on 2026-12-14 19:43 UTC: Round 1 done. Round 2 (in progress): `status` names the app that answers and its home
(U1).

## What was done

`tt robotics status` shows everything robotics that runs on the machine: one row per model, each member of a co-host
container as its own row, with its chips, endpoint and health (`ready`, `busy`, `starting`, `down`). `--json` gives the
same data in a stable shape, and the web API returns the same. `tt robotics stop NAME` and `stop --stack FILE` stop
what was asked and nothing else; `tt robotics logs NAME` shows a model's or a co-host member's log. The Models page in
the web UI shows the running models with Stop and Logs and the matching commands. Stop was pressed for real on this
box from the Models page, on X-VLA, in core's and ui's chip windows (22:10 and 22:44 UTC; see 676.UI and 680.UI).

## Definition of done

| # | Point | Result | Evidence |
|---|---|---|---|
| 677.1 | With a policy and a perception stack running, one row per model incl. each co-host member, right chips and endpoints | PASS: 19:01 UTC, X-VLA on chip 3 and the reference stack: 9 rows, each co-host member its own row, chips and endpoints match docker (`evidence/core/677-human.md`, lead `evidence/lead/core677-pass.txt`) | `.orchestration/v3/evidence/core/677-human.md`, `.orchestration/v3/evidence/lead/core677-pass.txt` |
| 677.2 | `--json` gives the same data in a stable shape | PASS: `{models, app, free_chips, command}`, each row a stable shape pinned by `test_status_json_is_stable`; GET /api/robotics/status the same (`evidence/core/677-human.md`, lead `evidence/lead/core677-pass.txt`) | `.orchestration/v3/evidence/core/677-human.md`, `.orchestration/v3/evidence/lead/core677-pass.txt` |
| 677.3 | `stop --stack FILE` stops everything the stack started and nothing else | PASS: both `stop --stack` runs left X-VLA (not the stack's) serving; a reused instance is left running (test); qa on the release: X-VLA kept, nothing of the stack left | `.orchestration/v3/evidence/core/cold-cycle.md`, `.orchestration/v3/evidence/qa/final/README.md` |
| 677.4 | A model in a long request shows as busy | PASS: S2 Pro `busy` (the co-host's device_owner) during a 25.5 s TTS request, then `ready`; the 120 s rule tested (`evidence/core/677-human.md`, lead `evidence/lead/core677-pass.txt`); qa confirmed independently after train's window (S2 Pro busy 21:42:03-16 during a 16.2 s TTS, then ready; Whisper ready throughout; `evidence/qa/after-windows.md`) | `.orchestration/v3/evidence/core/677-human.md`, `.orchestration/v3/evidence/lead/core677-pass.txt`, `.orchestration/v3/evidence/qa/after-windows.md` |
| 677.5 | Tests cover a co-host container fixture with several published ports | PASS: `backend/tests/test_robotics_status.py` (21 tests) on recorded vision (21000-21004) and speech (21010-21013) co-hosts | `backend/tests/test_robotics_status.py` |
| 677.UI | Running models on the Models page: busy/ready/down, Stop and Logs with their commands | PASS: Running on the real box, one row per model and co-host member as the API, ready on the box and busy/starting/down with their reason on the mock, Logs with real lines and `tt robotics logs NAME --follow`, Stop with its command and what it frees up to the confirmation (`evidence/ui/677-ui-human.md`); Stop pressed for real on the reference app's Models page at 22:10 and 22:44 UTC stopped X-VLA and freed chip 3 | `.orchestration/v3/evidence/ui/677-ui-human.md`, `.orchestration/v3/evidence/core/676ui-2210/`, `.orchestration/v3/evidence/ui/slot-2244/` |

## Round 2 (2026-12-14): the user flow, as a new user (v3 D37-D46)

`status`, `demo status` and `ui` name the app that answers on the app's ports (8710-8729) and its home; an app of
another home is named with `tt robotics ui --replace` (core round 2, main `15b5f50`). `run.md` explains that line
(DEVSTACK-687).

| # | Done means | How | Status |
|---|---|---|---|
| U1 | `tt robotics status`, `demo status` and `ui` name the current app (the release) with no environment variable; one app runs, on :8710; no legacy-home notice after the migration | human + tests (a foreign app on the port, a legacy home) | PENDING: built (core, main 15b5f50). Box consolidated 19:01-19:04 (one app, the release, on :8710 from `~/.tt-robotics`; `evidence/core/r2/box-move.txt`); lead's pass through the team's tt on main+core with no variable: the first screen, `home`, `status` and `ui` name that app and its home, `ui` starts nothing. PASS once the v2.1.0b2 install shows it and qa confirms |

## Where

TT-Robotics `main`, local, not pushed:

- `640f288` Merge core slice 3: tt robotics status, stop and logs (`backend/tt_robotics/robotics/running.py`,
  `backend/tt_robotics/cli/run.py`, `backend/tt_robotics/robotics/api.py`, `backend/tests/test_robotics_status.py`,
  `backend/tests/fixtures/running/`).
- `4b94092` Merge core's slice 3 follow-ups: local co-host stop, quieter notice.
- `14fcf0b` Merge core's fix: a status row's bundle defaults to empty.
- `1af337a` Merge core slice 4 (`stop --stack`).
- `a729af3` Merge ui step 1 (`web/src/components/robotics/StopDialog.tsx`, `LogsDialog.tsx`, `web/src/pages/Models.tsx`).
- `2edb86c` Merge qa slice 1 (`tests/e2e/v3/test_677_status.py`).

The release tag `v2.1.0b1` (`1e4a07f`: main 2e3d9d5 plus the built web UI) contains them; local, not pushed.

## Left, and whose

- Nothing for the team.
- Needs the user: push TT-Robotics `main` and the tag `v2.1.0b1`.
