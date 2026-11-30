# API acceptance run 20261130T231035Z-api

Base http://127.0.0.1:18714 · git d4ee681 · strict False · preset realistic · 7 failed, 64 passed, 2 skipped

| Done | Test | Outcome | Seconds | Reason |
|---|---|---|---|---|
|  | `test_health_has_identity` | passed | 0.0 |  |
|  | `test_box_pipeline_has_setup_and_one_serve_step_per_group` | passed | 0.04 |  |
|  | `test_skill_pipeline_steps_in_order` | passed | 0.01 |  |
|  | `test_jobs_list_filters_and_is_newest_first` | passed | 0.01 |  |
|  | `test_unknown_job_is_a_contract_404` | passed | 0.0 |  |
|  | `test_box_reports_devices_host_and_who_serves` | passed | 0.08 |  |
|  | `test_every_forwarded_verb_exists[status]` | passed | 0.2 |  |
|  | `test_every_forwarded_verb_exists[run]` | passed | 0.31 |  |
|  | `test_every_forwarded_verb_exists[skill]` | passed | 0.35 |  |
|  | `test_every_forwarded_verb_exists[task]` | passed | 0.3 |  |
|  | `test_every_forwarded_verb_exists[dataset]` | passed | 0.3 |  |
|  | `test_every_forwarded_verb_exists[train]` | passed | 0.31 |  |
|  | `test_every_forwarded_verb_exists[eval]` | passed | 0.31 |  |
|  | `test_every_forwarded_verb_exists[export]` | passed | 0.45 |  |
|  | `test_every_forwarded_verb_exists[deploy]` | passed | 0.45 |  |
|  | `test_every_forwarded_verb_exists[sim]` | passed | 0.41 |  |
|  | `test_every_forwarded_verb_exists[jobs]` | passed | 0.3 |  |
|  | `test_every_forwarded_verb_exists[logs]` | passed | 0.32 |  |
|  | `test_every_forwarded_verb_exists[cancel]` | passed | 0.3 |  |
|  | `test_every_forwarded_verb_exists[lesson]` | passed | 0.31 |  |
|  | `test_every_forwarded_verb_exists[audit]` | passed | 0.37 |  |
|  | `test_every_forwarded_verb_exists[open]` | passed | 0.44 |  |
|  | `test_every_forwarded_verb_exists[setup]` | passed | 0.43 |  |
|  | `test_usage_error_exits_2` | passed | 0.45 |  |
|  | `test_app_down_says_how_to_start_it` | passed | 0.32 |  |
|  | `test_json_output_is_only_json` | passed | 0.83 |  |
|  | `test_every_failed_job_carries_a_failure_card` | failed | 0.02 | AssertionError: job_bba5bc55: the log holds the error line assert False  +  where False = any(<generator object test_every_failed_job_carries_a_failure_card.<lo |
| 1 | `test_dry_run_plans_four_groups_on_four_chips` | passed | 0.67 |  |
| 1 | `test_second_launch_says_already_running` | skipped | 0.55 | Skipped: the stack is not fully up (QA never starts models; the owner brings it up) |
| 1 | `test_cold_launch_then_stop_only_what_it_started` | skipped | 0.0 | Skipped: starts or stops models: only the chip owner runs this (QA_HARDWARE_OWNER=1) |
| 1 | `test_hardware_plan_on_record[done1]` | passed | 0.0 |  |
| 1 | `test_hardware_plan_on_record[done2]` | passed | 0.0 |  |
| 2 | `test_tacit_status_every_group_ready` | failed | 0.38 | AssertionError: gr00t on chip 3 is absent (blocked_by None) assert 'absent' == 'ready'      - ready   + absent |
| 2 | `test_tt_tacit_status_text_names_each_chip` | failed | 0.39 | AssertionError: chip 3 row says ready:                                    tt tacit                                     ┌────────────┬─────────────────────────── |
| 2 | `test_tt_model_ps_has_no_endless_starting` | failed | 15.38 | AssertionError: four groups in tt model ps: [{'name': 'tacit/cohost-vision', 'backend': 'model-manager', 'container': 'tt-model-cohost-vision-p150', 'container_ |
| 2 | `test_every_member_answers_its_health_url` | failed | 0.15 | AssertionError: members not answering: {'gr00t': {'status': None, 'error': '[Errno 111] Connection refused'}} assert not {'gr00t': {'status': None, 'error': '[E |
| 2 | `test_app_box_agrees` | failed | 0.05 | AssertionError: /api/box 8/9 healthy; down: ['GR00T N1.7 (chip 3, port 21030)'] assert (8, 9) == (9, 9)      At index 0 diff: 8 != 9      Full diff: (-: missing |
| 3 | `test_cli_ingest_makes_a_ready_skill` | passed | 0.0 |  |
| 3 | `test_ingest_records_expert_and_consent` | passed | 0.0 |  |
| 3 | `test_skill_list_and_show_agree` | passed | 0.51 |  |
| 3 | `test_ingest_prints_the_next_step` | passed | 0.0 |  |
| 3 | `test_narration_is_speech_that_says_the_text` | passed | 2.81 |  |
| 3 | `test_s2pro_speech_round_trips_through_whisper[short]` | passed | 7.02 |  |
| 3 | `test_s2pro_speech_round_trips_through_whisper[medium]` | passed | 11.99 |  |
| 3 | `test_s2pro_speech_round_trips_through_whisper[long]` | passed | 14.47 |  |
| 4 | `test_task_check_from_cli_matches_the_step_command` | passed | 6.14 |  |
| 4 | `test_ui_path_and_cli_path_record_the_same_command` | passed | 6.03 |  |
| 4 | `test_dataset_build` | passed | 54.31 |  |
| 4 | `test_train` | passed | 358.4 |  |
| 4 | `test_eval_policy_with_intervals_paired_against_scripted` | passed | 11.01 |  |
| 4 | `test_eval_held_out_split` | passed | 13.57 |  |
| 4 | `test_gr00t_baseline_is_reported_honestly` | passed | 0.28 |  |
| 4 | `test_export_refuses_without_consent` | passed | 3.31 |  |
| 4 | `test_consent_withdrawn_while_queued_stops_the_export` | passed | 2.02 |  |
| 4 | `test_export_lerobot_v3_validated` | passed | 248.97 |  |
| 4 | `test_export_mcap_reads_back` | passed | 201.42 |  |
| 4 | `test_deploy_parity_then_soak` | passed | 304.17 |  |
| 4 | `test_redeploying_the_same_run_restarts_cleanly` | failed | 2.08 | AssertionError: tt tacit deploy tr_9364d3de --json: exit 1 stdout: {   "ok": false,   "error": {     "cause": "port 21031 is in use by something Tacit did not s |
| 5 | `test_live_log_reaches_websocket_and_cli` | passed | 6.03 |  |
| 5 | `test_cancel_from_cli_keeps_the_log` | passed | 3.85 |  |
| 5 | `test_process_job_streams_cancels_and_keeps_its_log` | passed | 2.14 |  |
| 5 | `test_every_shown_command_can_be_run` | passed | 1.05 |  |
|  | `test_wilson_matches_published_values[11-50-0.128-0.352]` | passed | 0.0 |  |
|  | `test_wilson_matches_published_values[20-20-0.839-1.0]` | passed | 0.0 |  |
|  | `test_wilson_matches_published_values[90-100-0.826-0.945]` | passed | 0.0 |  |
|  | `test_wilson_matches_published_values[0-100-0.0-0.037]` | passed | 0.0 |  |
|  | `test_check_rate_accepts_fractions_and_percentages` | passed | 0.0 |  |
|  | `test_check_rate_rejects_a_normal_interval_and_wrong_n` | passed | 0.0 |  |
|  | `test_route_missing_tells_a_missing_route_from_a_missing_resource` | passed | 0.0 |  |
|  | `test_find_id_digs_through_results` | passed | 0.0 |  |
|  | `test_error_card_rejects_raw_exceptions` | passed | 0.0 |  |
|  | `test_wav_reader_measures_length_and_level[1-16]` | passed | 0.0 |  |
|  | `test_wav_reader_measures_length_and_level[3-32]` | passed | 0.0 |  |
