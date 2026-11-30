# API acceptance run 20261130T191418Z-api

Base http://127.0.0.1:18714 · git 647fa34 · strict False · preset quick · 3 passed, 2 skipped

| Done | Test | Outcome | Seconds | Reason |
|---|---|---|---|---|
| 4 | `test_task_check_from_cli_matches_the_step_command` | passed | 11.09 |  |
| 4 | `test_dataset_build` | passed | 40.75 |  |
| 4 | `test_train` | passed | 78.36 |  |
| 4 | `test_export_refuses_without_consent` | skipped | 0.02 | Skipped: not landed: the consent gate on exports (DECISIONS 30): a scripted dataset exported without consent; robot built it in 144c439, waiting on robot's next |
| 4 | `test_consent_withdrawn_while_queued_stops_the_export` | skipped | 0.0 | Skipped: not landed: the job-start consent re-check (DECISIONS 30), waiting on robot's next merge (144c439) |
