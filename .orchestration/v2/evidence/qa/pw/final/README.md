# Final screenshots: release 39835f2

One per page per theme at 1440px (DECISIONS 41), taken by the QA browser suite (`web/e2e/v2/`) on the real
stack served by the release, picked by `tests/e2e/v2/tools/final_shots.py` at 2026-12-01 00:23Z. `light/<page>.png`,
`dark/<page>.png`; the source run's text results (JSON) sit next to its name under `pw/`.

| Page | Light | Dark | Shows | From run |
|---|---|---|---|---|
| `skills` | ✓ | ✓ | Skills: every skill with its expert, pipeline, 3D check and robot result | `final-39835f2-real` |
| `new-skill` | ✓ | ✓ | New skill: a video, the expert's name and their consent, with the command | `final-39835f2-real` |
| `skill-pipeline` | ✓ | ✓ | Skill → Pipeline: the steps with their commands and the robot's results | `final-39835f2-real` |
| `skill-lesson` | ✓ | ✓ | Skill → Lesson: overlays, each step's why, the work instruction, the quiz | `final-39835f2-real` |
| `skill-audit` | ✓ | ✓ | Skill → Audit: the step panel with a worker's run chosen and its command | `final-39835f2-real` |
| `skill-written-without-llm` | ✓ | ✓ | DECISIONS 40: step 01 of a skill written while the LLM refused | `d40-note-real` |
| `failure-card` | ✓ | ✓ | A failed step's card: cause, evidence, consequence, Retry | `final-39835f2-fault-real` |
| `watch` | ✓ | ✓ | Watch: an evaluated episode replayed, with the backend's verdict | `final-39835f2-real` |
| `lessons` | ✓ | ✓ | Lessons: who is learning, and the lesson cards | `final-39835f2-real` |
| `lessons-progress` | ✓ | ✓ | Lessons → Progress | `final-39835f2-real` |
| `lesson-player` | ✓ | ✓ | The trainee's lesson player with Ask the expert | `final-39835f2-real` |
| `runs` | ✓ | ✓ | Runs: every job with its command | `final-39835f2-real` |
| `runs-log` | ✓ | ✓ | A job's log | `final-39835f2-real` |
| `box` | ✓ | ✓ | Box: four chips, the models on each, and the tt serve commands | `final-39835f2-real` |
| `settings-general` | ✓ | ✓ | Settings → General | `final-39835f2-real` |
| `settings-box` | ✓ | ✓ | Settings → Box: endpoints per chip and tt model ps | `final-39835f2-real` |
| `settings-data` | ✓ | ✓ | Settings → Data: where data and exports live, and the consent text | `final-39835f2-real` |
| `settings-about` | ✓ | ✓ | Settings → About: version, chip numbering, licences, credits, notices | `final-39835f2-real` |

Notes on what the shots show (all real data from QA's final pass on `sk_cab1bf39`):
- `skill-pipeline` and `watch`: step 04 reads "Cancelled" because QA's cancel check started a 500,000-step job on the
  same dataset after the real training and cancelled it; the evaluation's results come from `tr_e2b2a544` (3 seeds ×
  20,000 steps). Step 07 reads "Not run" because QA stopped the deployment after the 5-minute soak (619 episodes, 0
  errors) and the redeploy check; the step shows the live deployment, not the last deploy job.
- `watch`: seed 4000001 of the held-out split, the policy's failed episode, replayed; the backend says it matches.
- `skill-written-without-llm`: QA's own instance with the LLM unreachable (DECISIONS 40), before the re-run.
- `failure-card`: QA's fault instance (`TACIT_FAULT=process`), a processing job failed on purpose.
