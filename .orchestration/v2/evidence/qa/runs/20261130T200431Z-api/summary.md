# API acceptance run 20261130T200431Z-api

Base http://127.0.0.1:18714 · git ee0e935 · strict False · preset quick · 1 failed, 10 passed, 4 skipped

| Done | Test | Outcome | Seconds | Reason |
|---|---|---|---|---|
| 4 | `test_task_check_from_cli_matches_the_step_command` | passed | 21.74 |  |
| 4 | `test_ui_path_and_cli_path_record_the_same_command` | passed | 20.1 |  |
| 4 | `test_dataset_build` | passed | 74.93 |  |
| 4 | `test_train` | passed | 214.32 |  |
| 4 | `test_eval_policy_with_intervals_paired_against_scripted` | passed | 12.14 |  |
| 4 | `test_eval_held_out_split` | skipped | 0.56 | Skipped: not landed: the test-ood split (robot M2): this task has no held-out (test_ood) variation yet; evaluate test_id |
| 4 | `test_gr00t_baseline_is_reported_honestly` | passed | 0.51 |  |
| 4 | `test_export_refuses_without_consent` | skipped | 0.03 | Skipped: not landed: the consent gate on exports (DECISIONS 30): a scripted dataset exported without consent; waiting on robot's merge of the gate |
| 4 | `test_consent_withdrawn_while_queued_stops_the_export` | skipped | 0.0 | Skipped: not landed: the job-start consent re-check (DECISIONS 30), waiting on robot's merge of the gate |
| 4 | `test_export_lerobot_v3_validated` | passed | 44.89 |  |
| 4 | `test_export_mcap_reads_back` | skipped | 0.55 | Skipped: not landed: `export ds_0262142c --format mcap`: → Next: export lerobot (v3.0), lerobot-v21 or npz |
| 4 | `test_deploy_parity_then_soak` | failed | 3.63 | AssertionError: tt tacit deploy tr_cd4310c5 --soak 1m --json: exit 1 stdout:  stderr: ▸ Start the policy server and check it (ONNX Runtime@cpu): tr_cd4310c5 on  |
| 5 | `test_live_log_reaches_websocket_and_cli` | passed | 11.05 |  |
| 5 | `test_cancel_from_cli_keeps_the_log` | passed | 4.14 |  |
| 4 | `test_run_drives_every_stage_with_one_command` | passed | 152.81 |  |
