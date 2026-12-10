# DEVSTACK-674: several models from one deployment file (here: `serve --stack`, `stop --stack`, `demo`)

Status on 2026-12-10 23:55 UTC: Done.

## What was done

A robotics developer can now bring up several models at once from one tt-model deployment file and take them down
again: `tt robotics serve --stack FILE`, `tt robotics status --stack FILE` and `tt robotics stop --stack FILE`. Two
stack files ship in `stacks/`: `reference.yaml` (the reference app's vision, speech and language models) and
`policy-perception.yaml`. Bring-up uses `tt-model deploy` from the tt-model that tt pins, exits 0 only when every
endpoint answers, and rolls back with one failure card naming the instance that failed (`--keep-going` keeps the
rest). A dry run only plans, and a bring-up refuses by name instead of replacing another stack's instance.

## Definition of done

| # | Point | Result | Evidence |
|---|---|---|---|
| 674.1 | The tt-model in use includes `deploy` | PASS: tt's pinned tt-model (d121c50) has `deploy up/down/status`; exit 7 with a tt-model without deploy | `.orchestration/v3/evidence/core/674-679-human.md`, `.orchestration/v3/evidence/lead/core674-pass.txt` |
| 674.2 | Bringing up a deployment file exits 0 only when every endpoint answers | PASS (cold): `serve --stack reference` started all three groups with one `tt-model deploy up`, exit 0 once every endpoint answered (3m 58s); qa on the release v2.1.0b1 from a fresh home, as `stacks.md` writes it: 3m 42s, exit 0, every endpoint | `.orchestration/v3/evidence/core/cold-cycle.md`, `.orchestration/v3/evidence/qa/final/README.md` |
| 674.3 | A failed instance rolls the deployment back with one failure card naming it; `--keep-going` keeps the rest | PASS on chips: exit 1 in 14 s, rollback, one card naming `llm`; `--keep-going` keeps the rest; qa on the release: exit 1 in ~12 s, one card naming `llm`, `--keep-going` kept vision | `.orchestration/v3/evidence/core/cold-cycle.md`, `.orchestration/v3/evidence/qa/final/README.md` |
| 674.4 | Listing a deployment's instances as JSON (chips, port, base URL, health) | PASS: `status --stack reference --json` lists chips, ports, containers, endpoints and health | `.orchestration/v3/evidence/core/674-679-human.md`, `.orchestration/v3/evidence/lead/core674-pass.txt` |
| 674.5 | Stopping a deployment stops every instance | PASS: `stop --stack reference` stopped vision, speech and llm in 7 s; `docker ps` showed only X-VLA, which the stack did not start; qa on the release: 7.0 s, exit 0, X-VLA kept, chips 0-2 free | `.orchestration/v3/evidence/core/cold-cycle.md`, `.orchestration/v3/evidence/qa/final/README.md` |
| 674.6 | Tests: flag conflicts, pull-missing step, JSON shape, with a fake tt-model | PASS | `backend/tests/test_robotics_stacks.py` (19 tests per ACCEPTANCE), `tests/contract/` |

## Where

TT-Robotics `main`, local, not pushed:

- `1af337a` Merge core slice 4: stack files, serve/stop --stack, demo on a stack. Added `stacks/reference.yaml`,
  `stacks/policy-perception.yaml`, `backend/tt_robotics/robotics/stacks.py`, `backend/tests/test_robotics_stacks.py`;
  changed `backend/tt_robotics/cli/run.py`, `tests/contract/`.
- `14fcf0b` Merge core's fix: a status row's bundle defaults to empty.
- `f02612b` Merge core slice 5: cold-cycle fixes and no more hard-coded paths.
- `ea23c0b` Merge core slice 6: dry runs start nothing, stacks refuse instead of replace
  (`backend/tt_robotics/robotics/stacks.py`, `backend/tt_robotics/cli/run.py`, `backend/tests/test_robotics_stacks.py`).
- `2edb86c` Merge qa slice 1: the v3 acceptance suites (`tests/e2e/v3/test_674_679_stacks_demo.py`).

tt side: the stacks use the tt-model that tt-cli `main` already pins (d121c50); no tt-cli change was needed for this
ticket.

## Left, and whose

- Nothing for the team. qa's final pass on the release v2.1.0b1 re-checked 674.2, 674.3 and 674.5 from a fresh home
  as `docs/robotics/stacks.md` writes them, and closed F9 (a home without its own vision build plans with the demo
  home's).
- Follow-ups (not in the release, v3 D36): `serve --stack … --keep-going` says "llm did not come up and were
  stopped" (plural verb for one instance; the text is tt-model's, `deploy up --keep-going` in tt-model-manager's
  `src/tt_kernel/cli.py`, so the fix is there); `stacks.md` runs `serve --stack fault.yaml` without showing the file or
  how to make one.
- Needs the user: push TT-Robotics `main` (nothing is pushed).
