# API acceptance run 20261130T184715Z-api

Base http://127.0.0.1:18714 · git 6affc8c · strict False · preset quick · 1 failed, 9 passed, 3 skipped

| Done | Test | Outcome | Seconds | Reason |
|---|---|---|---|---|
| 4 | `test_task_check_from_cli_matches_the_step_command` | passed | 12.86 |  |
| 4 | `test_ui_path_and_cli_path_record_the_same_command` | passed | 9.04 |  |
| 4 | `test_dataset_build` | passed | 28.11 |  |
| 4 | `test_train` | passed | 86.35 |  |
| 4 | `test_eval_policy_with_intervals_paired_against_scripted` | passed | 12.29 |  |
| 4 | `test_eval_held_out_split` | skipped | 0.63 | Skipped: not landed: the test-ood split (robot M2): this task has no held-out (test_ood) variation yet; evaluate test_id |
| 4 | `test_gr00t_baseline_is_reported_honestly` | passed | 0.6 |  |
| 4 | `test_export_refuses_without_consent` | skipped | 0.0 | Skipped: not landed: skill consent {motion_data, video, by, at} (CONTRACT 2b) |
| 4 | `test_export_lerobot_v3_validated` | passed | 26.92 |  |
| 4 | `test_export_mcap_reads_back` | skipped | 0.55 | Skipped: not landed: `export ds_eae4f312 --format mcap`: → Next: export lerobot (v3.0), lerobot-v21 or npz |
| 4 | `test_deploy_parity_then_soak` | failed | 2.61 | AssertionError: `deploy tr_46d4551f` dumps a traceback instead of a failure card:   d       return await asyncio.shield(fut)              ^^^^^^^^^^^^^^^^^^^^^^ |
| 5 | `test_live_log_reaches_websocket_and_cli` | passed | 14.21 |  |
| 5 | `test_cancel_from_cli_keeps_the_log` | passed | 4.67 |  |
