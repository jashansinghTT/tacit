# DEVSTACK-673: Q4 Use Case Deliverables -- tt robotics

Status on 2026-12-10 23:51 UTC: Done except 6 rows that are NOT RUN for reasons that are not the team's (the user's
org moves and publishing, a tt-cli release with #139, tt-model-manager, no VLA fine-tuning framework until Q1 2027).
Release `v2.1.0b1` cut locally; nothing is pushed.

## What was done

`tt robotics` gives robotics developers on a QuietBox 2 one place to serve robot policies, check and benchmark them,
train, simulate, prepare datasets, and run the reference app. As the user decided (v3 D1), the experience lives in
TT-Robotics; tt-cli only forwards `tt robotics …` to `tt-robotics …` and installs it on first use. The commands work
from the terminal and from the web UI, and a row passes only after someone used it as a person would on this box
(fresh login shell, real browser, real chips; v3 D14). Of the 82 definition-of-done rows in
`.orchestration/v3/ACCEPTANCE.md`, 76 PASS. Some of those PASS with a part NOT RUN for a reason outside the team: no
GR00T loads on this box (676.1, 682.1, 683.1, 684.1, 685.1), 2- and 4-chip training does not open on this board with
tt-metal 0.81.1 (680.1), Isaac Sim needs an NVIDIA GPU (685.2, 685.4), the contract's agreement and publishing and
the X-VLA change wait on the bundles' author and tt-model-manager (681.1, 681.2), and publishing waits for the push
(687.3, 706.2). The other 6 are NOT RUN with a reason that is not the team's: 678.2 (the org move), 678.4
(built PASS, published NOT RUN), 678.5 (needs tt-cli #139 released), 683.4 (`tt model check` lives in
tt-model-manager), 686.2 (no VLA fine-tuning framework yet, Q1 2027) and 706.1 (org move and OSPO review, deferred
by the user).

