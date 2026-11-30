# app: qa's content fixes, DECISIONS 29 (one run job), DECISIONS 32 (ingest preview)

Branch v2/app at f93d5bc (5 commits on main b39e93c). Worktree .venv (Python 3.12, `.[robot]`).

## Tests (2026-11-30, ~19:52 UTC)
- `pytest backend/tests` → 187 passed
- `pytest tests/contract sim/tests` → 194 passed, 4 skipped, 3 xfailed (the xfails: train --dagger,
  --dagger-episodes, --dagger-steps, strict, until robot M2's verbs land)
- `ruff check --line-length 140` on the changed modules: clean

## Content (cc89ab0), what the tests pin
- test_units: task_goal (user title, placeholders/file names/"QA " prefix ignored); merge_groups keeps a written step
  that covers several actions as one; merge_repeats turns consecutive same-action steps sharing one why into
  "Insert flower (5×)"; distinct_whys rewrites shared whys once and keeps them only if they come back distinct and
  never touches an expert's why.
- test_writer_content: the writer's object_names and checks are stored (identity names dropped), the checks reach
  the SOP prompt, the robot program uses "candle jar", the goal "Check candle jars" reaches the writer.
- Not yet run on the real models: the cli card holds all four chips (board.json) until the lead's all-clear. Planned
  then: vase and jars samples on a scratch app (:18711), read-only model calls; distinct titles and whys (qa's ≥60%),
  names (flower/vase, jar), checks in the SOP.

## Run job (d65eb9f), test_run_all.py (11 tests)
- An unprocessed sample skill runs skill (the real process route, in process, models mocked) → task → dataset →
  train → eval (fake quick child jobs): stages carry each child's job_id and cli; the train stage's cli appears once
  the dataset exists (`tt tacit train ds_fake1 --preset quick`); one log with the children's lines indented; result
  {jobs, dataset_id, run_id, eval_id}; last lines "Next: tt tacit export … · tt tacit deploy …", "Done".
- A ready skill skips its step; `from: eval` runs only eval against the newest trained run.
- A failed train stops the run: cause "Train a policy failed: train broke on purpose", consequence names Evaluate,
  actions: the step's log, `tt tacit run <sk> --preset quick --from train`, then the run's own retry and log.
- A failed task check stops before the dataset with "The scripted expert cannot do this task".
- Cancelling the run cancels the running child; a second run is 409 busy naming the first.
- 400 bad preset/step, 404 unknown skill, 409 not_ready (from train with no dataset) with next_step.
- run_all on the skill step: `tt tacit run <sk> --preset realistic` for an unprocessed skill; `--from train` when
  skill/task/dataset are done.
- CLI: `tacit run <sk> --from dataset --json` follows the run's log (children's lines on stderr, JSON on stdout);
  a video is uploaded first (`--detach`); a run already going is a card with `tacit logs <job> --follow`; a failed run
  is the run job's card (no traceback).

## Ingest preview (24faa89)
- sample → `tt tacit skill ingest <SAMPLES>/unit.mp4 --title 'Check candle jars' --expert 'Ana Silva' --consent`;
  upload `C:\fakepath\vase.mp4` → `tt tacit skill ingest vase.mp4`; no file → command null, missing [video];
  live → command null + note; unknown sample 404; bad source 400. GRAMMAR gains `skill ingest`, so the contract
  test checks --title, --expert, --consent against the CLI.
