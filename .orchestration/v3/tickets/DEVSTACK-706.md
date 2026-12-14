# DEVSTACK-706: publish (transfer skipped, v3 D13)

Status on 2026-12-10 23:51 UTC: Done except the user's parts: the org move and OSPO review (706.1, deferred by the
user) and pushing the tag so `demo up` can fetch the release from GitHub (706.2).

## What was done

By the user's choice this ticket covers only the code parts for now (v3 D13): the reference app starts from one
stack file instead of scripts, the README and `demo up` say it is a reference app and name the non-commercial models,
there is a contribution guide, and a local release tag. All of it is on main: the stack file (see DEVSTACK-679),
`demo up` and `demo status` naming the non-commercial models, and the README and contribution guide (8136eed). The
release is cut (v3 D34): local tag `v2.1.0b1` on the release commit `1e4a07f`, main 2e3d9d5 plus the built web UI,
made by `deploy/release.sh`. tt-cli's branch pins it and the team's tt installs exactly it; nothing is pushed. The
repository does not depend on a private tt-model build. Moving the repository into the tenstorrent org and the OSPO
review are left for the user.

## Definition of done

| # | Point | Result | Evidence |
|---|---|---|---|
| 706.1 | Public in the tenstorrent org, OSPO review passed | NOT RUN: Needs you (user deferred it) | — |
| 706.2 | A tagged release that `demo up` can fetch on a clean box | PASS locally, fetch from GitHub NOT RUN: Needs you (push). Local tag `v2.1.0b1` = release commit `1e4a07f` (main 2e3d9d5 plus the built web UI; the wheel builds with the UI inside, `deploy/release.sh`); tt-cli's branch pins it (cli 3deb3b0) and the team's tt installs exactly it (`tt robotics --version` = 2.1.0b1 (1e4a07f)); the reference app on :8711 runs from it | — |
| 706.3 | README and `demo up` say HaMeR/MANO and VGGT are non-commercial | PASS: the README says HaMeR (MANO) and VGGT are non-commercial (main 8136eed), and `demo status` prints the licences line (`HaMeR/MANO and VGGT: non-commercial · S2 Pro: Fish Audio Research Licence`; lead `evidence/lead/core8-docs-pass.txt`) | `.orchestration/v3/evidence/lead/core8-docs-pass.txt` |
| 706.4 | No dependency on a private tt-model build | PASS (v2 evidence/upstream); re-checked by core | — |

## Where

TT-Robotics `main`, local, not pushed:

- `1af337a` Merge core slice 4: stack files, serve/stop --stack, demo on a stack (`stacks/reference.yaml`; the deploy
  scripts and systemd units removed; `deploy/release.sh` changed).
- `f02612b` Merge core slice 5: cold-cycle fixes and no more hard-coded paths.
- `ea23c0b` Merge core slice 6 (the vision co-host's paths come from the checkout).
- `1a39faa` Merge v2/upstream: Tacit on tt-model main and tt-cohost (v2; 706.4).
- `8136eed` Merge docs: the tt robotics guide, walkthroughs and contribution guide (`README.md`, `CONTRIBUTING.md`;
  see DEVSTACK-687).
- `2e3d9d5` Set the version to 2.1.0b1 for the tt robotics release (`backend/tt_robotics/__init__.py`; v3 D34).

The release tag `v2.1.0b1` (`1e4a07f` Release v2.1.0b1 with the built web UI: main 2e3d9d5 plus `web/dist`)
contains them; local, not pushed.

tt-cli branch `jashan/tt-robotics` pins TT-Robotics to that release commit (`3deb3b0`, `golden_version` =
`1e4a07f`); local, not pushed. Its `PR.md` says to push TT-Robotics `main` and the tag first.

## Left, and whose

- Nothing for the team.
- Open question for the user: whether the team's own tooling, `deploy/team/**`, which hard-codes `~/tacit` paths,
  is published with the repository (noted in ACCEPTANCE 679.6 and qa finding F10).
- Needs the user: push TT-Robotics `main` and the tag `v2.1.0b1`, so `demo up` can fetch the release on a clean box
  (706.2); then the tt-cli branch (see DEVSTACK-675).
- Needs the user: move the repository into the tenstorrent org and pass the OSPO review (706.1, deferred).
