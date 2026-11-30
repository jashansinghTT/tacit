# Handoff: app, the card (slices 1-9)

Everything is on main (v2/app = main 2f4a58c; nothing unmerged). Release v2.0.0b1 = 96e61246f88c8ebe9dd3d4c5bb2d2843f3c96504
on c9f4985 (local tag, never pushed). The next release waits for the lead's go (after robot's export-order fix; deadline
22:15Z) and will carry everything after c9f4985:
- e146d34 the checks backstop (a check goal with no checks gets one more call; at most 6).
- 468e00c + c734d1c DECISIONS 35: an insert's `to` is the container, `object` another track in that hand (not a second
  track of the container) else null; real jars step 1 is now "Insert item into jar" (content-real.md).
- 08114d0 the consent failure card ("Nothing was exported.", consent command + PATCH); 409 consent_required carries
  next_step; the CLI shows next_step for every error code.
- 1fab1e4 the export step names only what works here: LeRobot, ROS 2 MCAP or ONNX (DECISIONS 37).
- b151ea2 a title given at creation (New skill's Start) is kept as typed and locked, as the CLI's --title (qa H9).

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

Gate (main 548828f + 1fab1e4, robot extra installed): backend 204 passed; contract + sim 220 passed, 4 skipped; the
wheel installs with `uv tool install` from git at the release sha and serves the UI.

Known weak spots (accepted for now): checks may go beyond the clip ("lid fits snugly"); a title can keep a name the
writer renamed elsewhere (jars step 3 "Place jar on bottle"); a why may say more than the clip shows; an insert whose
held item is in view usually becomes a "handle" of that item (contact goes to the nearer object; perception tuning).
ui's mock web/src/lib/mock/pipeline2.ts still has the old export text (ui's file).
- Pushing the v2.0.0b1 tag is the user's.
