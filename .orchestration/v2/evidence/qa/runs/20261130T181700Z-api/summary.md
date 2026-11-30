# API acceptance run 20261130T181700Z-api

Base http://127.0.0.1:18714 · git cf7f12a · strict False · preset quick · 4 failed, 21 passed, 46 skipped

| Done | Test | Outcome | Seconds | Reason |
|---|---|---|---|---|
|  | `test_health_has_identity` | passed | 0.0 |  |
|  | `test_box_pipeline_has_setup_and_one_serve_step_per_group` | passed | 0.1 |  |
|  | `test_skill_pipeline_steps_in_order` | skipped | 0.26 | Skipped: not landed: `tacit skill ingest` (No such command 'skill'.) |
|  | `test_jobs_list_filters_and_is_newest_first` | passed | 0.01 |  |
|  | `test_unknown_job_is_a_contract_404` | passed | 0.0 |  |
|  | `test_box_reports_devices_host_and_who_serves` | skipped | 0.0 | Skipped: not landed: /api/box devices and host_load telemetry (CONTRACT 2b, DECISIONS 16) |
|  | `test_every_forwarded_verb_exists[status]` | passed | 0.14 |  |
|  | `test_every_forwarded_verb_exists[run]` | skipped | 0.15 | Skipped: not landed: `tacit run` (No such command 'run'.) |
|  | `test_every_forwarded_verb_exists[skill]` | skipped | 0.15 | Skipped: not landed: `tacit skill` (No such command 'skill'.) |
|  | `test_every_forwarded_verb_exists[task]` | skipped | 0.12 | Skipped: not landed: `tacit task` (No such command 'task'. Did you mean 'status'?) |
|  | `test_every_forwarded_verb_exists[dataset]` | skipped | 0.13 | Skipped: not landed: `tacit dataset` (No such command 'dataset'.) |
|  | `test_every_forwarded_verb_exists[train]` | skipped | 0.13 | Skipped: not landed: `tacit train` (No such command 'train'.) |
|  | `test_every_forwarded_verb_exists[eval]` | skipped | 0.12 | Skipped: not landed: `tacit eval` (No such command 'eval'.) |
|  | `test_every_forwarded_verb_exists[export]` | skipped | 0.12 | Skipped: not landed: `tacit export` (No such command 'export'.) |
|  | `test_every_forwarded_verb_exists[deploy]` | skipped | 0.13 | Skipped: not landed: `tacit deploy` (No such command 'deploy'.) |
|  | `test_every_forwarded_verb_exists[sim]` | skipped | 0.15 | Skipped: not landed: `tacit sim` (No such command 'sim'.) |
|  | `test_every_forwarded_verb_exists[jobs]` | skipped | 0.14 | Skipped: not landed: `tacit jobs` (No such command 'jobs'.) |
|  | `test_every_forwarded_verb_exists[logs]` | skipped | 0.13 | Skipped: not landed: `tacit logs` (No such command 'logs'.) |
|  | `test_every_forwarded_verb_exists[cancel]` | skipped | 0.12 | Skipped: not landed: `tacit cancel` (No such command 'cancel'.) |
|  | `test_every_forwarded_verb_exists[lesson]` | skipped | 0.13 | Skipped: not landed: `tacit lesson` (No such command 'lesson'.) |
|  | `test_every_forwarded_verb_exists[audit]` | skipped | 0.16 | Skipped: not landed: `tacit audit` (No such command 'audit'.) |
|  | `test_every_forwarded_verb_exists[open]` | skipped | 0.14 | Skipped: not landed: `tacit open` (No such command 'open'.) |
|  | `test_every_forwarded_verb_exists[setup]` | skipped | 0.12 | Skipped: not landed: `tacit setup` (No such command 'setup'.) |
|  | `test_usage_error_exits_2` | skipped | 0.12 | Skipped: not landed: `tacit jobs` (No such command 'jobs'.) |
|  | `test_app_down_says_how_to_start_it` | skipped | 0.13 | Skipped: not landed: `tacit jobs` (No such command 'jobs'.) |
|  | `test_json_output_is_only_json` | skipped | 0.12 | Skipped: not landed: `tacit jobs` (No such command 'jobs'.) |
|  | `test_every_failed_job_carries_a_failure_card` | passed | 0.01 |  |
| 1 | `test_dry_run_plans_four_groups_on_four_chips` | skipped | 0.24 | Skipped: not landed: `tt launch tacit --dry-run --json` (exit 2) |
| 1 | `test_second_launch_says_already_running` | skipped | 0.15 | Skipped: not landed: `tt tacit status --json` (exit 2: Usage: tt [OPTIONS] COMMAND [ARGS]... Try 'tt -h' for help.  Error: No such command 'tacit'. Did you mean |
| 1 | `test_cold_launch_then_stop_only_what_it_started` | skipped | 0.0 | Skipped: starts or stops models: only the chip owner runs this (QA_HARDWARE_OWNER=1) |
| 2 | `test_tacit_status_every_group_ready` | failed | 0.27 | AssertionError: gr00t on chip 3 is booting (blocked_by None) assert 'booting' == 'ready'      - ready   + booting |
| 2 | `test_tt_tacit_status_text_names_each_chip` | skipped | 0.17 | Skipped: not landed: `tt tacit status` |
| 2 | `test_tt_model_ps_has_no_endless_starting` | failed | 15.48 | AssertionError: every group healthy in tt model ps:   changh95/GR00T-N1.7-3B-p150 reads 'starting' and port 21030 does not answer (ReadError): the model is not  |
| 2 | `test_every_member_answers_its_health_url` | failed | 0.25 | AssertionError: members not answering: {'gr00t': {'status': None, 'error': '[Errno 104] Connection reset by peer'}} assert not {'gr00t': {'status': None, 'error |
| 2 | `test_app_box_agrees` | failed | 0.06 | AssertionError: /api/box 8/9 healthy; down: ['GR00T N1.7 (chip 3, port 21030)'] assert (8, 9) == (9, 9)      At index 0 diff: 8 != 9   Use -v to get more diff |
| 3 | `test_cli_ingest_makes_a_ready_skill` | skipped | 0.0 | Skipped: not landed: `tacit skill ingest` (No such command 'skill'.) |
| 3 | `test_ingest_records_expert_and_consent` | skipped | 0.0 | Skipped: not landed: `tacit skill ingest` (No such command 'skill'.) |
| 3 | `test_skill_list_and_show_agree` | skipped | 0.0 | Skipped: not landed: `tacit skill ingest` (No such command 'skill'.) |
| 3 | `test_ingest_prints_the_next_step` | skipped | 0.0 | Skipped: not landed: `tacit skill ingest` (No such command 'skill'.) |
| 3 | `test_narration_is_speech_that_says_the_text` | skipped | 0.0 | Skipped: not landed: `tacit skill ingest` (No such command 'skill'.) |
| 3 | `test_s2pro_speech_round_trips_through_whisper[short]` | passed | 8.55 |  |
| 3 | `test_s2pro_speech_round_trips_through_whisper[medium]` | passed | 16.38 |  |
| 3 | `test_s2pro_speech_round_trips_through_whisper[long]` | passed | 16.62 |  |
| 4 | `test_task_check_from_cli_matches_the_step_command` | skipped | 0.0 | Skipped: not landed: `tacit skill ingest` (No such command 'skill'.) |
| 4 | `test_ui_path_and_cli_path_record_the_same_command` | skipped | 0.0 | Skipped: needs the earlier stage that makes sid |
| 4 | `test_dataset_build` | skipped | 0.0 | Skipped: needs the earlier stage that makes sid |
| 4 | `test_train` | skipped | 0.0 | Skipped: needs the earlier stage that makes ds |
| 4 | `test_eval_policy_with_intervals_paired_against_scripted` | skipped | 0.0 | Skipped: needs the earlier stage that makes tr |
| 4 | `test_gr00t_baseline_is_reported_honestly` | skipped | 0.0 | Skipped: needs the earlier stage that makes sid |
| 4 | `test_export_refuses_without_consent` | skipped | 0.0 | Skipped: needs the earlier stage that makes sid |
| 4 | `test_export_lerobot_v3_validated` | skipped | 0.0 | Skipped: needs the earlier stage that makes ds |
| 4 | `test_export_mcap_reads_back` | skipped | 0.01 | Skipped: needs the earlier stage that makes ds |
| 4 | `test_deploy_parity_then_soak` | skipped | 0.0 | Skipped: needs the earlier stage that makes tr |
| 5 | `test_live_log_reaches_websocket_and_cli` | skipped | 0.0 | Skipped: needs the earlier stage that makes sid |
| 5 | `test_cancel_from_cli_keeps_the_log` | skipped | 0.0 | Skipped: needs the earlier stage that makes ds |
| 5 | `test_faulted_job_fails_with_a_classified_card` | passed | 0.0 |  |
| 5 | `test_cli_prints_the_card_not_a_traceback` | skipped | 0.15 | Skipped: not landed: `tacit skill ingest` (No such command 'skill'.) |
| 5 | `test_logs_command_shows_the_error` | skipped | 0.16 | Skipped: not landed: `tacit logs job_36663176` (No such command 'logs'.) |
| 5 | `test_process_job_streams_cancels_and_keeps_its_log` | skipped | 0.02 | Skipped: this app faults process jobs (TACIT_FAULT): run this check against an app without it |
| 5 | `test_every_shown_command_can_be_run` | skipped | 0.21 | Skipped: not landed: `tacit cancel` (No such command 'cancel'.) |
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
