# DEVSTACK-675: the `tt robotics` group and `tt robotics list`

Status on 2026-12-14 19:43 UTC: Round 1 done. Round 2 (in progress): `tt robotics` alone prints a first screen (U4).

## What was done

`tt robotics` is a new command group in tt. tt-cli only forwards it: on first use tt installs TT-Robotics and hands
every argument to its `tt-robotics` command, so the help text and the verbs live in one place (v3 D1).
`tt robotics --help` lists the commands in the order a developer uses them (Run, then Train, Integrate, Simulate,
Adapt, and the reference app). `tt robotics list` reads `tt model list --json` and keeps the bundles the Hub tags as
robotics, plus the reference app's perception models marked as such, so the two listings cannot disagree. Verified
and unverified bundles look different in the table and in `--json`. The web UI's Models page shows the same rows.
tt-cli's branch pins TT-Robotics' release `v2.1.0b1` (1e4a07f), so a first `tt robotics` installs exactly that
release, and a `tt robotics` that waited for another install now runs it instead of installing again (qa F14).

## Definition of done

| # | Point | Result | Evidence |
|---|---|---|---|
| 675.1 | `tt robotics --help` shows the group and its subcommands in developer order | PASS: through the integration tt (tt-cli jashan/tt-robotics 0a811a1 + #139, TT-Robotics main 22bdfb6) from a fresh `bash -l`: `tt --help` lists `robotics`; `tt robotics --help` is TT-Robotics' own help, Run then Reference app; exit codes pass through (`evidence/lead/fwd675-pass.txt`, 19:14 UTC) | `.orchestration/v3/evidence/lead/fwd675-pass.txt` |
| 675.2 | On this box, `tt robotics list` shows the GR00T and X-VLA bundles and nothing that is not a robotics model (perception models marked as such, v3 D5); today the Hub tags six (GR00T N1.5, N1.6, N1.7, X-VLA, RLDX-1-PT, RLDX-1-PT-IMG; v3 D18) | PASS: 6 policies + 5 perception rows, nothing else (`evidence/core/675-human.md`, lead `evidence/lead/core675-pass.txt`); through the integration tt, which reports `pipeline_tag`, the filter is strict: 17 Hub-tagged robotics bundles (6 verified, 6 more community policies, 5 perception), nothing else (`evidence/lead/fwd675-pass.txt`) | `.orchestration/v3/evidence/core/675-human.md`, `.orchestration/v3/evidence/lead/core675-pass.txt`, `.orchestration/v3/evidence/lead/fwd675-pass.txt` |
| 675.3 | Verified and unverified bundles differ visibly in the table and in `--json` | PASS: `✓ verified` vs `unverified` in the table, `verified` in `--json`, the speech co-host is the unverified row; test with an unverified row (`evidence/core/675-human.md`, lead `evidence/lead/core675-pass.txt`) | `.orchestration/v3/evidence/core/675-human.md`, `.orchestration/v3/evidence/lead/core675-pass.txt` |
| 675.4 | `tt robotics list` and `tt model list` return the same data for the same model | PASS: 11 models compared on this box, 0 different (verified, cached, hardware) (`evidence/core/675-human.md`, lead `evidence/lead/core675-pass.txt`); `test_an_installed_bundle_is_one_row_with_tt_s_data` | `.orchestration/v3/evidence/core/675-human.md`, `.orchestration/v3/evidence/lead/core675-pass.txt` |
| 675.5 | Tests cover the filter and the JSON shape | PASS: `backend/tests/test_robotics_list.py` (21 tests) | `backend/tests/test_robotics_list.py` |
| 675.UI | The Models page lists the same rows, with the same verified marking, and shows the command | PASS: the Models list on main's real API shows the same 11 rows, ids and order as the API, Verified/Unverified at a glance, the catalog's tt command copyable (`evidence/ui/675-ui-human.md`; lead's look on the real backend `evidence/lead/ui-step1-real-home-light.png`, merged a729af3) | `.orchestration/v3/evidence/ui/675-ui-human.md`, `.orchestration/v3/evidence/lead/ui-step1-real-home-light.png` |

## Round 2 (2026-12-14): the user flow, as a new user (v3 D37-D46)

`tt robotics` with no arguments now prints a first screen: what runs on each chip, the web app's address with an `ssh
-L` line when the shell came in over SSH, and three commands to try next; `--json` prints the same (GET
`/api/robotics/first`), `--help` is unchanged (onboard slice 1, main `cc010f6`). The guide, first steps and the README
open with it (DEVSTACK-687).

| # | Done means | How | Status |
|---|---|---|---|
| U4 | `tt robotics` with no arguments prints the first screen: what runs, the URL, an `ssh -L` line over SSH, three commands to try | human (over SSH and not) + tests | PENDING: built in onboard slice 1 (main cc010f6). Lead's pass from a fresh `bash -l`: the first screen in 0.5 s with what runs by chip and three commands to try, `--help` byte-identical, `--json` as CONTRACT 3; from a checkout the app reads "Not running" and so no `ssh -L` line until core's app detection lands (onboard slice 2 reruns with no variable) |

## Where

TT-Robotics `main`, local, not pushed:

- `a35ea54` Merge core slice 1: the tt robotics layout and tt robotics list
  (`backend/tt_robotics/robotics/catalog.py`, `backend/tt_robotics/robotics/api.py`, `backend/tt_robotics/cli/run.py`,
  `backend/tt_robotics/cli/demo.py`, `backend/tests/test_robotics_list.py`).
- `cc0c7b7` Show tt robotics commands where the web UI still wrote tt tacit (lead commit on main).
- `a729af3` Merge ui step 1: Models is the home page, on the real API (`web/src/pages/Models.tsx`,
  `web/src/pages/Model.tsx`, `web/src/components/robotics/`, `web/src/lib/robotics.ts`).
- `2edb86c` Merge qa slice 1 (`tests/e2e/v3/test_675_list.py`, `tests/e2e/v3/test_cli.py`).
- `3fc2592` Merge core slice 8: help that wraps whole sentences, a plainer demo status (qa F6;
  `backend/tt_robotics/cli/__init__.py`).

The release tag `v2.1.0b1` (`1e4a07f`: main 2e3d9d5 plus the built web UI) contains them; local, not pushed.

tt-cli branch `jashan/tt-robotics` (in `~/tt-cli-wt/robotics`, on `main` 4ce8aaf), local, not pushed; pull request
text in its `PR.md`:

- `d5100e4` Add `tt robotics`, a pass-through to TT-Robotics (`src/tenstorrent/commands/robotics.py`,
  `src/tenstorrent/tools/supplement.toml`, README row, `tests/cli/test_robotics_cmd.py`).
- `f052c77` Carry the Hub's pipeline_tag in `tt model list --json` (`src/tenstorrent/modelhub/bundles.py`, the
  community catalog).
- `0a811a1` Say what the first `tt robotics` is waiting for.
- `a0ab6f1` Link TT-Robotics' contribution guide from the README.
- `17a08de` Let a waiting `tt robotics` run the install it waited for (qa F14; `src/tenstorrent/commands/robotics.py`).
- `3deb3b0` Pin TT-Robotics to its v2.1.0b1 release (`golden_version` in `supplement.toml` is `1e4a07f`; the README
  row opens `docs/robotics/GUIDE.md`).

## Left, and whose

- Nothing for the team.
- Needs the user: push TT-Robotics `main` and the tag `v2.1.0b1` first, then push `jashan/tt-robotics` (it already
  pins the tag's commit) and open its pull request (`PR.md`). The order and reason are in `PR.md`.
- Needs the user: close tt-cli #140, #141 and #149 in favour of that pull request; merge #139 (co-host support,
  separate).
