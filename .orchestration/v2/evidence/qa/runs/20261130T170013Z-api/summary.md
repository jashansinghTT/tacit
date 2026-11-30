# API acceptance run 20261130T170013Z-api

Base http://127.0.0.1:8710 · git 3cb7743 · strict False · preset quick · 9 passed, 48 skipped

| Done | Test | Outcome | Seconds | Reason |
|---|---|---|---|---|
|  | `test_health_has_identity` | skipped | 0.06 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
|  | `test_box_pipeline_has_setup_and_one_serve_step_per_group` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
|  | `test_skill_pipeline_steps_in_order` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
|  | `test_jobs_list_filters_and_is_newest_first` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
|  | `test_unknown_job_is_a_contract_404` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
|  | `test_box_reports_devices_host_and_who_serves` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
|  | `test_every_forwarded_verb_exists[status]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[run]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[skill]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[task]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[dataset]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[train]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[eval]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[export]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[deploy]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[sim]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[jobs]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[logs]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[cancel]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[lesson]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[audit]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[open]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_every_forwarded_verb_exists[setup]` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_usage_error_exits_2` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_app_down_says_how_to_start_it` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
|  | `test_json_output_is_only_json` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 1 | `test_dry_run_plans_four_groups_on_four_chips` | skipped | 0.01 | Skipped: not landed: tt on PATH (set QA_TT) |
| 1 | `test_second_launch_says_already_running` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 1 | `test_cold_launch_then_stop_only_what_it_started` | skipped | 0.0 | Skipped: starts or stops models: only the chip owner runs this (QA_HARDWARE_OWNER=1) |
| 2 | `test_tacit_status_every_group_ready` | skipped | 0.0 | Skipped: not landed: the `tacit` command (neither `tt tacit` nor `tacit` is installed; set QA_TT or QA_TACIT) |
| 2 | `test_tt_tacit_status_text_names_each_chip` | skipped | 0.0 | Skipped: not landed: tt on PATH (set QA_TT) |
| 2 | `test_tt_model_ps_has_no_endless_starting` | skipped | 0.0 | Skipped: not landed: tt on PATH (set QA_TT) |
| 2 | `test_every_member_answers_its_health_url` | skipped | 0.0 | Skipped: not landed: `tacit recipes --json` (the tacit command on PATH; set QA_TACIT) |
| 2 | `test_app_box_agrees` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 3 | `test_cli_ingest_makes_a_ready_skill` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 3 | `test_ingest_records_expert_and_consent` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 3 | `test_skill_list_and_show_agree` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 3 | `test_ingest_prints_the_next_step` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 4 | `test_task_check_from_cli_matches_the_step_command` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 4 | `test_ui_path_and_cli_path_record_the_same_command` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 4 | `test_dataset_build` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 4 | `test_train` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 4 | `test_eval_policy_with_intervals_paired_against_scripted` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 4 | `test_gr00t_baseline_is_reported_honestly` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 4 | `test_export_refuses_without_consent` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 4 | `test_export_lerobot_v3_validated` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 4 | `test_export_mcap_reads_back` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
| 4 | `test_deploy_parity_then_soak` | skipped | 0.0 | Skipped: the Tacit app is not answering at http://127.0.0.1:8710 (set TACIT_URL) |
|  | `test_wilson_matches_published_values[11-50-0.128-0.352]` | passed | 0.0 |  |
|  | `test_wilson_matches_published_values[20-20-0.839-1.0]` | passed | 0.0 |  |
|  | `test_wilson_matches_published_values[90-100-0.826-0.945]` | passed | 0.0 |  |
|  | `test_wilson_matches_published_values[0-100-0.0-0.037]` | passed | 0.0 |  |
|  | `test_check_rate_accepts_fractions_and_percentages` | passed | 0.0 |  |
|  | `test_check_rate_rejects_a_normal_interval_and_wrong_n` | passed | 0.0 |  |
|  | `test_route_missing_tells_a_missing_route_from_a_missing_resource` | passed | 0.0 |  |
|  | `test_find_id_digs_through_results` | passed | 0.0 |  |
|  | `test_error_card_rejects_raw_exceptions` | passed | 0.0 |  |
