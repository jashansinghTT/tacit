| Row | Test | Outcome | Why |
|---|---|---|---|
| 674.4 | `test_status_of_a_stack_lists_its_instances` | passed |  |
| 674.4 | `test_the_stacks_api_has_the_ui_s_shape` | passed |  |
| 674.2 | `test_an_unknown_stack_is_a_usage_error` | passed |  |
| 679.5 | `test_demo_status_says_reference_app_and_names_the_licences` | failed | AssertionError: demo status does not say it is a reference app
assert ('not a product' in ' tt-robotics 2.0.0b2 (c8a0965)\n home       ~/.cache/tt-robotics-qa/home-8760\n app        running at http://127.0.0.... (not started by tt-robotics)\n licences   HaMeR/MANO and VGGT: non-commercial · S2 Pro: Fish Audio Research Licence\n' or 'not the product' in ' tt-robotics 2.0.0b2 (c8a0965)\n home       ~/.cache/tt-robotics-qa/home-8760\n app        running at http://127.0.0.... (not started by tt-robotics)\n licences   HaMeR/MANO and VGGT: non-commercial · S2 Pro: Fish Audio Research Licence\n')
 +  where ' tt-robotics 2.0.0b2 (c8a0965)\n home       ~/.cache/tt-robotics-qa/home-8760\n app        running at http://127.0.0.... (not started by tt-robotics)\n licences   HaMeR/MANO and VGGT: non-commercial · S2 Pro: Fish Audio Research Licence\n' = Result(argv=['/home/jashan/tacit-wt/v3-qa/.venv/bin/tt-robotics', 'demo', 'status'], code=0, out=' tt-robotics 2.0.0b2...otics)\n licences   HaMeR/MANO and VGGT: non-commercial · S2 Pro: Fish Audio Research Licence\n', err='', seconds=0.32).text
 +  and   ' tt-robotics 2.0.0b2 (c8a0965)\n home       ~/.cache/tt-robotics-qa/home-8760\n app        running at http://127.0.0.... (not started by tt-robotics)\n licences   HaMeR/MANO and VGGT: non-commercial · S2 Pro: Fish Audio Research Licence\n' = Result(argv=['/home/jashan/tacit-wt/v3-qa/.venv/bin/tt-robotics', 'demo', 'status'], code=0, out=' tt-robotics 2.0.0b2...otics)\n licences   HaMeR/MANO |
| 679.3 | `test_demo_status_json_keeps_the_v2_shape` | passed |  |
| 679.3 | `test_a_second_demo_up_starts_nothing` | skipped | Skipped: starts or stops models: only the chip owner runs it (QA_HARDWARE_OWNER=1) |
| 675.2 | `test_the_list_has_the_policies_and_only_robotics_models` | passed |  |
| 675.3 | `test_verified_and_unverified_look_different` | passed |  |
| 675.4 | `test_list_and_tt_model_list_agree` | passed |  |
| 675.UI | `test_the_api_lists_the_same_rows` | passed |  |
| 676.4 | `test_dry_run_shows_tt_s_plan_and_starts_nothing` | passed |  |
| 676.3 | `test_unverified_without_a_terminal_is_refused_with_exit_2` | passed |  |
| 676.3 | `test_answering_no_in_a_terminal_serves_nothing` | passed |  |
| 676.UI | `test_the_api_asks_before_an_unverified_bundle` | passed |  |
| 676.UI | `test_the_api_refuses_what_it_cannot_serve` | passed |  |
| 677.2 | `test_status_json_has_the_stable_shape` | passed |  |
| 677.1 | `test_one_row_per_model_with_the_chips_docker_gave_it` | passed |  |
| 677.1 | `test_every_ready_endpoint_answers` | passed |  |
| 677.UI | `test_the_api_shows_the_same_rows` | passed |  |
| 677.UI | `test_logs_of_a_model_and_of_a_co_host_member` | passed |  |
|  | `test_logs_of_nothing_says_where_to_look` | passed |  |
| 677.4 | `test_a_member_in_a_long_request_is_busy_then_ready` | skipped | Skipped: sends sustained requests or trains: QA_LOAD=1 includes it |
| 680.3 | `test_the_chips_api_names_every_holder` | passed |  |
| 680.6 | `test_train_lists_its_tasks` | passed |  |
| 680.UI | `test_the_train_api_lists_the_same_tasks` | passed |  |
| 680.2 | `test_a_short_cpu_run_checkpoints_and_plays_back` | skipped | Skipped: sends sustained requests or trains: QA_LOAD=1 includes it |
| 682.2 | `test_spec_reads_the_running_policy` | passed |  |
| 682.UI | `test_the_spec_api_is_the_same_document` | passed |  |
|  | `test_spec_of_an_endpoint_that_does_not_answer_says_so` | passed |  |
| 683.1 | `test_check_passes_and_reports_shape_and_timing` | passed |  |
| 683.3 | `test_the_printed_curl_works_when_pasted` | passed |  |
| 683.2 | `test_a_missing_camera_fails_naming_it` | passed |  |
| 683.2 | `test_a_wrong_state_width_fails_naming_it` | passed |  |
| 684.1 | `test_a_short_bench_splits_the_latencies_and_gives_the_control_rate` | passed |  |
| 683.UI | `test_check_through_the_api_is_a_job_running_the_shown_command` | passed |  |
| 675.1 | `test_help_shows_the_stages_in_order` | passed |  |
|  | `test_every_listed_verb_has_its_own_help` | passed |  |
|  | `test_a_usage_error_exits_2` | passed |  |
|  | `test_version_is_quick` | passed |  |
|  | `test_an_old_top_level_name_says_its_new_name_once` | passed |  |
