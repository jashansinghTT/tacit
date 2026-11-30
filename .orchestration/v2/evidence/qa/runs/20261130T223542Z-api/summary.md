# API acceptance run 20261130T223542Z-api

Base http://127.0.0.1:18714 · git e7f8eb0 · strict False · preset realistic · 8 failed, 63 passed, 2 skipped

| Done | Test | Outcome | Seconds | Reason |
|---|---|---|---|---|
|  | `test_health_has_identity` | passed | 0.0 |  |
|  | `test_box_pipeline_has_setup_and_one_serve_step_per_group` | passed | 0.08 |  |
|  | `test_skill_pipeline_steps_in_order` | passed | 0.02 |  |
|  | `test_jobs_list_filters_and_is_newest_first` | passed | 0.13 |  |
|  | `test_unknown_job_is_a_contract_404` | passed | 0.01 |  |
|  | `test_box_reports_devices_host_and_who_serves` | passed | 0.24 |  |
|  | `test_every_forwarded_verb_exists[status]` | passed | 0.68 |  |
|  | `test_every_forwarded_verb_exists[run]` | passed | 1.2 |  |
|  | `test_every_forwarded_verb_exists[skill]` | passed | 0.74 |  |
|  | `test_every_forwarded_verb_exists[task]` | passed | 0.69 |  |
|  | `test_every_forwarded_verb_exists[dataset]` | passed | 0.81 |  |
|  | `test_every_forwarded_verb_exists[train]` | passed | 0.76 |  |
|  | `test_every_forwarded_verb_exists[eval]` | passed | 0.71 |  |
|  | `test_every_forwarded_verb_exists[export]` | passed | 0.82 |  |
|  | `test_every_forwarded_verb_exists[deploy]` | passed | 0.83 |  |
|  | `test_every_forwarded_verb_exists[sim]` | passed | 0.86 |  |
|  | `test_every_forwarded_verb_exists[jobs]` | passed | 0.83 |  |
|  | `test_every_forwarded_verb_exists[logs]` | passed | 0.75 |  |
|  | `test_every_forwarded_verb_exists[cancel]` | passed | 0.98 |  |
|  | `test_every_forwarded_verb_exists[lesson]` | passed | 0.74 |  |
|  | `test_every_forwarded_verb_exists[audit]` | passed | 0.77 |  |
|  | `test_every_forwarded_verb_exists[open]` | passed | 0.87 |  |
|  | `test_every_forwarded_verb_exists[setup]` | passed | 0.83 |  |
|  | `test_usage_error_exits_2` | passed | 0.78 |  |
|  | `test_app_down_says_how_to_start_it` | passed | 0.88 |  |
|  | `test_json_output_is_only_json` | passed | 2.13 |  |
|  | `test_every_failed_job_carries_a_failure_card` | failed | 0.06 | AssertionError: job_bba5bc55: the log holds the error line assert False  +  where False = any(<generator object test_every_failed_job_carries_a_failure_card.<lo |
| 1 | `test_dry_run_plans_four_groups_on_four_chips` | passed | 1.87 |  |
| 1 | `test_second_launch_says_already_running` | skipped | 1.15 | Skipped: the stack is not fully up (QA never starts models; the owner brings it up) |
| 1 | `test_cold_launch_then_stop_only_what_it_started` | skipped | 0.0 | Skipped: starts or stops models: only the chip owner runs this (QA_HARDWARE_OWNER=1) |
| 1 | `test_hardware_plan_on_record[done1]` | passed | 0.0 |  |
| 1 | `test_hardware_plan_on_record[done2]` | passed | 0.0 |  |
| 2 | `test_tacit_status_every_group_ready` | failed | 1.26 | AssertionError: gr00t on chip 3 is absent (blocked_by None) assert 'absent' == 'ready'      - ready   + absent |
| 2 | `test_tt_tacit_status_text_names_each_chip` | failed | 1.56 | AssertionError: chip 3 row says ready:                                    tt tacit                                     ┌────────────┬─────────────────────────── |
| 2 | `test_tt_model_ps_has_no_endless_starting` | failed | 16.22 | AssertionError: four groups in tt model ps: [{'name': 'tacit/cohost-vision', 'backend': 'model-manager', 'container': 'tt-model-cohost-vision-p150', 'container_ |
| 2 | `test_every_member_answers_its_health_url` | failed | 0.47 | AssertionError: members not answering: {'gr00t': {'status': None, 'error': '[Errno 111] Connection refused'}} assert not {'gr00t': {'status': None, 'error': '[E |
| 2 | `test_app_box_agrees` | failed | 0.14 | AssertionError: /api/box 8/9 healthy; down: ['GR00T N1.7 (chip 3, port 21030)'] assert (8, 9) == (9, 9)      At index 0 diff: 8 != 9      Full diff: (-: missing |
| 3 | `test_cli_ingest_makes_a_ready_skill` | passed | 0.0 |  |
| 3 | `test_ingest_records_expert_and_consent` | passed | 0.0 |  |
| 3 | `test_skill_list_and_show_agree` | passed | 1.31 |  |
| 3 | `test_ingest_prints_the_next_step` | passed | 0.0 |  |
| 3 | `test_narration_is_speech_that_says_the_text` | passed | 4.16 |  |
| 3 | `test_s2pro_speech_round_trips_through_whisper[short]` | passed | 24.79 |  |
| 3 | `test_s2pro_speech_round_trips_through_whisper[medium]` | passed | 39.22 |  |
| 3 | `test_s2pro_speech_round_trips_through_whisper[long]` | passed | 30.23 |  |
| 4 | `test_task_check_from_cli_matches_the_step_command` | passed | 9.24 |  |
| 4 | `test_ui_path_and_cli_path_record_the_same_command` | passed | 9.04 |  |
| 4 | `test_dataset_build` | passed | 89.91 |  |
| 4 | `test_train` | passed | 637.19 |  |
| 4 | `test_eval_policy_with_intervals_paired_against_scripted` | passed | 39.5 |  |
| 4 | `test_eval_held_out_split` | passed | 47.05 |  |
| 4 | `test_gr00t_baseline_is_reported_honestly` | passed | 0.96 |  |
| 4 | `test_export_refuses_without_consent` | passed | 8.5 |  |
| 4 | `test_consent_withdrawn_while_queued_stops_the_export` | passed | 3.15 |  |
| 4 | `test_export_lerobot_v3_validated` | passed | 317.71 |  |
| 4 | `test_export_mcap_reads_back` | passed | 278.35 |  |
| 4 | `test_deploy_parity_then_soak` | failed | 22.19 | AssertionError: `deploy tr_0b62a218 --soak 5m` dumps a traceback instead of a failure card:   lib/python3.12/site-packages/tacit/cli/robot.py", line 41, in _sta |
| 4 | `test_redeploying_the_same_run_restarts_cleanly` | failed | 5.05 | AssertionError: tt tacit deploy tr_0b62a218 --json: exit 1 stdout: {   "ok": false,   "error": {     "cause": "port 21031 is in use by something Tacit did not s |
| 5 | `test_live_log_reaches_websocket_and_cli` | passed | 8.04 |  |
| 5 | `test_cancel_from_cli_keeps_the_log` | passed | 3.91 |  |
| 5 | `test_process_job_streams_cancels_and_keeps_its_log` | passed | 2.7 |  |
| 5 | `test_every_shown_command_can_be_run` | passed | 1.29 |  |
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
