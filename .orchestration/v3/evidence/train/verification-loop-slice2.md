# train slice 2: verification-loop report

Written 2026-12-10 20:58 UTC. Branch `v3/train` at `cc31ef8` (main `c8a0965` merged in at `57e248f`), worktree
`~/tacit-wt/v3-train`, its own `.venv` (Python 3.12). The slice's own commits (`git log main..v3/train --no-merges`):
`ce13204`, `fd2585b`, `f79da8b` (sim MODEL), `c35ae55`, `117a6dd` (`--take-chips`, `--restore`), `cc31ef8` (lint). Nothing pushed.

| Phase | Result | What was run |
|---|---|---|
| Build | PASS | `.venv/bin/python -m py_compile` on the 10 changed .py files: ok; `tt-robotics --help` lists `train` and `sim`; `tt-robotics train --help` shows `--take-chips` and `--restore` |
| Types | NOT CONFIGURED | no type checker in the project or its CI (neither pyright nor mypy is installed) |
| Lint | PASS (new code) | ruff 0.17.7 `--select E,F,W,B,UP,SIM,I --ignore B008 --line-length 140` on the 10 changed files: one E501 the slice added in `gr00t.py` (fixed in cc31ef8); B007 at `gr00t.py` `Gr00tClient.predict_body` is main's (same finding on main's copy of the file) |
| Tests | PASS | separate calls at the final code (only cc31ef8's reflow after the backend run): `backend/tests` 463 passed, 6 skipped; `tests/contract` 92 passed; `sim/tests` 155 passed, 15 skipped. New in the slice: `sim/tests/test_served_loop.py` (7), `backend/tests/test_sim.py` (+6 for sim MODEL and POST /sim with a model), `backend/tests/test_train.py` (+10 for `--take-chips` / `--restore` on a fake tt and tt-model). Coverage not measured (pytest-cov is not in the environment) |
| Security | PASS | slice diff (`git diff main...HEAD`): no tokens, keys or passwords; no `shell=True`, `eval`, `exec`, `pickle.loads`, `--privileged`; every subprocess takes an argv list (`tt model stop TARGET`, `tt serve …`, `tt-model deploy up FILE` through core's `stacks.up`). `tt serve … --yes` serves again only a bundle that was running a moment before. `train --restore` runs what a record in the user's own data directory says (the targets it wrote), never a shell string |
| Diff | PASS | 10 files, +1518/-145, all in the card's scope: `robotics/train/` (+ `take.py`), `robotics/sim/`, `cli/train.py`, `cli/simulate.py`, `sim/tt_robotics_sim/gr00t.py` (the card says to generalise it), tests. No edits to `app.py`, `cli/__init__.py` or other cards' modules. Reviewed: every refusal of `--take-chips` comes before anything stops; the claim's `allow` admits only chips that `take.plan` then checks again; models are served again in a `finally` before the claim ends; the record is written before the first stop |

Overall: READY for review for `sim MODEL` (685.1, 685.3); `--take-chips` is READY in code and tests, its real check pending.

Target: VERIFIED on this QuietBox 2 for `sim MODEL` against policy's reference server (CPU) and the X-VLA refusal on chip
3, read-only (`685.1-685.3-sim-served-policy.md`, `685-human.txt`; X-VLA refused again at 20:50Z, exit 7, its own spec:
actions in raw model space). NOT PERFORMED: `--take-chips` / `train --restore` on real served models, and the 2- and
4-chip runs (680.1): they need the chips 0-2 window after core's cold cycle (v3 D29, D30). GR00T NOT RUN (stalls on this
box, policy's evidence).

Next permitted step: the window the lead schedules after core says the reference stack is back; then the human pass of
`--take-chips` with real output, the handoff and review.

Issues found and fixed in this slice: a controller bound the GR00T client's method at construction (late-bound, fd2585b);
the asynchronous test depended on the machine's speed (f79da8b); `--restore` skipped a record whose run had already tried
and failed to serve a model again (fixed before c35ae55); core's note that the vision co-host can come back only from the
home that built it became a check before anything stops (117a6dd).

## Re-run after the --take-chips window (21:50 UTC, v3/train at 63fe85b, main 60ae15d merged in)

Commits since cc31ef8: bad72d3 (restore through the stack that runs the instance), 5b3436b (multi-chip groupings and
mesh shape, failure cards without tt-metal's backtrace), a654b2f + its revert 2a0c544, 7b51608 (`train --restore` serves
what it can). Build: py_compile ok. Lint: the same selection on the slice's 13 Python files, only main's B007 in
`gr00t.py`. Tests, separate calls at f409e16 and again at 63fe85b: backend 469 passed, 7 skipped; contract 92 passed; sim 158 passed, 15
skipped. Security: no new subprocess shapes (argv lists; the grouping file is written into the run's own directory).
Diff: 13 files, +1656/-151, all in the card's scope. Target: `--take-chips` VERIFIED on this box (`680.3-take-chips.md`:
three takes stopped through tt with no guard refusal, restores after failed runs, `train --restore` after a foreign
holder blocked the restore; everything back at 21:40Z); 2- and 4-chip training does not open here (tt-metal 0.81.1,
`qb2-results.md`); a kill or Ctrl-C during a --take-chips run NOT RUN on the box (tests only).
