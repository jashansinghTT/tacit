# API acceptance run 20261130T214401Z-api

Base http://127.0.0.1:18714 · git 103b308 · strict False · preset realistic · 1 failed, 15 passed

| Done | Test | Outcome | Seconds | Reason |
|---|---|---|---|---|
| 4 | `test_task_check_from_cli_matches_the_step_command` | passed | 6.48 |  |
| 4 | `test_ui_path_and_cli_path_record_the_same_command` | passed | 6.03 |  |
| 4 | `test_dataset_build` | passed | 42.09 |  |
| 4 | `test_train` | passed | 351.05 |  |
| 4 | `test_eval_policy_with_intervals_paired_against_scripted` | passed | 8.51 |  |
| 4 | `test_eval_held_out_split` | passed | 11.21 |  |
| 4 | `test_gr00t_baseline_is_reported_honestly` | passed | 0.3 |  |
| 4 | `test_export_refuses_without_consent` | passed | 3.31 |  |
| 4 | `test_consent_withdrawn_while_queued_stops_the_export` | passed | 1.02 |  |
| 4 | `test_export_lerobot_v3_validated` | passed | 171.53 |  |
| 4 | `test_export_mcap_reads_back` | passed | 218.74 |  |
| 4 | `test_deploy_parity_then_soak` | passed | 1809.63 |  |
| 4 | `test_redeploying_the_same_run_restarts_cleanly` | passed | 4.09 |  |
| 5 | `test_live_log_reaches_websocket_and_cli` | passed | 5.13 |  |
| 5 | `test_cancel_from_cli_keeps_the_log` | passed | 3.36 |  |
| 4 | `test_run_drives_every_stage_with_one_command` | failed | 408.37 | AssertionError: tt tacit run sk_1ed1facd --preset realistic --json: exit -15 stdout:  stderr: 0/20000 loss 0.0261     seed 0 16400/20000 loss 0.0264  seed 1 164 |
