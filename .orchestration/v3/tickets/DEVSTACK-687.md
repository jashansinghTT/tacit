# DEVSTACK-687: docs

Status on 2026-12-10 23:51 UTC: Done except publishing (687.3): the docs and the tt-cli README link go public with
the push of TT-Robotics `main` and the tt-cli branch (Needs the user).

## What was done

The docs card wrote a user guide for `tt robotics` and a walkthrough for each stage, run on this box through
`tt robotics …` from a fresh login shell, with the real output quoted. The README now opens with a table of the
`tt robotics` commands and states that the app in this repository is a reference app, naming its non-commercial
models. A contribution guide says which repository a change belongs to and where each command's code lives. The
older docs no longer give dead commands (`tt tacit`, `tt launch tacit`) or removed paths. A test checks that every
command's `--help` and its walkthrough agree, and a release post is drafted for review. qa followed `first-steps.md`
and `demo.md` as a new user on this box, `demo.md` cold from a fresh home (687.1 and 679.4 PASS); the two small gaps
it found in `first-steps.md` (how to free a chip, an example observation) were fixed after (944a638). On the tt-cli
branch (not pushed), the README's `tt robotics` row links the contribution guide.

Files on main:

- `docs/robotics/GUIDE.md`: what `tt robotics` is for, the stages and their order, what runs where, honest limits.
- Walkthroughs in `docs/robotics/`: `first-steps.md` (list, serve, spec, check, bench), `bench.md` (reading bench,
  the control-rate formula, `--load`), `run.md` (status, stop, logs), `stacks.md` (serve/status/stop `--stack`, dry
  run), `train.md` (cart-pole to a checkpoint and playback, `--take-chips`, `--restore`), `sim.md` (a served policy in
  the Robot Lab's MuJoCo scene, checkpoint playback, the env bridge, an Isaac Sim runbook marked not run: no GPU here),
  `datasets.md` (validate and convert on `lerobot/svla_so101_pickplace` and Isaac-GR00T's `droid_sample`),
  `finetune.md` (exit 7, Q1 2027), `demo.md` (start and stop the reference app; non-commercial models).
- `README.md` (led by the `tt robotics` command table and the reference-app statement), `CONTRIBUTING.md` (which
  repository, where each command's code lives, adding a policy on the contract).
- `docs/DEMO.md`, `docs/OVERVIEW.md`, `docs/SPEC.md`: dead `tt tacit` / `tt launch tacit` commands and removed paths
  replaced.
- `docs/robotics/blog-draft.md`: the release post draft.
- `backend/tests/test_docs_help.py`: every command's `--help` and its walkthrough's reference section agree; every
  `tt robotics …` command line in the docs is a real command with real options.

## Definition of done

| # | Point | Result | Evidence |
|---|---|---|---|
| 687.1 | A first-time user completes the first walkthrough (list, serve, spec, check, bench) without help | PASS (qa, 22:49-22:54 UTC, `evidence/qa/687-679.md`): `docs/robotics/first-steps.md` followed exactly as written through the team's tt 0354739: stop, `serve --dry-run`, serve X-VLA on chip 3 (ready in 19.5 s), spec, check, a check with its own and with a wrong observation, `--print`, `--record`/`--recorded`, bench; X-VLA left serving on :20000. One finding in the commands, not the docs: F15 (`spec --recorded` suggests a check command that fails; policy) | `.orchestration/v3/evidence/qa/687-679.md`, `docs/robotics/first-steps.md` |
| 687.2 | Every shipped command has `--help` and a walkthrough, and they agree | PASS: `backend/tests/test_docs_help.py` (26 cases) checks every shipped command's `--help` options against its walkthrough's reference table both ways; it caught train slice 2's new options before the merge and passes on main 8136eed | `backend/tests/test_docs_help.py` |
| 687.3 | The contribution guide is published and linked from this README and the tt-cli README | PASS in the repo and the forwarder branch; publishing NOT RUN: Needs you (push). `CONTRIBUTING.md` (repos, where each command's code lives, adding a policy on the contract) is on main and linked from the README; the tt-cli README's `tt robotics` row links it (cli a0ab6f1 on `jashan/tt-robotics`, suite 2100 passed / 11 skipped; not pushed) | `CONTRIBUTING.md` |
| 687.4 | The blog draft is ready for review | PASS: `docs/robotics/blog-draft.md` (about 1,200 words, numbers from the evidence, what comes in Q1 2027) is ready for review | `docs/robotics/blog-draft.md` |

## Where

TT-Robotics `main`, local, not pushed:

- `8136eed` Merge docs: the tt robotics guide, walkthroughs and contribution guide (every file above).
- `1839b25` Merge docs: say which home the walkthroughs' paths stand for (`docs/robotics/GUIDE.md`).
- `adba841` Merge docs: examples a tt-installed reader can follow (qa F13; `datasets.md`, `sim.md`).
- `3477da5` Merge docs: a saved spec cannot check frame sizes (`datasets.md`).
- `944a638` Merge docs: free a chip and write an observation in first-steps (`first-steps.md`, after qa's walk).

The release tag `v2.1.0b1` (`1e4a07f`: main 2e3d9d5 plus the built web UI) contains them; local, not pushed.

Evidence for every walkthrough run: `.orchestration/v3/evidence/docs/` (`w*.sh` scripts and `w*.txt` transcripts; a
final pass of all of them in `pass/`). qa's walk of `first-steps.md` and `demo.md`:
`.orchestration/v3/evidence/qa/687-679.md`.

tt-cli branch `jashan/tt-robotics` (local, not pushed): the README's `tt robotics` row links the contribution guide
(`a0ab6f1`) and opens TT-Robotics' guide, `docs/robotics/GUIDE.md` (`3deb3b0`).

## Left, and whose

- Nothing for the team.
- Needs the user: 687.3 publishing: push TT-Robotics `main` and the tag `v2.1.0b1`, then the tt-cli branch
  `jashan/tt-robotics` and its pull request (see DEVSTACK-675).
- Needs the user: 687.4, review `docs/robotics/blog-draft.md` (ready for review).
