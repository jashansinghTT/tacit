# API acceptance run 20261130T202353Z-api

Base http://127.0.0.1:18714 · git 07914b8 · strict False · preset quick · 7 failed, 56 passed, 11 skipped

| Done | Test | Outcome | Seconds | Reason |
|---|---|---|---|---|
|  | `test_health_has_identity` | passed | 0.0 |  |
|  | `test_box_pipeline_has_setup_and_one_serve_step_per_group` | passed | 0.07 |  |
|  | `test_skill_pipeline_steps_in_order` | failed | 0.01 | AssertionError: {'key': 'train', 'title': 'Train a policy', 'description': 'Train a policy on the dataset on the CPU, several seeds, validated on held-out episo |
|  | `test_jobs_list_filters_and_is_newest_first` | passed | 0.16 |  |
|  | `test_unknown_job_is_a_contract_404` | passed | 0.0 |  |
|  | `test_box_reports_devices_host_and_who_serves` | passed | 0.1 |  |
|  | `test_every_forwarded_verb_exists[status]` | passed | 0.22 |  |
|  | `test_every_forwarded_verb_exists[run]` | passed | 0.36 |  |
|  | `test_every_forwarded_verb_exists[skill]` | passed | 0.34 |  |
|  | `test_every_forwarded_verb_exists[task]` | passed | 0.36 |  |
|  | `test_every_forwarded_verb_exists[dataset]` | passed | 0.38 |  |
|  | `test_every_forwarded_verb_exists[train]` | passed | 0.41 |  |
|  | `test_every_forwarded_verb_exists[eval]` | passed | 0.35 |  |
|  | `test_every_forwarded_verb_exists[export]` | passed | 0.34 |  |
|  | `test_every_forwarded_verb_exists[deploy]` | passed | 0.34 |  |
|  | `test_every_forwarded_verb_exists[sim]` | passed | 0.31 |  |
|  | `test_every_forwarded_verb_exists[jobs]` | passed | 0.3 |  |
|  | `test_every_forwarded_verb_exists[logs]` | passed | 0.33 |  |
|  | `test_every_forwarded_verb_exists[cancel]` | passed | 0.3 |  |
|  | `test_every_forwarded_verb_exists[lesson]` | passed | 0.3 |  |
|  | `test_every_forwarded_verb_exists[audit]` | passed | 0.3 |  |
|  | `test_every_forwarded_verb_exists[open]` | passed | 0.33 |  |
|  | `test_every_forwarded_verb_exists[setup]` | passed | 0.36 |  |
|  | `test_usage_error_exits_2` | passed | 0.33 |  |
|  | `test_app_down_says_how_to_start_it` | passed | 0.32 |  |
|  | `test_json_output_is_only_json` | passed | 1.24 |  |
|  | `test_every_failed_job_carries_a_failure_card` | failed | 0.02 | AssertionError: job_3fce0016: the log holds the error line assert False  +  where False = any(<generator object test_every_failed_job_carries_a_failure_card.<lo |
| 1 | `test_dry_run_plans_four_groups_on_four_chips` | failed | 0.92 | AttributeError: 'str' object has no attribute 'get' |
| 1 | `test_second_launch_says_already_running` | skipped | 0.52 | Skipped: the stack is not fully up (QA never starts models; the owner brings it up) |
| 1 | `test_cold_launch_then_stop_only_what_it_started` | skipped | 0.0 | Skipped: starts or stops models: only the chip owner runs this (QA_HARDWARE_OWNER=1) |
| 2 | `test_tacit_status_every_group_ready` | skipped | 0.48 | Skipped: not landed: status --json with groups (CONTRACT 5 / ttcli.md 4) |
| 2 | `test_tt_tacit_status_text_names_each_chip` | failed | 0.54 | AssertionError: chip 3 row says ready:                                  tt tacit                                   ┌────────────┬─────────────────────────────── |
| 2 | `test_tt_model_ps_has_no_endless_starting` | failed | 15.63 | AssertionError: every group healthy in tt model ps:   changh95/GR00T-N1.7-3B-p150 reads 'starting' and port 21030 does not answer (ReadError): the model is not  |
| 2 | `test_every_member_answers_its_health_url` | skipped | 0.31 | Skipped: not landed: `tt tacit recipes` (Error: No such command 'recipes'.) |
| 2 | `test_app_box_agrees` | failed | 0.12 | AssertionError: /api/box 8/9 healthy; down: ['GR00T N1.7 (chip 3, port 21030)'] assert (8, 9) == (9, 9)      At index 0 diff: 8 != 9      Full diff: (-: missing |
| 3 | `test_cli_ingest_makes_a_ready_skill` | passed | 0.0 |  |
| 3 | `test_ingest_records_expert_and_consent` | passed | 0.0 |  |
| 3 | `test_skill_list_and_show_agree` | passed | 0.7 |  |
| 3 | `test_ingest_prints_the_next_step` | passed | 0.0 |  |
| 3 | `test_narration_is_speech_that_says_the_text` | passed | 9.39 |  |
| 3 | `test_s2pro_speech_round_trips_through_whisper[short]` | passed | 9.0 |  |
| 3 | `test_s2pro_speech_round_trips_through_whisper[medium]` | passed | 15.14 |  |
| 3 | `test_s2pro_speech_round_trips_through_whisper[long]` | passed | 47.41 |  |
| 4 | `test_task_check_from_cli_matches_the_step_command` | passed | 11.03 |  |
| 4 | `test_ui_path_and_cli_path_record_the_same_command` | passed | 10.11 |  |
| 4 | `test_dataset_build` | passed | 29.65 |  |
| 4 | `test_train` | passed | 95.01 |  |
| 4 | `test_eval_policy_with_intervals_paired_against_scripted` | passed | 4.95 |  |
| 4 | `test_eval_held_out_split` | skipped | 0.3 | Skipped: not landed: the test-ood split (robot M2): this task has no held-out (test_ood) variation yet; evaluate test_id |
| 4 | `test_gr00t_baseline_is_reported_honestly` | passed | 0.36 |  |
| 4 | `test_export_refuses_without_consent` | skipped | 0.02 | Skipped: not landed: the consent gate on exports (DECISIONS 30): a scripted dataset exported without consent; waiting on robot's merge of the gate |
| 4 | `test_consent_withdrawn_while_queued_stops_the_export` | skipped | 0.0 | Skipped: not landed: the job-start consent re-check (DECISIONS 30), waiting on robot's merge of the gate |
| 4 | `test_export_lerobot_v3_validated` | passed | 24.7 |  |
| 4 | `test_export_mcap_reads_back` | skipped | 0.28 | Skipped: not landed: `export ds_b79e6931 --format mcap`: → Next: export lerobot (v3.0), lerobot-v21 or npz |
| 4 | `test_deploy_parity_then_soak` | failed | 2.62 | AssertionError: tt tacit deploy tr_384d54fa --soak 1m --json: exit 1 stdout:  stderr: ▸ Start the policy server and check it (ONNX Runtime@cpu): tr_384d54fa on  |
| 5 | `test_live_log_reaches_websocket_and_cli` | passed | 5.02 |  |
| 5 | `test_cancel_from_cli_keeps_the_log` | passed | 3.86 |  |
| 4 | `test_run_drives_every_stage_with_one_command` | passed | 84.65 |  |
| 5 | `test_faulted_job_fails_with_a_classified_card` | skipped | 0.0 | Skipped: not landed: a fault instance to test failure cards on (QA_FAULT_URL, an app started with TACIT_FAULT) |
| 5 | `test_cli_prints_the_card_not_a_traceback` | skipped | 0.0 | Skipped: not landed: a fault instance to test failure cards on (QA_FAULT_URL, an app started with TACIT_FAULT) |
| 5 | `test_logs_command_shows_the_error` | skipped | 0.0 | Skipped: not landed: a fault instance to test failure cards on (QA_FAULT_URL, an app started with TACIT_FAULT) |
| 5 | `test_process_job_streams_cancels_and_keeps_its_log` | passed | 2.57 |  |
| 5 | `test_every_shown_command_can_be_run` | passed | 2.11 |  |
|  | `test_wilson_matches_published_values[11-50-0.128-0.352]` | passed | 0.0 |  |
|  | `test_wilson_matches_published_values[20-20-0.839-1.0]` | passed | 0.0 |  |
|  | `test_wilson_matches_published_values[90-100-0.826-0.945]` | passed | 0.0 |  |
|  | `test_wilson_matches_published_values[0-100-0.0-0.037]` | passed | 0.0 |  |
|  | `test_check_rate_accepts_fractions_and_percentages` | passed | 0.0 |  |
|  | `test_check_rate_rejects_a_normal_interval_and_wrong_n` | passed | 0.0 |  |
|  | `test_route_missing_tells_a_missing_route_from_a_missing_resource` | passed | 0.0 |  |
|  | `test_find_id_digs_through_results` | passed | 0.0 |  |
|  | `test_error_card_rejects_raw_exceptions` | passed | 0.0 |  |
|  | `test_wav_reader_measures_length_and_level[1-16]` | passed | 0.01 |  |
|  | `test_wav_reader_measures_length_and_level[3-32]` | passed | 0.0 |  |