The release is cut (v3 D34): local tag `v2.1.0b1` on the release commit `1e4a07f` (main 2e3d9d5 plus the built web
UI); tt-cli's branch `jashan/tt-robotics` pins it (3deb3b0), and the team's tt installs exactly it. Nothing is
pushed. Per `STATUS.md`, suites on main 2e3d9d5 (the release's base): backend 591 passed, 1 skipped; contract 96;
sim 186 passed, 6 skipped; web vitest 104, mock smoke 166/166. qa's final pass on the release says SHIP
(`.orchestration/v3/evidence/qa/final/README.md`): live suites through tt 48 passed, 3 opt-in skipped; browser v3
24/24 light and dark; v2 read-only on the reference app 84 passed, 10 skipped, 0 failed; the cold stack rows (674.2,
674.3, 674.5, 676.2, 677.3) re-checked from a fresh home as the docs write them.

## Tickets

| Ticket | Title | Status | Note |
|---|---|---|---|
| DEVSTACK-674 | several models from one deployment file (`serve --stack`, `stop --stack`, `demo`) | Done | `DEVSTACK-674.md` |
| DEVSTACK-675 | the `tt robotics` group and `tt robotics list` | Done | `DEVSTACK-675.md` |
| DEVSTACK-676 | `tt robotics serve` | Done except a GR00T serve, 676.1 (the bundles' author) | `DEVSTACK-676.md` |
| DEVSTACK-677 | `tt robotics status`, `stop`, `logs` | Done | `DEVSTACK-677.md` |
| DEVSTACK-678 | co-host support (dependency) | Done except 678.2, 678.4 published and 678.5 (the user's) | `DEVSTACK-678.md` |
| DEVSTACK-679 | `tt robotics demo` | Done | `DEVSTACK-679.md` |
| DEVSTACK-680 | `tt robotics train` | Done except 2- and 4-chip training, 680.1 (tt-metal) | `DEVSTACK-680.md` |
| DEVSTACK-681 | policy-server contract | Done except agreement and publishing, 681.1, and X-VLA on a chip, 681.2 (the user's) | `DEVSTACK-681.md` |
| DEVSTACK-682 | `tt robotics spec` | Done except a served GR00T, 682.1 (the bundles' author) | `DEVSTACK-682.md` |
| DEVSTACK-683 | `tt robotics check` | Done except 683.4 (tt-model-manager, the user's) and a served GR00T, 683.1 | `DEVSTACK-683.md` |
| DEVSTACK-684 | `tt robotics bench` | Done except GR00T's numbers, 684.1 (the bundles' author) | `DEVSTACK-684.md` |
| DEVSTACK-685 | `tt robotics sim` | Done except GR00T in the loop, 685.1 (the bundles' author), and Isaac Sim, 685.2/685.4 (needs an NVIDIA GPU) | `DEVSTACK-685.md` |
| DEVSTACK-686 | `tt robotics dataset` and `finetune` | Done except 686.2 (no framework until Q1 2027) | `DEVSTACK-686.md` |
| DEVSTACK-687 | docs | Done except publishing, 687.3 (the user's push) | `DEVSTACK-687.md` |
| DEVSTACK-706 | publish (transfer skipped, v3 D13) | Done except 706.1 (org move, deferred by the user) and fetching the tag from GitHub, 706.2 (the user's push) | `DEVSTACK-706.md` |

## Where

TT-Robotics `main` (local, not pushed), merges since the v3 plan: `a35ea54` core slice 1, `617c7f1` core slice 2,
`640f288` core slice 3 (+ `4b94092`), `a729af3` ui step 1, `39dee2d` policy slice 1 (+ `7906456`), `c0d0eaa` train
slice 1, `1af337a` core slice 4 (+ `14fcf0b`), `ca88326` data slice 1, `f02612b` core slice 5, `f4f3f6f` data slice 2,
`89bec1f` ui step 2, `ea23c0b` core slice 6, `2edb86c` qa slice 1, `f697b1b` ui (a dataset that does not fit reads
as an answer), `ccf9e4a` core slice 7, `1e6f6e3` train slice 2 (a served policy in the sim, `--take-chips` and
`--restore`), `3fc2592` core slice 8, `8136eed` docs (the guide, walkthroughs and contribution guide), `1c1ccfa` core
(restore the vision co-host from the build of the image that ran), `1839b25` docs, `e5af836` train, `adba841` docs
(qa F13), `3477da5` docs, `c0936e5` train, `be98b71` policy (qa F15), `944a638` docs (first-steps after qa's walk),
`2624f38` core (qa F16), `cdbb34e` ui (the Sim tab, 685.UI), `2e3d9d5` Set the version to 2.1.0b1.

The release's base is main `2e3d9d5`; later commits on main are the lead's records and qa's tests (`7c763fa`, no
product file). The local tag `v2.1.0b1` =
`1e4a07f` (Release v2.1.0b1 with the built web UI) contains every merge above; not pushed.

tt-cli `jashan/tt-robotics` (local, not pushed; `PR.md` holds the pull request text): `d5100e4`, `f052c77`,
`0a811a1`, `a0ab6f1` (README links the contribution guide), `17a08de` (qa F14), `3deb3b0` (pins `v2.1.0b1`,
`1e4a07f`) on `main` 4ce8aaf.

## Left, and whose

Team:

- Nothing open. Follow-ups written down but not in the release (v3 D35, D36): the Train page's take-chips option
  (`v3/ui` 93d3e6b), an exit-7 answer reading "Failed" in the job status, the plural verb in tt-model's `deploy up
  --keep-going` message that `serve --stack` quotes, and `stacks.md` showing the fault stack file it runs.

Needs the user:

- Push TT-Robotics `main` and the tag `v2.1.0b1`; then push the tt-cli branch `jashan/tt-robotics` (it already pins
  the tag's commit) and open its pull request (order in its `PR.md`); close tt-cli #140, #141, #149 in its favour;
  merge #139 (675, 687.3, 706.2).
- Move `jashansinghTT/tt-cohost` and this repository into the tenstorrent org; OSPO review (678.2, 706.1).
- Publish the vision co-host package (678.4); release tt-cli with #139 (678.5).
- Review the release post draft, `docs/robotics/blog-draft.md` (687.4, ready for review).
- The bundles' author, Hyunggi Chang: GR00T N1.5, N1.6 and N1.7 stall at load on this QuietBox 2
  (`.orchestration/v3/evidence/policy/bundles-on-qb2.md`; 676, 681-685); agree the policy-server contract (681.1) and
  take the X-VLA contract patch (681.2).
- tt-model-manager: publish the contract in its docs (681.1); a pull request so `tt model check` sends the contract's
  request (683.4).
- Decide whether the team's own tooling, `deploy/team/**`, ships when the repository is published (679, 706).
- Paste these notes into the Jira tickets.
- A separate note, not a ticket of this epic: `tt-cli-smi-timeout.md` in this folder is a drafted tt-cli issue
  (`tt model list` and `tt serve` hang forever when tt-smi blocks opening a chip), for the user to file.

Follow-ups (not acceptance rows):

- The Train page's take-chips option (v3 D35; DEVSTACK-680). The command's `--take-chips` passes 680.3; ui's page
  side is on `v3/ui` 93d3e6b, not merged.
- An exit-7 answer (X-VLA in the Sim tab) still reads "Failed" in the job status (DEVSTACK-685, a known nit for
  later).
- 2- and 4-chip training does not open on this board with tt-metal 0.81.1 (DEVSTACK-680; a tt-metal fix).
- Isaac Sim needs a host with an NVIDIA GPU (DEVSTACK-685).
