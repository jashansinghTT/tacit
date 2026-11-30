# API acceptance run 20261130T183552Z-api

Base http://127.0.0.1:18714 · git 1f9cbe3 · strict False · preset quick · 8 failed, 37 passed, 4 skipped

| Done | Test | Outcome | Seconds | Reason |
|---|---|---|---|---|
| 3 | `test_cli_ingest_makes_a_ready_skill` | passed | 0.0 |  |
| 3 | `test_ingest_records_expert_and_consent` | skipped | 0.0 | Skipped: not landed: `skill ingest --expert` (CONTRACT 4 grammar) |
| 3 | `test_skill_list_and_show_agree` | failed | 0.8 | AssertionError: the new skill is listed: [] assert 'sk_f4270fb8' in []  +  where 'sk_f4270fb8' = <conftest.Ingested object at 0x7159e18f1790>.skill_id |
| 3 | `test_ingest_prints_the_next_step` | passed | 0.0 |  |
| 3 | `test_narration_is_speech_that_says_the_text` | passed | 19.27 |  |
| 3 | `test_s2pro_speech_round_trips_through_whisper[short]` | passed | 6.84 |  |
| 3 | `test_s2pro_speech_round_trips_through_whisper[medium]` | passed | 44.95 |  |
| 3 | `test_s2pro_speech_round_trips_through_whisper[long]` | failed | 64.76 | AssertionError: tts: 503 {"error":{"code":"model_unavailable","message":"S2 Pro (chip 1) is unavailable: ","detail":{"model":"S2 Pro","chip":1}}} assert 503 ==  |
| 4 | `test_task_check_from_cli_matches_the_step_command` | failed | 9.98 | KeyError: 'test_ood' |
| 4 | `test_ui_path_and_cli_path_record_the_same_command` | passed | 8.12 |  |
| 4 | `test_dataset_build` | passed | 19.46 |  |
| 4 | `test_train` | passed | 153.31 |  |
| 4 | `test_eval_policy_with_intervals_paired_against_scripted` | failed | 0.43 | AssertionError: tt tacit eval tr_fecc4a45 --skill sk_f4270fb8 --split test-id,test-ood --episodes 20 --baseline scripted --json: exit 1 stdout:  stderr: this ta |
| 4 | `test_gr00t_baseline_is_reported_honestly` | passed | 0.46 |  |
| 4 | `test_export_refuses_without_consent` | skipped | 0.0 | Skipped: not landed: skill consent {motion_data, video, by, at} (CONTRACT 2b) |
| 4 | `test_export_lerobot_v3_validated` | failed | 9.97 | AssertionError: data/chunk-000/file-000.parquet assert (471208 == 10668480)  +  where 471208 = len(b'PAR1\x15\x04\x15\xf0\x17\x15\x92\x0cL\x15\xfe\x02\x15\x00\x |
| 4 | `test_export_mcap_reads_back` | failed | 0.35 | AssertionError: tt tacit export ds_ba7a9e22 --format mcap --json: exit 7 stdout:  stderr: Unsupported: --format mcap is not available yet (M2 (ROS 2 MCAP)) → Ne |
| 4 | `test_deploy_parity_then_soak` | failed | 1.91 | AssertionError: tt tacit deploy tr_fecc4a45 --json: exit 1 stdout:  stderr: bot/logs/dp_5492c9d3.log Traceback (most recent call last):   File "/home/jashan/tac |
| 5 | `test_live_log_reaches_websocket_and_cli` | failed | 5.06 | AssertionError: `logs --follow` printed line 1 ('▸ Scripted expert per split (MuJoCo@cpu): scripted expert, 20 episodes per split') in order assert -1 >= 0 |
| 5 | `test_cancel_from_cli_keeps_the_log` | passed | 4.53 |  |
| 5 | `test_process_job_streams_cancels_and_keeps_its_log` | passed | 3.2 |  |
| 5 | `test_every_shown_command_can_be_run` | passed | 2.57 |  |
|  | `test_health_has_identity` | passed | 0.0 |  |
|  | `test_box_pipeline_has_setup_and_one_serve_step_per_group` | passed | 0.0 |  |
|  | `test_skill_pipeline_steps_in_order` | passed | 0.01 |  |
|  | `test_jobs_list_filters_and_is_newest_first` | passed | 0.03 |  |
|  | `test_unknown_job_is_a_contract_404` | passed | 0.01 |  |
|  | `test_box_reports_devices_host_and_who_serves` | skipped | 0.12 | Skipped: not landed: /api/box devices and host_load telemetry (CONTRACT 2b, DECISIONS 16) |
|  | `test_every_forwarded_verb_exists[status]` | passed | 0.44 |  |
|  | `test_every_forwarded_verb_exists[run]` | skipped | 0.59 | Skipped: not landed: `tt tacit run` (No such command 'run'.) |
|  | `test_every_forwarded_verb_exists[skill]` | passed | 0.67 |  |
|  | `test_every_forwarded_verb_exists[task]` | passed | 0.53 |  |
|  | `test_every_forwarded_verb_exists[dataset]` | passed | 0.54 |  |
|  | `test_every_forwarded_verb_exists[train]` | passed | 0.55 |  |
|  | `test_every_forwarded_verb_exists[eval]` | passed | 0.51 |  |
|  | `test_every_forwarded_verb_exists[export]` | passed | 0.46 |  |
|  | `test_every_forwarded_verb_exists[deploy]` | passed | 0.53 |  |
|  | `test_every_forwarded_verb_exists[sim]` | passed | 0.41 |  |
|  | `test_every_forwarded_verb_exists[jobs]` | passed | 0.33 |  |
|  | `test_every_forwarded_verb_exists[logs]` | passed | 0.37 |  |
|  | `test_every_forwarded_verb_exists[cancel]` | passed | 0.39 |  |
|  | `test_every_forwarded_verb_exists[lesson]` | passed | 0.33 |  |
|  | `test_every_forwarded_verb_exists[audit]` | passed | 0.37 |  |
|  | `test_every_forwarded_verb_exists[open]` | passed | 0.35 |  |
|  | `test_every_forwarded_verb_exists[setup]` | passed | 0.33 |  |
|  | `test_usage_error_exits_2` | passed | 0.32 |  |
|  | `test_app_down_says_how_to_start_it` | passed | 0.36 |  |
|  | `test_json_output_is_only_json` | passed | 0.77 |  |
|  | `test_every_failed_job_carries_a_failure_card` | passed | 0.01 |  |
