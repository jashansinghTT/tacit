# DEVSTACK-679: `tt robotics demo`

Status on 2026-12-10 23:51 UTC: Done.

## What was done

`tt robotics demo up` starts the reference app and its models from one stack file, `stacks/reference.yaml`, through
tt-model's deploy; `demo down` stops them and frees the chips. Running `up` twice does not start a second copy. The
output says it is a reference app, not a product, and names the models licensed for non-commercial use (HaMeR/MANO and
VGGT). The old scripts (`deploy/stack.sh`, `deploy/pull-models.sh`, `deploy/stack.yaml`, the v1 scripts) and the
hard-coded home paths are gone. On this box, starting from nothing, `demo up` took 4m 54s and 3m 57s in two runs and
`demo down` 11 s. qa then started and stopped it from `docs/robotics/demo.md` alone, from a fresh home (`demo up` cold
in 4m 21s, `demo down` in 8.5 s). Since then `demo up` names the setup command as the user types it,
`tt robotics demo setup` (qa F16), `demo status` says what the reference app is and names an optional group that is
not served, and an app started without a web build says so (qa F12).

## Definition of done

| # | Point | Result | Evidence |
|---|---|---|---|
| 679.1 | `demo up` ends with all models healthy and the app at the printed URL | PASS cold, twice: `demo up` in 4m 54s and 3m 57s, exit 0, all nine models ready, the app at the printed URL (`evidence/core/cold-cycle.md`); confirmed independently by qa from a fresh home following demo.md (22:54-23:04 UTC, `evidence/qa/687-679.md`) | `.orchestration/v3/evidence/core/cold-cycle.md`, `.orchestration/v3/evidence/qa/687-679.md` |
| 679.2 | `demo down` leaves no demo containers or processes and frees all four chips | PASS: `demo down` in 11 s; no demo container or process left, chips 0-2 free by the driver's holders, nothing on the app's port (`evidence/core/cold-cycle.md`); confirmed independently by qa from a fresh home following demo.md (22:54-23:04 UTC, `evidence/qa/687-679.md`) | `.orchestration/v3/evidence/core/cold-cycle.md`, `.orchestration/v3/evidence/qa/687-679.md` |
| 679.3 | Running `up` twice does not start a second copy | PASS: a second `demo up` says already running and starts nothing (`evidence/core/674-679-human.md`, lead `evidence/lead/core674-pass.txt`); confirmed independently by qa from a fresh home following demo.md (22:54-23:04 UTC, `evidence/qa/687-679.md`) | `.orchestration/v3/evidence/core/674-679-human.md`, `.orchestration/v3/evidence/lead/core674-pass.txt`, `.orchestration/v3/evidence/qa/687-679.md` |
| 679.4 | A new person starts and stops it from the documentation alone | PASS (qa, 22:54-23:04 UTC, `evidence/qa/687-679.md`): `docs/robotics/demo.md` alone, from a fresh home: `demo up` cold in 4m 21s (exit 0), a second `demo up` starts nothing, `demo open`, `demo status`, `demo down` in 8.5 s with chips 0-2 free and nothing on :8711; the stack then brought back from the demo home (4m 12s, app on :8711). Nit F16: `demo up` names the old setup command (core) | `.orchestration/v3/evidence/qa/687-679.md`, `docs/robotics/demo.md` |
| 679.5 | Output says reference app, not a product; names the non-commercial models | PASS: "an example of what the chips do together, not a product" and the licences (HaMeR/MANO and VGGT non-commercial) in `demo up`/`status` output (`evidence/core/674-679-human.md`, lead `evidence/lead/core674-pass.txt`) | `.orchestration/v3/evidence/core/674-679-human.md`, `.orchestration/v3/evidence/lead/core674-pass.txt` |
| 679.6 | `deploy/stack.sh`, `deploy/pull-models.sh`, hard-coded paths replaced by a stack file | PASS (main ea23c0b): `deploy/stack.sh`, `pull-models.sh`, `stack.yaml` and the v1 scripts are gone, the stack is `stacks/reference.yaml`, scripts derive the repo root (9e0f717), and qa F10's leftovers are gone (22eab70: the showreel's defaults and the vision co-host's README/tt-model.yaml paths come from the checkout). `git grep` outside the team's own tooling finds one doc example left, `docs/SPEC.md` (`~/tt-robotics/data/`, docs card); `deploy/team/**` is the team's tooling (706) | `stacks/reference.yaml`, `docs/SPEC.md`, `~/tt-robotics/data/` |

## Where

TT-Robotics `main`, local, not pushed:

- `a35ea54` Merge core slice 1 (the `demo` group, `backend/tt_robotics/cli/demo.py`).
- `1af337a` Merge core slice 4: stack files, serve/stop --stack, demo on a stack (added `stacks/reference.yaml`;
  removed `deploy/stack.sh`, `deploy/pull-models.sh`, `deploy/stack.yaml`, `deploy/vision-up.sh`,
  `deploy/vision-down.sh`, `deploy/watchdog.py` and the `deploy/systemd/` units).
- `f02612b` Merge core slice 5: cold-cycle fixes and no more hard-coded paths (`showreel/`, `scripts/e2e/`,
  `tests/e2e/`).
- `ea23c0b` Merge core slice 6 (`models/cohost-vision/README.md`, `models/cohost-vision/tt-model.yaml`, `showreel/`).
- `2edb86c` Merge qa slice 1 (`tests/e2e/v3/test_674_679_stacks_demo.py`).
- `ccf9e4a` Merge core slice 7: lock refusal first, the latest vision build, apps without a web build (qa F12;
  `backend/tt_robotics/cli/demo.py`, `backend/tt_robotics/stack.py`).
- `3fc2592` Merge core slice 8: help that wraps whole sentences, a plainer demo status
  (`backend/tt_robotics/cli/stack.py`).
- `8136eed` Merge docs: the tt robotics guide, walkthroughs and contribution guide (`docs/robotics/demo.md`, which
  qa followed for 679.4; the `docs/SPEC.md` path example named in 679.6 replaced).
- `2624f38` Merge core: name the setup command as the user types it (qa F16; `backend/tt_robotics/assets.py`).

The release tag `v2.1.0b1` (`1e4a07f`: main 2e3d9d5 plus the built web UI) contains them; local, not pushed.

## Left, and whose

- Nothing for the team.
- Open question for the user (DEVSTACK-706): `deploy/team/**` is the team's own tooling and hard-codes `~/tacit`
  paths; whether it ships when the repository is published.
- Needs the user: push TT-Robotics `main` and the tag `v2.1.0b1`.
