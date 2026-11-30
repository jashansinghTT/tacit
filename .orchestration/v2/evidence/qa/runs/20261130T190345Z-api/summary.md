# API acceptance run 20261130T190345Z-api

Base http://127.0.0.1:18714 · git d2a4c98 · strict False · preset quick · 2 failed, 10 passed, 2 skipped

| Done | Test | Outcome | Seconds | Reason |
|---|---|---|---|---|
| 4 | `test_task_check_from_cli_matches_the_step_command` | passed | 12.68 |  |
| 4 | `test_ui_path_and_cli_path_record_the_same_command` | passed | 13.06 |  |
| 4 | `test_dataset_build` | passed | 45.52 |  |
| 4 | `test_train` | passed | 109.49 |  |
| 4 | `test_eval_policy_with_intervals_paired_against_scripted` | passed | 11.89 |  |
| 4 | `test_eval_held_out_split` | skipped | 0.7 | Skipped: not landed: the test-ood split (robot M2): this task has no held-out (test_ood) variation yet; evaluate test_id |
| 4 | `test_gr00t_baseline_is_reported_honestly` | passed | 0.68 |  |
| 4 | `test_export_refuses_without_consent` | failed | 0.03 | AssertionError: {"job_id":"job_0a041e49","export_id":"ex_0b6e6dd0"} assert (200 == 409)  +  where 200 = <Response [200 OK]>.status_code |
| 4 | `test_export_lerobot_v3_validated` | passed | 52.0 |  |
| 4 | `test_export_mcap_reads_back` | skipped | 0.61 | Skipped: not landed: `export ds_b616a569 --format mcap`: → Next: export lerobot (v3.0), lerobot-v21 or npz |
| 4 | `test_deploy_parity_then_soak` | failed | 3.25 | AssertionError: `deploy tr_4ffce901` dumps a traceback instead of a failure card:   d       return await asyncio.shield(fut)              ^^^^^^^^^^^^^^^^^^^^^^ |
| 5 | `test_live_log_reaches_websocket_and_cli` | passed | 13.08 |  |
| 5 | `test_cancel_from_cli_keeps_the_log` | passed | 4.16 |  |
| 4 | `test_run_drives_every_stage_with_one_command` | passed | 186.64 |  |
