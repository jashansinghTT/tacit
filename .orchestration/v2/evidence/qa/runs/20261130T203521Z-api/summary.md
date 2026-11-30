# API acceptance run 20261130T203521Z-api

Base http://127.0.0.1:18714 · git 1af016e · strict False · preset quick · 1 failed, 11 passed, 4 skipped

| Done | Test | Outcome | Seconds | Reason |
|---|---|---|---|---|
| 4 | `test_task_check_from_cli_matches_the_step_command` | passed | 10.91 |  |
| 4 | `test_ui_path_and_cli_path_record_the_same_command` | passed | 12.09 |  |
| 4 | `test_dataset_build` | passed | 28.81 |  |
| 4 | `test_train` | passed | 74.56 |  |
| 4 | `test_eval_policy_with_intervals_paired_against_scripted` | passed | 4.47 |  |
| 4 | `test_eval_held_out_split` | skipped | 0.27 | Skipped: not landed: the test-ood split (robot M2): this task has no held-out (test_ood) variation yet; evaluate test_id |
| 4 | `test_gr00t_baseline_is_reported_honestly` | passed | 0.29 |  |
| 4 | `test_export_refuses_without_consent` | skipped | 0.02 | Skipped: not landed: the consent gate on exports (DECISIONS 30): a scripted dataset exported without consent; waiting on robot's merge of the gate |
| 4 | `test_consent_withdrawn_while_queued_stops_the_export` | skipped | 0.0 | Skipped: not landed: the job-start consent re-check (DECISIONS 30), waiting on robot's merge of the gate |
| 4 | `test_export_lerobot_v3_validated` | passed | 27.45 |  |
| 4 | `test_export_mcap_reads_back` | skipped | 0.46 | Skipped: not landed: `export ds_ed70dbe5 --format mcap`: → Next: export lerobot (v3.0), lerobot-v21 or npz |
| 4 | `test_deploy_parity_then_soak` | passed | 65.3 |  |
| 4 | `test_redeploying_the_same_run_restarts_cleanly` | failed | 2.87 | AssertionError: tt tacit deploy tr_ce872a18 --json: exit 1 stdout:  stderr: ▸ Start the policy server and check it (ONNX Runtime@cpu): tr_ce872a18 on port 21031 |
| 5 | `test_live_log_reaches_websocket_and_cli` | passed | 7.03 |  |
| 5 | `test_cancel_from_cli_keeps_the_log` | passed | 3.98 |  |
| 4 | `test_run_drives_every_stage_with_one_command` | passed | 199.28 |  |
