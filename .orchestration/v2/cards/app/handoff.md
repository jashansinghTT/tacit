# Handoff: app, the card (slices 1-9)

Everything is on main (v2/app = main 6bfe983; nothing unmerged). Release v2.0.0b1 = 96e61246f88c8ebe9dd3d4c5bb2d2843f3c96504
on c9f4985 (local tag, never pushed); e146d34 (checks backstop) is on main after it.

| Slice | Where | Evidence (evidence/app/) |
|---|---|---|
| 1 packaging and paths | pyproject, hatch_build, config/TACIT_HOME, tacit serve | slice1-packaging.md, release.md |
| 2 jobs, logs, commands, pipeline | jobs.py, failures.py, commands.py, steps.py; preview; run job (DECISIONS 29); ingest preview (32) | slice2-jobs-pipeline.md, content-run-ingest.md, run-job-cpu.md |
| 3 tt contract | recipes, status, up, down, vision build; tests/contract/*.json | slice3-up-down.md, vision-build.md, optional-groups.md |
| 4 setup and assets | assets.lock.json, tacit setup | slice4-setup.md |
| 5 app verbs | skill, jobs, logs, cancel, run (client of the run job), open, lesson, audit | slice5-verbs.md |
| 6 people, consent, box | expert, consent, export gate, trainee, /api/box devices and served_by | slice6-box-people.md |
| 7 degraded mode | circuit breaker in models/base.py | run-and-degraded.md |
| 8 real box | cli's H6-H17 through tt (up, reuse, keep-models, one-group restart, rollback, down) + status matches reality | slice8-real-box.md, real-stack-check.md |
| 9 docs | API.md v2, README/OVERVIEW quick start | (docs) |

Plus qa's Done-3 content fixes, checked on the real models (content-real.md): titles and whys 100% distinct, objects
named (stem, vase, candle jar), checks with pass criteria for "Check candle jars".

Gate: backend 190 passed; contract 78 passed + 3 xfailed (train --dagger* until robot M2); sim 118 + 4 skipped; the
wheel installs with `uv tool install` from git at the release sha and serves the UI.

Open, for the lead to choose:
- Jars step 1 "Insert Jar into Jar" (segmentation: an insert of a cup into a cup); jars steps are handling steps, not
  checks; vase's instruction does not say what changes per stem.
- Pushing the v2.0.0b1 tag is the user's.
